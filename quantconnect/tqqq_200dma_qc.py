# region imports
from AlgorithmImports import *
import math
from datetime import date
# endregion
"""
YouTube "Implied Edge" - Why the 200-Day MA Works on TQQQ, Not QQQ (video 9WR5vrDemmA).

GUEST RULE: at each daily close, if QQQ (Nasdaq-100) closes above its 200-day simple moving average, hold
TQQQ (3x daily Nasdaq-100); if it closes below, sell everything and hold T-bills until it closes back above.
Guest claim (1986-2026, rebuilt history, 0.05% per trade): 3x+200DMA 18.6%/yr vs 3x buy-and-hold 12.1% and
QQQ buy-and-hold 14.4%; 140 round trips; still -96.1% in the dot-com crash, -65.7% in 2008.

HOW THIS TEST WORKS
  * Real daily QuantConnect prices (dividend-adjusted) for SPY, QQQ, TQQQ (2010+) and QLD (2006+).
  * The strategies are simulated inside the algorithm from daily closes (no orders are placed): a position
    decided at a close earns the next day's return. LAG=0 trades at the signal close (the guest's version),
    LAG=1 trades one day later (a realistic "see it after the close, trade tomorrow" check).
  * Leveraged funds before they existed (and as one consistent series throughout) are synthetic:
    daily L x QQQ return - (L-1) x (T-bill + 0.5%)/252 - 0.95%/252 fee. Checked against real TQQQ/QLD.
  * Cash earns the year's average 3-month T-bill yield (hard-coded table). Cost: 10 bps of equity per switch.
  * NJ tax: each in-market period is one lot; gain taxed 35% if held <= 365 days, else 21.4%; T-bill interest 35%;
    losses carried forward; tax paid at each year end out of the account; everything liquidated at the end.
    Buy-and-hold pays 21.4% on its gain once, at the end. Dividend tax and wash sales ignored for all.
  * Only aggregates are logged (free-tier log cap 10 KB; no raw data export).
"""

START = (1999, 3, 10)
END = (2026, 12, 18)
COST = 0.0010          # per switch, fraction of equity
BORROW_SPREAD = 0.005  # financing above T-bills; an extra drag is then calibrated to each real fund
FEE = 0.0095           # leveraged ETF expense ratio
ST, LT = 0.35, 0.214

TBILL = {1999: 4.64, 2000: 5.82, 2001: 3.39, 2002: 1.60, 2003: 1.01, 2004: 1.37, 2005: 3.15, 2006: 4.73,
         2007: 4.36, 2008: 1.37, 2009: 0.15, 2010: 0.14, 2011: 0.05, 2012: 0.09, 2013: 0.06, 2014: 0.03,
         2015: 0.05, 2016: 0.32, 2017: 0.93, 2018: 1.94, 2019: 2.06, 2020: 0.37, 2021: 0.05, 2022: 2.02,
         2023: 5.07, 2024: 4.97, 2025: 4.10, 2026: 3.70}


