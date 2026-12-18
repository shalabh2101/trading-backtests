# region imports
from AlgorithmImports import *
from datetime import date, timedelta
import math
# endregion
"""
Put-spread overlay comparison (asked by Sam 2026-12-18): which put-spread overlay on a 90% SPY core is best?
Rules fixed before the run. Virtual accounts inside the algorithm (no orders), SPY daily closes + SPY option EOD bid/ask.

ACCOUNTS (core 90% SPY + 10% cash reserve; reserve above 10% swept into SPY on the first step of each month)
  A     100% SPY (benchmark).          C0   90% SPY + 10% cash, no options (control).
  S13   weekly put spread (next-week expiry, short ~1% below, long ~3% below) only after SPY fell > 2% on the
        week; max loss 10% of the account, capped by the reserve.
  M1    monthly put spread every week: expiry nearest 45 DTE (31-59, Thu/Fri), short 20-delta, long 5% of spot
        lower, held to expiry; max loss 1% of the account per trade, total open capped by the reserve.
  M2    same at 2% per trade.
  BOTH  S13 at 5% + M1 at 1%.
Fills: sell at bid, buy at ask, $0.67/contract; fractional contracts; settlement at the expiry close (no early
assignment). Tax as in sip_options_qc.py (options/interest 35% yearly, dividends 21.4%, LT 21.4% at liquidation).
"""

RATES = {2010: .001, 2011: .001, 2012: .001, 2013: .001, 2014: .001, 2015: .002, 2016: .005, 2017: .01, 2018: .02,
         2019: .02, 2020: .005, 2021: .001, 2022: .02, 2023: .05, 2024: .05, 2025: .043, 2026: .038}
FEE = 0.67
C = 1000.0
SCEN = [("2012 $74k", date(2012, 1, 1), 74000.0, 0.0), ("2019 $74k", date(2019, 1, 1), 74000.0, 0.0), ("2012 $0+1k", date(2012, 1, 1), 0.0, 1000.0)]
KINDS = ["A", "C0", "S13", "M1", "M2", "BOTH"]


def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / 1.4142135623730951))


def bsput(S, K, T, r, v):
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / sq
    return K * math.exp(-r * T) * ncdf(-(d1 - sq)) - S * ncdf(-d1)


def implied(px, S, K, T, r):
    if T <= 0 or px <= max(K * math.exp(-r * T) - S, 0.0) + 1e-4:
        return None
    lo, hi = 0.01, 3.0
    if bsput(S, K, T, r, hi) < px:
        return None
    for _ in range(40):
        m = (lo + hi) / 2
        if bsput(S, K, T, r, m) > px:
            hi = m
        else:
            lo = m
    return (lo + hi) / 2


def pdelta(S, K, T, r, v):
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / (v * math.sqrt(T))
    return ncdf(d1) - 1.0


class Acct:
    def __init__(s, kind, lump):
        s.kind, s.sh, s.cash, s.basis = kind, 0.0, 0.0, 0.0
        s.opts = []          # dict(e, ks, kl, q, credit)  (kl None for a naked cash-secured put)
        s.tranches = []      # (date, amount) cash waiting to enter SPY (B only)
        s.units, s.peak, s.mdd = 0.0, 0.0, 0.0
        s.flows = []         # (date, amount) contributions, for IRR
        s.yo = s.yi = s.yd = s.ylt = s.carry = 0.0
        s.taxpaid = 0.0
        s.rs, s.rs2 = [], []            # per-trade R (overlay) or premium/cash (CSP)
        s.assigned = s.forced = s.skipped = 0
        s.yearly = {}
        s.lump = lump
        s.lastm = None
        s.lastupx = 1.0


