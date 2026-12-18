# region imports
from AlgorithmImports import *
import math
from datetime import date, timedelta
# endregion
"""
Chirag Jain "3 put calendars + long straddle" (TradeWise / The Future University podcast, youtu.be/5SJx3QuwEZQ,
Dec 2026), ported from Nifty to SPY. Simulated INSIDE the algorithm on QC's own end-of-day option quotes; no orders,
only aggregates are logged (QC free tier: 10 KB log).

Rules rebuilt from the worked examples in the video (Hindi audio; English captions are fragments), fixed before the run:
- Entry at a Friday close. K = strike nearest to spot. Long leg expiry = standard monthly ~50 DTE (35-70)
  ("next month / next-to-next month"). Buy 1 call K and 4 puts K (1 call + 1 put = long straddle; 3 puts = the long
  legs of three put calendars).
- Sell 3 puts on next week's expiry at ATM + 1.2%, ATM, ATM - 1.2% (Nifty: +/-300 points on ~25,000), 1 each.
  Each Friday the expiring shorts settle at intrinsic and 3 new ones are sold for the next week.
- Cycle ends when the long legs are <= 9 DTE (close all at bid/ask), then a new cycle opens the same day.
Variants (all reported, none picked):
  A  base: weekly shorts re-centred on the current ATM; "adjustment" = if spot is > 3% from K, close all, restart.
  B  fixed strikes: shorts always at K + 1.2%, K, K - 1.2% (pure diagonals), no adjustment.
  C  A + profit target: close and restart when the cycle is up 15% of its capital (the "15%" quoted in the video).
  D  leg test: long straddle alone (1C + 1P at K), held to <= 9 DTE.
  E  leg test: the 3 put calendars alone (A without the call and the 4th put).
  F  A with the long legs on the following monthly (~80 DTE, 65-100).
Fills: buy at ask, sell at bid; fees $0.67/contract/side. Capital per unit = long debit (ask) + diagonal collateral
(sum over shorts of max(0, short strike - K) x 100). Account $74k, ALLOC of equity per cycle (fractional units), the
rest idle (no T-bill interest: conservative for the strategy only by the T-bill rate on 75%).
Run 1 (backtest df1f542e, all-in, monthlies only matched on Fridays so no cycles before 2014): every variant ruined,
per-cycle R A -0.080+-0.092 (88), B -0.288 (7), C -0.067 (100), D -0.077 (101), E -0.100 (42), F -0.079 (75).
"""

FEE = 0.67
START, END = (2010, 6, 1), (2026, 11, 30)
CASH0 = 74_000.0
ALLOC = 0.25      # share of equity committed per cycle (run 1 went all-in, as the guest does, and every variant was wiped out)
SHIFT = 0.012
VARIANTS = {
    "A": dict(recenter=True, adjust=0.03, tp=None, call=1, lp=4, nshort=3, dte=(35, 70, 50)),
    "B": dict(recenter=False, adjust=None, tp=None, call=1, lp=4, nshort=3, dte=(35, 70, 50)),
    "C": dict(recenter=True, adjust=0.03, tp=0.15, call=1, lp=4, nshort=3, dte=(35, 70, 50)),
    "D": dict(recenter=True, adjust=None, tp=None, call=1, lp=1, nshort=0, dte=(35, 70, 50)),
    "E": dict(recenter=True, adjust=0.03, tp=None, call=0, lp=3, nshort=3, dte=(35, 70, 50)),
    "F": dict(recenter=True, adjust=0.03, tp=None, call=1, lp=4, nshort=3, dte=(65, 100, 80)),
}
RATES = {2010: .001, 2011: .001, 2012: .001, 2013: .001, 2014: .001, 2015: .002, 2016: .005, 2017: .01, 2018: .02,
         2019: .02, 2020: .005, 2021: .001, 2022: .02, 2023: .05, 2024: .05, 2025: .043, 2026: .038}


def intrinsic(R, k, S):
    return max(S - k, 0.0) if R == "C" else max(k - S, 0.0)


