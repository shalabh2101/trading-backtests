# region imports
from AlgorithmImports import *
from datetime import date, timedelta
# endregion
"""
SIP + options plan test (asked by Sam 2026-12-18): is it better to route the biweekly SIP through an options account?

All accounts are simulated inside the algorithm from SPY daily closes and SPY weekly-option end-of-day bid/ask
(nothing is traded; QC only supplies prices). Weekly step at the close of the last trading day of each week.

ACCOUNTS (same contributions: LUMP at start + C every second week)
  A   plain SIP: buy SPY with every contribution (5 bps cost), dividends reinvested.
  B1  SIP via cash-secured puts, ATM: contributions sit in cash; every week sell next-week puts (4-10 DTE) at the
      strike nearest below spot on all free cash. Assigned -> shares at the strike. Cash not used within 4 weeks is
      bought into SPY anyway (so the SIP is never delayed more than a month).
  B2  same, strike nearest 2% below spot.
  C1  SIP + weekly put-spread overlay (run B): 90% of each contribution buys SPY, 10% builds a cash reserve.
      Every week sell a next-week put spread, short nearest 1% below, long nearest 3% below, held to expiry;
      max loss 5% of the account, capped by the reserve. First week of each month any cash above 10% of the
      account is swept into SPY ("profits go to the ETF").
  C2  same, but only after SPY fell > 2% on the week (S13 trigger), max loss 10%.
Fills: sell at bid, buy at ask, $0.67 per contract. Fractional contracts (so a $1,000 SIP can be modelled).
Cash earns T-bills. Tax (NJ, Sam's rates): option gains and interest 35% short-term each year (losses carried
forward), dividends 21.4% each year, paid from cash at year end (shares sold if needed, gain taxed 21.4%);
at the end everything is liquidated and long-term gains taxed 21.4%.
Known simplifications: no early assignment on the weekly puts (held to expiry, settled at the expiry close);
no intraday management.
"""

RATES = {2010: .001, 2011: .001, 2012: .001, 2013: .001, 2014: .001, 2015: .002, 2016: .005, 2017: .01, 2018: .02,
         2019: .02, 2020: .005, 2021: .001, 2022: .02, 2023: .05, 2024: .05, 2025: .043, 2026: .038}
FEE = 0.67
C = 1000.0
SCEN = [("2012 $0+1k", date(2012, 1, 1), 0.0), ("2012 $74k+1k", date(2012, 1, 1), 74000.0), ("2019 $0+1k", date(2019, 1, 1), 0.0)]
KINDS = ["A", "B1", "B2", "C0", "C1", "C2"]


class Acct:
    def __init__(s, kind, lump):
        s.kind, s.sh, s.cash, s.basis = kind, 0.0, 0.0, 0.0
        s.opts = []          # dict(e, ks, kl, q, credit)  (kl None for a naked cash-secured put)
        s.tranches = []      # (date, amount) cash waiting to enter SPY (B only)
        s.units, s.peak, s.mdd = 0.0, 0.0, 0.0
        s.flows = []         # (date, amount) contributions, for IRR
        s.yo = s.yi = s.yd = s.ylt = s.carry = 0.0
        s.taxpaid = 0.0
        s.rs = []            # per-trade R (overlay) or premium/cash (CSP)
        s.assigned = s.forced = s.skipped = 0
        s.yearly = {}
        s.lump = lump
        s.lastm = None
        s.lastupx = 1.0


class SipOptions(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2012, 1, 1)
        self.set_end_date(2026, 12, 1)
        self.set_cash(1_000_000)
        eq = self.add_equity("SPY", Resolution.DAILY)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        opt = self.add_option("SPY", Resolution.DAILY)
        opt.set_filter(lambda f: f.include_weeklys().strikes(-40, 5).expiration(0, 12))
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
            for o in [o for o in a.opts if o["e"] <= d]:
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
                    a.rs.append((o["credit"] * 100 * o["q"] - 2 * FEE * o["q"] - pay * 100 * o["q"]) / R)
                a.opts.remove(o)
            # 3. contribution
            amt = (sc[2] if first else 0.0) + (C if contrib_week else 0.0)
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
            elif k in ("C0", "C1", "C2"):
                V = self.value(a, S, Q)
                if d.month != a.lastm:
                    a.lastm = d.month
                    excess = a.cash - 0.10 * V
                    if excess > 50:
                        self.buy_sh(a, excess, S)
                trig = k == "C1" or (k == "C2" and ret_w < -0.02)
                risk = 0.05 if k == "C1" else 0.10
                if trig and e_next and V > 0:
                    ks = min([kk for (e, kk) in Q if e == e_next], key=lambda x: abs(x - S * 0.99), default=None)
                    kl = min([kk for (e, kk) in Q if e == e_next], key=lambda x: abs(x - S * 0.97), default=None)
                    qs, ql = Q.get((e_next, ks)), Q.get((e_next, kl))
                    if ks and kl and kl < ks and qs and ql and qs[0] > 0:
                        credit = qs[0] - ql[1]
                        if credit > 0:
                            orisk = sum((o["ks"] - o["kl"] - o["credit"]) * 100 * o["q"] for o in a.opts)
                            per = (ks - kl - credit) * 100 + 2 * FEE
                            budget = min(risk * V, a.cash - orisk)
                            if budget > per * 0.05:
                                q = budget / per
                                a.cash += credit * 100 * q - 2 * FEE * q
                                a.yo += credit * 100 * q - 2 * FEE * q
                                a.opts.append(dict(e=e_next, ks=ks, kl=kl, q=q, credit=credit))
                            else:
                                a.skipped += 1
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
            n = len(a.rs)
            mu = sum(a.rs) / n if n else 0
            sd = (sum((x - mu) ** 2 for x in a.rs) / (n - 1)) ** 0.5 if n > 1 else 0
            ci = 1.96 * sd / n ** 0.5 if n else 0
            out.append(f"{SCEN[si][0]} {k}: {contributed:,.0f} | {V:,.0f} | {liq:,.0f} | {irr * 100:.2f}% | {twr * 100:.2f}% | {a.mdd * 100:.1f}% | {a.taxpaid:,.0f} | n{n} {mu:+.4f}+-{ci:.4f} | {a.assigned} {a.forced} {a.skipped}")
        out.append("# year-end pre-tax value (2012 $0+1k), A then each account minus A")
        yrs_ = sorted(self.acc[(0, "A")].yearly)
        for y in yrs_:
            base = self.acc[(0, "A")].yearly[y][0]
            out.append(f"Y{y} A {base:,.0f} " + " ".join(f"{k} {self.acc[(0, k)].yearly.get(y, (0,))[0] - base:+,.0f}" for k in KINDS[1:]))
        out.append("# yearly unit return (TWR, 2012 $74k+1k): A and others")
        prev = {k: self.acc[(1, k)].yearly[min(self.acc[(1, k)].yearly)][1] for k in KINDS}
        for y in sorted(self.acc[(1, "A")].yearly)[1:]:
            row = []
            for k in KINDS:
                u = self.acc[(1, k)].yearly.get(y, (0, prev[k]))[1]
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