class Tqqq200(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(100000)
        self.syms = {t: self.add_equity(t, Resolution.DAILY).symbol for t in ["SPY", "QQQ", "TQQQ", "QLD", "UPRO", "SSO"]}
        self.rows = []  # (date, spy, qqq, tqqq, qld)

    def on_data(self, data):
        b = {t: data.bars[s].close if data.bars.contains_key(s) else None for t, s in self.syms.items()}
        if b["SPY"] is None or b["QQQ"] is None:
            return
        self.rows.append((self.time.date(), b["SPY"], b["QQQ"], b["TQQQ"], b["QLD"], b["UPRO"], b["SSO"]))

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def rets(px):
        return [0.0] + [px[i] / px[i - 1] - 1 if px[i] and px[i - 1] else None for i in range(1, len(px))]

    def lev(self, r, L, rf, extra=0.0):
        return [0.0 if x is None else L * x - (L - 1) * (f + BORROW_SPREAD) / 252 - (FEE + extra) / 252
                for x, f in zip(r, rf)]

    def calibrate(self, r_under, real, L, rf):
        """Extra yearly drag that makes the synthetic fund's CAGR match the real fund over their overlap."""
        n = len(real)
        i_s = next(i for i in range(1, n) if real[i] is not None)
        yrs = (self.dts[-1] - self.dts[i_s - 1]).days / 365.25
        g_real = math.prod(1 + (real[i] or 0.0) for i in range(i_s, n)) ** (1 / yrs) - 1
        lo, hi = -0.10, 0.20
        for _ in range(40):
            mid = (lo + hi) / 2
            syn = self.lev(r_under, L, rf, mid)
            g = math.prod(1 + syn[i] for i in range(i_s, n)) ** (1 / yrs) - 1
            lo, hi = (mid, hi) if g > g_real else (lo, mid)
        syn0 = self.lev(r_under, L, rf, 0.0)
        g0 = math.prod(1 + syn0[i] for i in range(i_s, n)) ** (1 / yrs) - 1
        return mid, i_s, g_real, g0

    def sim(self, i0, i1, ret, sig, rf, lag=0):
        """Return (equity list, switches, trades list, after-tax final multiple). sig[i] = in-market at close i."""
        eq = [1.0]
        pos = None
        n_sw = 0
        trades = []
        lot_start_val, lot_start_i = None, None
        st_net, lt_net, carry, taxes = 0.0, 0.0, 0.0, 0.0
        interest = 0.0
        e = 1.0
        for i in range(i0 + 1, i1 + 1):
            want = sig[i - 1 - lag]
            if want != pos:
                if pos is not None:
                    n_sw += 1
                    e *= (1 - COST)
                if want:
                    lot_start_val, lot_start_i = e, i - 1
                elif pos:
                    g = e - lot_start_val
                    trades.append(e / lot_start_val - 1)
                    if (self.dts[i - 1] - self.dts[lot_start_i]).days > 365:
                        lt_net += g
                    else:
                        st_net += g
                pos = want
            if pos:
                e *= 1 + ret[i]
            else:
                inc = e * rf[i]
                interest += inc
                e += inc
            last_day = (i == i1)
            year_end = last_day or self.dts[i + 1].year != self.dts[i].year
            if last_day and pos:
                g = e - lot_start_val
                trades.append(e / lot_start_val - 1)
                if (self.dts[i] - self.dts[lot_start_i]).days > 365:
                    lt_net += g
                else:
                    st_net += g
            if year_end:
                st_net += interest
                interest = 0.0
                tot = st_net + lt_net + carry
                if tot > 0:
                    sa, la = st_net + carry, lt_net  # carried losses offset short-term first
                    if sa < 0:
                        la, sa = la + sa, 0.0
                    if la < 0:
                        sa, la = sa + la, 0.0
                    tax = ST * sa + LT * la
                    carry = 0.0
                else:
                    tax = 0.0
                    carry = tot
                e -= tax
                taxes += tax
                st_net = lt_net = 0.0
                if pos and not last_day:
                    # gains already accrued stay unrealized; scale lot so the paid tax isn't counted again
                    lot_start_val -= tax
            eq.append(e)
        return eq, n_sw, trades

    def pre_tax_curve(self, i0, i1, ret, sig, rf, lag=0):
        e, pos, eq, n = 1.0, None, [1.0], 0
        for i in range(i0 + 1, i1 + 1):
            want = True if sig is None else sig[i - 1 - lag]
            if want != pos and pos is not None:
                e *= (1 - COST)
                n += 1
            pos = want
            e *= (1 + ret[i]) if pos else (1 + rf[i])
            eq.append(e)
        return eq, n

    def stats(self, eq, i0, i1):
        yrs = (self.dts[i1] - self.dts[i0]).days / 365.25
        cagr = eq[-1] ** (1 / yrs) - 1
        pk, mdd = eq[0], 0.0
        for x in eq:
            pk = max(pk, x)
            mdd = max(mdd, 1 - x / pk)
        return cagr, mdd

    def yearly(self, eq, i0):
        out, prev = {}, 1.0
        for k in range(1, len(eq)):
            i = i0 + k
            if i + 1 >= len(self.dts) or self.dts[i + 1].year != self.dts[i].year:
                out[self.dts[i].year] = eq[k] / prev - 1
                prev = eq[k]
        return out

    # ---------------------------------------------------------------- main
    def on_end_of_algorithm(self):
        R = self.rows
        self.dts = [r[0] for r in R]
        n = len(R)
        spy = [r[1] for r in R]
        qqq = [r[2] for r in R]
        rf = [TBILL.get(dt.year, 3.0) / 100 / 252 for dt in self.dts]
        r_spy, r_qqq = self.rets(spy), self.rets(qqq)
        reals = {k: self.rets([r[j] for r in R]) for k, j in [("TQQQ", 3), ("QLD", 4), ("UPRO", 5), ("SSO", 6)]}
        r_tq_real = reals["TQQQ"]
        r_spy = [x or 0.0 for x in r_spy]
        r_qqq = [x or 0.0 for x in r_qqq]
        cal = {}
        for k, under, L in [("TQQQ", r_qqq, 3), ("QLD", r_qqq, 2), ("UPRO", r_spy, 3), ("SSO", r_spy, 2)]:
            x, i_s, g_real, g0 = self.calibrate(under, reals[k], L, rf)
            cal[k] = (x, i_s)
            self.log(f"CAL {k} from {self.dts[i_s-1]}: real {g_real:.1%}/yr, uncalibrated synthetic {g0:.1%}, "
                     f"extra drag {x:.2%}/yr")
        tq0 = cal["TQQQ"][1]
        r3, r2 = self.lev(r_qqq, 3, rf, cal["TQQQ"][0]), self.lev(r_qqq, 2, rf, cal["QLD"][0])
        s3, s2 = self.lev(r_spy, 3, rf, cal["UPRO"][0]), self.lev(r_spy, 2, rf, cal["SSO"][0])

        def sma_sig(px, L, band=0.0):
            sig, s, prev = [False] * n, 0.0, False
            for i in range(n):
                s += px[i]
                if i >= L:
                    s -= px[i - L]
                if i >= L - 1:
                    m = s / L
                    if band == 0:
                        prev = px[i] > m
                    else:
                        if prev and px[i] < m * (1 - band):
                            prev = False
                        elif (not prev) and px[i] > m * (1 + band):
                            prev = True
                    sig[i] = prev
            return sig

        q200, q100, q50 = sma_sig(qqq, 200), sma_sig(qqq, 100), sma_sig(qqq, 50)
        q200b = sma_sig(qqq, 200, 0.02)
        p200 = sma_sig(spy, 200)
        p200b, p100, p50 = sma_sig(spy, 200, 0.02), sma_sig(spy, 100), sma_sig(spy, 50)
        i0 = 200  # first day with a 200-day signal

        def idx(y, m, d_):
            return next(i for i in range(n) if self.dts[i] >= date(y, m, d_))

        i_end = n - 1
        self.log(f"DATA {self.dts[0]}..{self.dts[-1]} days={n}; signal from {self.dts[i0]}")

        variants = [
            ("SPY B&H", r_spy, None, 0),
            ("QQQ B&H", r_qqq, None, 0),
            ("3xQQQ B&H", r3, None, 0),
            ("QQQ 200", r_qqq, q200, 0),
            ("3x 200 lag0", r3, q200, 0),
            ("3x 200 lag1", r3, q200, 1),
            ("3x 100", r3, q100, 0),
            ("3x 50", r3, q50, 0),
            ("3x 200 band2%", r3, q200b, 0),
            ("2x 200", r2, q200, 0),
            ("3xSPY 200", s3, p200, 0),
            ("2xSPY 200", s2, p200, 0),
            ("3xSPY 200 lag1", s3, p200, 1),
            ("3xSPY 200 band2%", s3, p200b, 0),
            ("3xSPY 100", s3, p100, 0),
            ("3xSPY 50", s3, p50, 0),
            ("2xSPY 200 lag1", s2, p200, 1),
        ]
        windows = [("2000-26", i0, i_end), ("2003-26", idx(2003, 1, 2), i_end), ("2010-26", tq0 - 1, i_end),
                   ("H1", i0, idx(2013, 6, 1)), ("H2", idx(2013, 6, 1), i_end)]

        curves = {}
        self.log("TABLE name | window: CAGR maxDD [afterTax] switches")
        for name, ret, sig, lag in variants:
            parts = []
            for wn, a, b in windows:
                eq, nsw = self.pre_tax_curve(a, b, ret, sig, rf, lag)
                c, dd = self.stats(eq, a, b)
                if wn in ("2000-26", "2010-26"):
                    yrs = (self.dts[b] - self.dts[a]).days / 365.25
                    if sig is None:
                        at = (1 + (eq[-1] - 1) * (1 - LT)) ** (1 / yrs) - 1
                    else:
                        teq, _, _ = self.sim(a, b, ret, sig, rf, lag)
                        at = teq[-1] ** (1 / yrs) - 1
                    parts.append(f"{wn} {c:.1%} {dd:.0%} [{at:.1%}] {nsw}")
                else:
                    parts.append(f"{wn} {c:.1%} {dd:.0%}")
                if wn == "2000-26":
                    curves[name] = eq
            self.log(f"T {name}: " + " | ".join(parts))

        # real TQQQ version from 2010
        rt = [x or 0.0 for x in r_tq_real]
        ru = [x or 0.0 for x in reals["UPRO"]]
        up0 = cal["UPRO"][1]
        for nm, rr, sig, a0 in [("realTQQQ B&H", rt, None, tq0 - 1), ("realTQQQ 200", rt, q200, tq0 - 1),
                                ("realUPRO B&H", ru, None, up0 - 1), ("realUPRO 200", ru, p200, up0 - 1),
                                ("SPY B&H same", r_spy, None, up0 - 1)]:
            eq, nsw = self.pre_tax_curve(a0, i_end, rr, sig, rf)
            c, dd = self.stats(eq, a0, i_end)
            yrs = (self.dts[i_end] - self.dts[a0]).days / 365.25
            at = (1 + (eq[-1] - 1) * (1 - LT)) ** (1 / yrs) - 1 if sig is None else \
                self.sim(a0, i_end, rr, sig, rf)[0][-1] ** (1 / yrs) - 1
            self.log(f"T {nm}: from {self.dts[a0]} {c:.1%} {dd:.0%} [{at:.1%}] {nsw}")

        # blends: SPY core + 3x200 sleeve, rebalanced every January (pre-tax)
        sig_ret = [0.0] * n
        pos = None
        for i in range(i0 + 1, n):
            want = q200[i - 1]
            c = (1 - COST) if (pos is not None and want != pos) else 1.0
            pos = want
            sig_ret[i] = c * ((1 + r3[i]) if pos else (1 + rf[i])) - 1
        for w in (0.2, 0.3, 0.5):
            a_, b_ = 1 - w, w
            eq = [1.0]
            for i in range(i0 + 1, n):
                if self.dts[i].year != self.dts[i - 1].year:
                    tot = a_ + b_
                    a_, b_ = tot * (1 - w), tot * w
                a_ *= 1 + r_spy[i]
                b_ *= 1 + sig_ret[i]
                eq.append(a_ + b_)
            c, dd = self.stats(eq, i0, n - 1)
            self.log(f"BLEND {1-w:.0%} SPY + {w:.0%} 3x200: {c:.1%}/yr maxDD {dd:.0%}")

        # yearly table
        ys = {k: self.yearly(curves[k], i0) for k in ["SPY B&H", "QQQ B&H", "3xQQQ B&H", "3x 200 lag0", "2x 200", "3xSPY 200", "2xSPY 200"]}
        self.log("YEAR SPY QQQ 3xBH 3x200 2x200 3xSPY200 2xSPY200")
        for y in sorted(ys["SPY B&H"]):
            self.log(f"Y {y} " + " ".join(f"{ys[k][y]*100:.0f}" for k in ys))

        cp = curves["SPY B&H"]
        sp = ys["SPY B&H"]
        for nm in ["3x 200 lag0", "2x 200", "3xSPY 200", "2xSPY 200"]:
            st, cs = ys[nm], curves[nm]
            ex = sorted(((st[y] - sp[y]), y) for y in sp)
            keep = [y for _, y in ex[:-3]]
            g_s = math.prod(1 + st[y] for y in keep) ** (1 / len(keep)) - 1
            g_p = math.prod(1 + sp[y] for y in keep) ** (1 / len(keep)) - 1
            lost = sum(1 for y in sp if st[y] < sp[y])
            out = [f"R {nm}: noBest3 {g_s:.1%} vs SPY {g_p:.1%} (drop {sorted(y for _, y in ex[-3:])}); behind SPY {lost}/{len(sp)} yrs"]
            for yrs in (5, 10):
                L = int(252 * yrs)
                w, ws, wp, cnt = 0, 9, 9, 0
                for k in range(0, len(cs) - L):
                    gs = (cs[k + L] / cs[k]) ** (1 / yrs) - 1
                    gp = (cp[k + L] / cp[k]) ** (1 / yrs) - 1
                    cnt += 1
                    w += gs > gp
                    ws, wp = min(ws, gs), min(wp, gp)
                out.append(f"roll{yrs}y beats {w/cnt:.0%}, worst {ws:.1%} vs {wp:.1%}")
            self.log("; ".join(out))
        for nm, rr, sg in [("3x 200", r3, q200), ("3xSPY 200", s3, p200), ("2xSPY 200", s2, p200)]:
            _, _, tr = self.sim(i0, i_end, rr, sg, rf, 0)
            m = sum(tr) / len(tr)
            sd = (sum((x - m) ** 2 for x in tr) / (len(tr) - 1)) ** 0.5
            srt = sorted(tr)
            self.log(f"TRADES {nm} n={len(tr)} mean {m:.1%} +/- {1.96*sd/len(tr)**0.5:.1%} median {srt[len(tr)//2]:.1%} "
                     f"wins {sum(1 for x in tr if x > 0)/len(tr):.0%} worst {srt[0]:.0%} top5 {[f'{x:.0%}' for x in srt[-5:]]} rest {sum(srt[:-5]):.0%}")