class CalendarStraddle(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(1_000_000)
        eq = self.add_equity("SPY", Resolution.DAILY)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        opt = self.add_option("SPY", Resolution.DAILY)
        opt.set_filter(lambda f: f.include_weeklys().strikes(-60, 60).expiration(0, 105))
        self.osym = opt.symbol
        self.chain = None
        self.closes, self.cdates, self.div = [], [], 0.0
        self.spyw = []                       # (date, close, dividends that week)
        self.st = {v: dict(eq=CASH0, pos=None, cycles=[], curve=[], viol=0, beyond=0, synth=0, nowk=0, real={})
                   for v in VARIANTS}
        self.nochain = 0

    def bar_day(self):
        return self.time.date() if self.time.hour >= 9 else (self.time - timedelta(days=1)).date()

    def on_data(self, data: Slice):
        d = self.bar_day()
        if data.dividends.contains_key(self.spy):
            self.div += float(data.dividends[self.spy].distribution)
        if data.bars.contains_key(self.spy):
            self.closes.append(float(data.bars[self.spy].close))
            self.cdates.append(d)
        c = data.option_chains.get(self.osym)
        if c is not None and len(c) > 0:
            self.chain = (d, c)
        if not data.bars.contains_key(self.spy):
            return
        nxt = self.securities[self.spy].exchange.hours.get_next_trading_day(datetime(d.year, d.month, d.day, 12)).date()
        if nxt.isocalendar()[1] == d.isocalendar()[1]:
            return
        self.week(d)

    # ---------- quotes ----------
    def book(self, d):
        q = {}
        for c in self.chain[1]:
            e = c.expiry.date()
            if c.ask_price <= 0 or c.bid_price > c.ask_price:
                continue
            q[(e, "P" if c.right == OptionRight.PUT else "C", float(c.strike))] = (max(float(c.bid_price), 0.0), float(c.ask_price))
        return q

    def quote(self, q, S, e, R, k, st):
        x = q.get((e, R, k))
        if x:
            return x
        st["synth"] += 1
        it = intrinsic(R, k, S)
        return (it, it + 0.10) if it > 0 else (0.0, 0.05)

    def close_on(self, e):
        for j in range(len(self.cdates) - 1, -1, -1):
            if self.cdates[j] <= e:
                return self.closes[j]
        return self.closes[-1]

    # ---------- weekly step ----------
    def week(self, d):
        S = self.closes[-1]
        self.spyw.append((d, S, self.div))
        self.div = 0.0
        if self.chain is None or self.chain[0] != d:
            self.nochain += 1
            for v, st in self.st.items():
                st["curve"].append((d, st["eq"] if st["pos"] is None else st["last"]))
            return
        q = self.book(d)
        exps = sorted({k[0] for k in q})
        r = RATES.get(d.year, 0.03)
        for v, P in VARIANTS.items():
            st = self.st[v]
            if st["pos"] is not None:
                self.manage(v, P, st, q, S, d, exps)
            if st["pos"] is None and st["eq"] > 0:
                self.open_cycle(v, P, st, q, S, d, exps)
            val = st["eq"] if st["pos"] is None else self.value(st, q, S)
            if val <= 0 and st["pos"] is not None:
                self.liquidate(st, q, S, d, "ruin")
                st["ruin"] = st.get("ruin") or d
                val = st["eq"]
            st["last"] = val
            st["curve"].append((d, val))

    def strikes(self, q, e, R):
        return sorted(k for (ee, RR, k) in q if ee == e and RR == R)

    def nearest(self, ks, x):
        return min(ks, key=lambda k: abs(k - x)) if ks else None

    def weekly_exp(self, exps, d, cap):
        c = [e for e in exps if 4 <= (e - d).days <= 10 and e <= cap]
        return min(c) if c else None

    def open_cycle(self, v, P, st, q, S, d, exps):
        lo, hi, tgt = P["dte"]
        # standard monthlies: 3rd Friday (QC dates pre-2015 monthlies on the Saturday after)
        mons = [e for e in exps if ((e.weekday() == 4 and 15 <= e.day <= 21) or (e.weekday() == 5 and 16 <= e.day <= 22))
                and lo <= (e - d).days <= hi]
        if not mons:
            return
        eL = min(mons, key=lambda e: abs((e - d).days - tgt))
        kc = self.strikes(q, eL, "C")
        kp = self.strikes(q, eL, "P")
        K = self.nearest([k for k in kp if k in kc], S)
        if K is None or abs(K / S - 1) > 0.01:
            return
        legs = []
        if P["call"]:
            legs.append([eL, "C", K, P["call"]])
        legs.append([eL, "P", K, P["lp"]])
        debit = 0.0
        for e, R, k, n in legs:
            b, a = q[(e, R, k)]
            debit += n * a
        shorts, credit, coll = self.sell_shorts(P, q, S, d, exps, K, K, eL, st)
        if P["nshort"] and shorts is None:
            return
        nl = sum(l[3] for l in legs) + P["nshort"]
        cap = debit * 100 + coll + nl * FEE
        units = st["eq"] * ALLOC / cap
        st["pos"] = dict(K=K, eL=eL, legs=legs, shorts=shorts or [], units=units, cap=cap, start=d, eq0=st["eq"],
                         cash=(-debit * 100 + credit * 100 - nl * FEE) * units, maxcoll=coll)

    def sell_shorts(self, P, q, S, d, exps, K, center, eL, st):
        if not P["nshort"]:
            return [], 0.0, 0.0
        ew = self.weekly_exp(exps, d, eL - timedelta(days=1))
        if ew is None:
            st["nowk"] += 1
            return None, 0.0, 0.0
        ks = self.strikes(q, ew, "P")
        base = self.nearest(ks, center)
        if base is None:
            st["nowk"] += 1
            return None, 0.0, 0.0
        out, credit, coll = [], 0.0, 0.0
        for m in (SHIFT, 0.0, -SHIFT):
            k = self.nearest(ks, base * (1 + m))
            if k is None or k in [x[2] for x in out]:
                return None, 0.0, 0.0
            b, a = q[(ew, "P", k)]
            if b <= 0:
                b = 0.0
            out.append([ew, "P", k, -1])
            credit += b
            coll += max(0.0, k - K) * 100
        return out, credit, coll

    def value(self, st, q, S):
        p = st["pos"]
        mv = 0.0
        for e, R, k, n in p["legs"] + p["shorts"]:
            b, a = self.quote(q, S, e, R, k, st)
            mv += n * (b + a) / 2
        return p["eq0"] + p["cash"] + p["units"] * mv * 100

    def liquidate(self, st, q, S, d, why):
        p = st["pos"]
        proceeds = 0.0
        for e, R, k, n in p["legs"] + p["shorts"]:
            if e <= d:
                proceeds += n * intrinsic(R, k, self.close_on(e))
                continue
            b, a = self.quote(q, S, e, R, k, st)
            proceeds += n * (b if n > 0 else a)
            proceeds -= abs(n) * FEE / 100
        cash = p["cash"] + p["units"] * proceeds * 100
        pnl = cash
        rr = pnl / (p["units"] * p["cap"])
        if rr < -1.0001:
            st["beyond"] += 1
        st["cycles"].append((p["start"], d, rr, pnl, why))
        st["real"][d.year] = st["real"].get(d.year, 0.0) + pnl
        st["eq"] = p["eq0"] + pnl
        st["pos"] = None

    def manage(self, v, P, st, q, S, d, exps):
        p = st["pos"]
        # settle expired shorts
        live = []
        for l in p["shorts"]:
            if l[0] <= d:
                p["cash"] += l[3] * intrinsic("P", l[2], self.close_on(l[0])) * 100 * p["units"]
            else:
                live.append(l)
        p["shorts"] = live
        if (p["eL"] - d).days <= 9:
            self.liquidate(st, q, S, d, "expiry")
            return
        if P["adjust"] and abs(S / p["K"] - 1) > P["adjust"]:
            self.liquidate(st, q, S, d, "adjust")
            return
        if P["tp"]:
            val = self.value(st, q, S) - p["eq0"]
            if val >= P["tp"] * p["units"] * p["cap"]:
                self.liquidate(st, q, S, d, "target")
                return
        if P["nshort"] and not p["shorts"]:
            center = S if P["recenter"] else p["K"]
            sh, credit, coll = self.sell_shorts(P, q, S, d, exps, p["K"], center, p["eL"], st)
            if sh:
                p["shorts"] = sh
                p["cash"] += (credit * 100 - P["nshort"] * FEE) * p["units"]
                if coll > p["maxcoll"]:
                    st["viol"] += 1      # collateral needed above what was reserved at entry
                    p["maxcoll"] = coll

    # ---------- report ----------
    def on_end_of_algorithm(self):
        if not self.spyw:
            return
        yrs = (self.spyw[-1][0] - self.spyw[0][0]).days / 365.25
        # SPY total return (weekly, dividends reinvested)
        spy = [1.0]
        for j in range(1, len(self.spyw)):
            spy.append(spy[-1] * (self.spyw[j][1] + self.spyw[j][2]) / self.spyw[j - 1][1])
        cagr_s = spy[-1] ** (1 / yrs) - 1
        at_s = (1 + (spy[-1] - 1) * (1 - 0.214)) ** (1 / yrs) - 1   # buy and hold, LT tax once at the end
        self.log(f"SPY {self.spyw[0][0]}..{self.spyw[-1][0]} CAGR {cagr_s:.1%} afterLT21.4 {at_s:.1%} DD {self.dd(spy):.1%} nochain {self.nochain}")
        yspy = self.yearly([(self.spyw[j][0], spy[j]) for j in range(len(spy))])
        self.log("SPYyr " + " ".join(f"{y % 100}:{r:+.0%}" for y, r in yspy))
        for v, st in self.st.items():
            try:
                self.report(v, st, yrs)
            except Exception as ex:
                self.log(f"{v} report error {ex}")

    def report(self, v, st, yrs):
        if True:
            c = st["cycles"]
            if not c:
                self.log(f"{v} no cycles")
                return
            rs = [x[2] for x in c]
            m, ci = self.mci(rs)
            curve = [x[1] for x in st["curve"]]
            fin = st["eq"] if st["pos"] is None else st["last"]
            cagr = (fin / CASH0) ** (1 / yrs) - 1 if fin > 0 else -1
            yr = self.yearly(st["curve"])
            ats = {tr: self.after_tax(yr, tr) for tr in (0.35, 0.268)}
            h = len(rs) // 2
            m1, _ = self.mci(rs[:h])
            m2, _ = self.mci(rs[h:])
            yrr = sorted(r for _, r in yr)
            why = {}
            for x in c:
                why[x[4]] = why.get(x[4], 0) + 1
            wins = sum(1 for x in rs if x > 0) / len(rs)
            self.log(f"{v} n{len(rs)} R {m:+.3f}±{ci:.3f} win {wins:.0%} halves {m1:+.3f}/{m2:+.3f} CAGR {cagr:.1%} "
                     f"AT35 {ats[0.35]:.1%} AT26.8 {ats[0.268]:.1%} DD {self.dd(curve):.1%} final {fin:,.0f} "
                     f"best {max(rs):+.2f} worst {min(rs):+.2f} beyondR {st['beyond']} viol {st['viol']} synth {st['synth']} nowk {st['nowk']} {why}")
            self.log(f"{v}yr " + " ".join(f"{y % 100}:{r:+.0%}" for y, r in yr))
            # CAGR without the best 3 years
            ex = 1.0
            for y, r in yr:
                if r not in yrr[-3:]:
                    ex *= 1 + r
            exr = ex ** (1 / max(len(yr) - 3, 1)) - 1 if ex > 0 else -1.0
            wc = min(c, key=lambda x: x[2])
            self.log(f"{v} ex-best3 {exr:.1%}/yr ruin {st.get('ruin')} worst cycle {wc[0]}..{wc[1]} {wc[2]:+.2f}R {wc[4]}")

    def after_tax(self, yr, tr):
        """compound yearly returns, tax each year's gain at tr after carrying losses forward"""
        e, cf = 1.0, 0.0
        for _, r in yr:
            g = e * r
            net = g + cf
            if net > 0:
                e += g - net * tr
                cf = 0.0
            else:
                e += g
                cf = net
        n = len(yr)
        return e ** (1 / n) - 1 if e > 0 else -1.0

    def mci(self, xs):
        n = len(xs)
        if n == 0:
            return 0.0, 0.0
        m = sum(xs) / n
        if n < 2:
            return m, 0.0
        sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
        return m, 1.96 * sd / math.sqrt(n)

    def dd(self, curve):
        pk, mdd = curve[0], 0.0
        for x in curve:
            pk = max(pk, x)
            if pk > 0:
                mdd = max(mdd, 1 - x / pk)
        return mdd

    def yearly(self, pts):
        out, prev, cur_y, last = [], None, None, None
        for d, x in pts:
            if cur_y is None:
                cur_y, prev = d.year, x
            if d.year != cur_y:
                out.append((cur_y, last / prev - 1 if prev else 0.0))
                cur_y, prev = d.year, last
            last = x
        out.append((cur_y, last / prev - 1 if prev else 0.0))
        return out