class OverlayCompare(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2012, 1, 1)
        self.set_end_date(2026, 12, 1)
        self.set_cash(1_000_000)
        eq = self.add_equity("SPY", Resolution.DAILY)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        opt = self.add_option("SPY", Resolution.DAILY)
        opt.set_filter(lambda f: f.include_weeklys().strikes(-100, 5).expiration(0, 62))
        self.osym = opt.symbol
        self.chain = None
        self.div = 0.0
        self.S = None
        self.prevS = None
        self.wk = 0
        self.acc = {(si, k): Acct(k, sc[2]) for si, sc in enumerate(SCEN) for k in KINDS}
        self.started = set()
        self.nochain = 0
        self.noexp = 0
        self.lasty = None

    def bar_day(self):
        return self.time.date() if self.time.hour >= 9 else (self.time - timedelta(days=1)).date()

    def on_data(self, data: Slice):
        d = self.bar_day()
        if data.dividends.contains_key(self.spy):
            self.div += float(data.dividends[self.spy].distribution)
        c = data.option_chains.get(self.osym)
        if c is not None and len(c) > 0:
            self.chain = (d, c)
        if not data.bars.contains_key(self.spy):
            return
        self.S = float(data.bars[self.spy].close)
        nxt = self.securities[self.spy].exchange.hours.get_next_trading_day(datetime(d.year, d.month, d.day, 12)).date()
        if nxt.isocalendar()[1] == d.isocalendar()[1]:
            return
        self.week(d, nxt)

    # ---------------- helpers ----------------
    def quotes(self, d):
        q = {}
        if self.chain is None or self.chain[0] != d:
            return q
        for c in self.chain[1]:
            if c.right != OptionRight.PUT or c.ask_price <= 0 or c.bid_price > c.ask_price:
                continue
            q[(c.expiry.date(), float(c.strike))] = (max(float(c.bid_price), 0.0), float(c.ask_price))
        return q

    def value(self, a, S, Q):
        v = a.sh * S + a.cash
        for o in a.opts:
            for k, sg in ((o["ks"], -1), (o["kl"], 1)):
                if k is None:
                    continue
                qq = Q.get((o["e"], k))
                m = (qq[0] + qq[1]) / 2 if qq else max(k - S, 0.0)
                v += sg * m * 100 * o["q"]
        return v

    def buy_sh(self, a, amt, S):
        if amt <= 0:
            return
        n = amt / (S * 1.0005)
        a.sh += n
        a.basis += amt
        a.cash -= amt

    def sell_sh(self, a, amt, S):
        n = min(amt / (S * 0.9995), a.sh)
        if n <= 0:
            return
        avg = a.basis / a.sh
        a.ylt += n * (S * 0.9995 - avg)
        a.basis -= n * avg
        a.sh -= n
        a.cash += n * S * 0.9995

    # ---------------- weekly step ----------------
    def week(self, d, nxt):
        S, Q = self.S, self.quotes(d)
        if not Q:
            self.nochain += 1
        dv, self.div = self.div, 0.0
        ret_w = S / self.prevS - 1 if self.prevS else 0.0
        self.prevS = S
        self.wk += 1
        contrib_week = self.wk % 2 == 0
        exps = sorted({e for (e, k) in Q if 4 <= (e - d).days <= 10})
        e_next = exps[0] if exps else None
        if Q and e_next is None:
            self.noexp += 1
        rr = RATES.get(d.year, 0.03)
        e_mon, k_m = self.pick_monthly(d, S, Q, rr)
        if self.lasty is not None and d.year != self.lasty:
            for a in self.acc.values():
                if a.units > 0:
                    self.year_end(a, self.lasty, S, Q)
        self.lasty = d.year
        for (si, k), a in self.acc.items():
            sc = SCEN[si]
            if d < sc[1]:
                continue
            first = (si, k) not in self.started
            if first:
                self.started.add((si, k))
            # 1. interest for the week, dividends
            it = a.cash * (rr if a.cash >= 0 else rr + 0.015) * 7 / 365
            a.cash += it
            a.yi += it
            if dv > 0 and a.sh > 0:
                a.cash += a.sh * dv
                a.yd += a.sh * dv
            # 2. settle expired options at this close
            for o in [o for o in a.opts if o.get("se", o["e"]) <= d]:
                if o["kl"] is None:     # cash-secured put
                    if S < o["ks"]:
                        a.sh += o["q"] * 100
                        a.basis += o["ks"] * o["q"] * 100
                        a.cash -= o["ks"] * o["q"] * 100
                        a.assigned += 1
                        self.use_tranches(a, o["ks"] * o["q"] * 100)
                    a.yo += 0.0   # premium already counted at open
                else:
                    pay = min(max(o["ks"] - S, 0.0), o["ks"] - o["kl"])
                    pnl = -pay * 100 * o["q"]
                    a.cash += pnl
                    a.yo += pnl
                    R = (o["ks"] - o["kl"] - o["credit"]) * 100 * o["q"] + 2 * FEE * o["q"]
                    (a.rs if o.get("tag") == "w" else a.rs2).append((o["credit"] * 100 * o["q"] - 2 * FEE * o["q"] - pay * 100 * o["q"]) / R)
                a.opts.remove(o)
            # 3. contribution
            amt = (sc[2] if first else 0.0) + (sc[3] if contrib_week else 0.0)
            if amt > 0:
                V0 = self.value(a, S, Q)
                a.units = a.units + amt / (V0 / a.units) if a.units > 0 and V0 > 0 else a.units + amt
                a.flows.append((d, amt))
                a.cash += amt
                if k == "A":
                    self.buy_sh(a, a.cash, S)
                elif k in ("B1", "B2"):
                    a.tranches.append((d, amt))
                else:
                    self.buy_sh(a, amt * 0.9, S)
            if k == "A" and a.cash > 0:      # reinvest dividends/interest
                self.buy_sh(a, a.cash, S)
            # 4. options
            if k in ("B1", "B2"):
                for t in [t for t in a.tranches if (d - t[0]).days >= 28]:
                    self.buy_sh(a, min(t[1], a.cash), S)
                    a.tranches.remove(t)
                    a.forced += 1
                secured = sum(o["ks"] * o["q"] * 100 for o in a.opts)
                free = min(sum(t[1] for t in a.tranches) - secured, a.cash - secured)
                if free > 50 and e_next:
                    m = 0.0 if k == "B1" else 0.02
                    ks = max([kk for (e, kk) in Q if e == e_next and kk <= S * (1 - m)], default=None)
                    qq = Q.get((e_next, ks)) if ks else None
                    if qq and qq[0] > 0:
                        q = free / (ks * 100)
                        prem = qq[0] * 100 * q - FEE * q
                        a.cash += prem
                        a.yo += prem
                        a.rs.append(prem / free)
                        a.opts.append(dict(e=e_next, ks=ks, kl=None, q=q, credit=qq[0]))
                    else:
                        a.skipped += 1
                elif free > 50:
                    a.skipped += 1
                # any cash beyond the waiting tranches (premiums, dividends, interest) goes to SPY
                extra = a.cash - sum(t[1] for t in a.tranches)
                if extra > 50:
                    self.buy_sh(a, extra, S)
            elif k in ("C0", "S13", "M1", "M2", "BOTH"):
                V = self.value(a, S, Q)
                if d.month != a.lastm:
                    a.lastm = d.month
                    excess = a.cash - 0.10 * V
                    if excess > 50:
                        self.buy_sh(a, excess, S)
                wrisk = {"S13": 0.10, "BOTH": 0.05}.get(k, 0.0)
                mrisk = {"M1": 0.01, "M2": 0.02, "BOTH": 0.01}.get(k, 0.0)
                if wrisk and ret_w < -0.02 and e_next and V > 0:
                    ks = min([kk for (e, kk) in Q if e == e_next], key=lambda x: abs(x - S * 0.99), default=None)
                    kl = min([kk for (e, kk) in Q if e == e_next], key=lambda x: abs(x - S * 0.97), default=None)
                    self.open_spread(a, e_next, ks, kl, Q, wrisk * V, "w")
                if mrisk and e_mon and V > 0 and k_m:
                    self.open_spread(a, e_mon, k_m[0], k_m[1], Q, mrisk * V, "m")
            # 5. drawdown on unit price
            if a.units <= 0:
                continue
            V = self.value(a, S, Q)
            upx = V / a.units
            a.peak = max(a.peak, upx)
            a.mdd = max(a.mdd, 1 - upx / a.peak if a.peak else 0)
            a.lastupx = upx

    def year_end(self, a, y, S, Q):
        g = a.yo + a.carry
        tx = 0.0
        if g > 0:
            tx += g * 0.35
            a.carry = 0.0
        else:
            a.carry = g
        tx += max(a.yi, 0) * 0.35 + a.yd * 0.214 + max(a.ylt, 0) * 0.214
        a.yo = a.yi = a.yd = a.ylt = 0.0
        a.cash -= tx
        a.taxpaid += tx
        if a.cash < 0:
            self.sell_sh(a, -a.cash, S)
        a.yearly[y] = (self.value(a, S, Q), a.lastupx)

    def open_spread(self, a, e, ks, kl, Q, budget_risk, tag):
        qs, ql = Q.get((e, ks)), Q.get((e, kl))
        if not (ks and kl and kl < ks and qs and ql and qs[0] > 0):
            a.skipped += 1
            return
        credit = qs[0] - ql[1]
        if credit <= 0:
            a.skipped += 1
            return
        orisk = sum((o["ks"] - o["kl"] - o["credit"]) * 100 * o["q"] for o in a.opts)
        per = (ks - kl - credit) * 100 + 2 * FEE
        budget = min(budget_risk, a.cash - orisk)
        if budget <= per * 0.05:
            a.skipped += 1
            return
        q = budget / per
        a.cash += credit * 100 * q - 2 * FEE * q
        a.yo += credit * 100 * q - 2 * FEE * q
        # QC dates pre-2015 standard monthlies on the Saturday after expiry Friday: settle on that Friday's close
        se = e - timedelta(days=1) if e.weekday() == 5 else e
        a.opts.append(dict(e=e, se=se, ks=ks, kl=kl, q=q, credit=credit, tag=tag))

    def pick_monthly(self, d, S, Q, r):
        exps = sorted({e for (e, k) in Q if 31 <= (e - d).days <= 59 and e.weekday() in (3, 4, 5)}, key=lambda e: abs((e - d).days - 45))
        if not exps:
            return None, None
        e = exps[0]
        T = (e - d).days / 365.0
        best = None
        for (ee, k), (b, a_) in Q.items():
            if ee != e or b <= 0 or k >= S:
                continue
            v = implied((b + a_) / 2, S, k, T, r)
            if v is None:
                continue
            dl = abs(pdelta(S, k, T, r, v))
            if best is None or abs(dl - 0.20) < abs(best[0] - 0.20):
                best = (dl, k)
        if best is None or abs(best[0] - 0.20) > 0.07:
            return e, None
        ks = best[1]
        kl = min([k for (ee, k) in Q if ee == e and k < ks], key=lambda x: abs(x - (ks - 0.05 * S)), default=None)
        return e, (ks, kl) if kl else None

    def use_tranches(self, a, amt):
        while amt > 0 and a.tranches:
            t = a.tranches[0]
            if t[1] <= amt:
                amt -= t[1]
                a.tranches.pop(0)
            else:
                a.tranches[0] = (t[0], t[1] - amt)
                amt = 0

    # ---------------- report ----------------
    def on_end_of_algorithm(self):
        S = self.S
        d_end = self.bar_day()
        out = [f"COVERAGE weeks={self.wk} nochain={self.nochain} noWeeklyExpiry={self.noexp} C=${C:.0f} biweekly"]
        out.append("# scen acct: contributed | pre-tax value | after-tax liquidation | money-weighted IRR after tax | TWR CAGR pre-tax | maxDD (unit) | tax paid | trades mean+-CI | assigned forced skipped")
        for (si, k), a in self.acc.items():
            V = self.value(a, S, {})
            liq = V - 0.214 * max(a.sh * S - a.basis, 0) - (max(a.yo + a.carry, 0) * 0.35)
            contributed = sum(f[1] for f in a.flows)
            irr = self.irr(a.flows, liq, d_end)
            d0 = SCEN[si][1]
            yrs = (d_end - d0).days / 365.25
            twr = (V / a.units) ** (1 / yrs) - 1 if a.units and V > 0 else 0
            st = []
            for xs in (a.rs, a.rs2):
                n = len(xs)
                mu = sum(xs) / n if n else 0
                sd = (sum((x - mu) ** 2 for x in xs) / (n - 1)) ** 0.5 if n > 1 else 0
                st.append(f"n{n} {mu:+.3f}+-{1.96 * sd / n ** 0.5 if n else 0:.3f}")
            out.append(f"{SCEN[si][0]} {k}: {contributed:,.0f} | {V:,.0f} | {liq:,.0f} | {irr * 100:.2f}% | {twr * 100:.2f}% | {a.mdd * 100:.1f}% | {a.taxpaid:,.0f} | wk {st[0]} | mo {st[1]} | skipped {a.skipped}")
        out.append("# year-end pre-tax value (2012 $74k), A then each account minus A")
        yrs_ = sorted(self.acc[(0, "A")].yearly)
        for y in yrs_:
            base = self.acc[(0, "A")].yearly[y][0]
            out.append(f"Y{y} A {base:,.0f} " + " ".join(f"{k} {self.acc[(0, k)].yearly.get(y, (0,))[0] - base:+,.0f}" for k in KINDS[1:]))
        out.append("# yearly return (TWR, 2012 $74k): A and others")
        prev = {k: 1.0 for k in KINDS}
        for y in sorted(self.acc[(0, "A")].yearly):
            row = []
            for k in KINDS:
                u = self.acc[(0, k)].yearly.get(y, (0, prev[k]))[1]
                row.append(f"{k} {(u / prev[k] - 1) * 100:+.1f}%")
                prev[k] = u
            out.append(f"R{y} " + " ".join(row))
        txt = "\n".join(out)
        for i in range(0, len(txt), 3000):
            self.log(txt[i:i + 3000])

    def irr(self, flows, final, d_end):
        def npv(r):
            return sum(-f * (1 + r) ** ((d_end - d).days / 365.25) for d, f in flows) + final
        lo, hi = -0.9, 1.0
        for _ in range(100):
            mid = (lo + hi) / 2
            if npv(mid) > 0:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
