# region imports
from AlgorithmImports import *
# endregion
"""
Candidate 1 realism check: SPY core + UPRO on oversold days (IBS), with the signal read BEFORE the close.
The free daily test reads IBS at the same close it trades. Here IBS uses only the day's range up to the read
time, and the trade fills either at the official close (market-on-close order) or at the next minute's bid/ask.
Virtual books, real minute prices (split and dividend adjusted; QC's TOTAL_RETURN mode only adds dividends without reinvesting them), T-bill cash, NJ tax with FIFO lots. 2010-2026.
Books: C = close signal, close fill (same as the free test); M45 = 15:45 signal, close fill;
Q45 = 15:45 signal, quote fill; Q55 / Q58 = 15:55 / 15:58 signal, quote fill; K = constant same average; S = SPY.
"""
RATES = {2010: .001, 2011: .001, 2012: .001, 2013: .001, 2014: .001, 2015: .001, 2016: .003, 2017: .009, 2018: .019,
         2019: .021, 2020: .004, 2021: .0005, 2022: .02, 2023: .051, 2024: .05, 2025: .042, 2026: .038}
ST, LT = .35, .214


class Bk:
    def __init__(s, core, ext, tax):
        s.core, s.ext, s.tax = core, ext, tax
        s.u = {"C": 0., "X": 0.}; s.lots = {"C": [], "X": []}; s.cash = 1.; s.st = s.lt = s.carry = s.i = 0.
        s.on = 0.; s.pk = 1.; s.dd = 0.; s.n = 0; s.yr = {}; s.v0 = 1.; s.started = False

    def val(s, p): return s.cash + s.u["C"] * p["C"] + s.u["X"] * p["X"]

    def to(s, a, dollars, mid, buy, sell, day):
        dv = dollars - s.u[a] * mid
        if abs(dv) < 1e-9: return
        s.n += 1
        if dv > 0:
            q = dv / mid; s.lots[a].append([day, q, buy]); s.u[a] += q; s.cash -= q * buy
        else:
            q = min(-dv / mid, s.u[a]); s.cash += q * sell; s.u[a] -= q
            while q > 1e-12 and s.lots[a]:
                L = s.lots[a][0]; k = min(q, L[1]); g = k * (sell - L[2])
                if (day - L[0]).days > 365: s.lt += g
                else: s.st += g
                L[1] -= k; q -= k
                if L[1] <= 1e-12: s.lots[a].pop(0)

    def year_end(s):
        if s.tax:
            sh = s.st + s.i + s.carry; lo = s.lt; t = 0.; s.carry = 0.
            if sh + lo <= 0: s.carry = sh + lo
            else:
                if sh < 0: lo += sh; sh = 0.
                if lo < 0: sh += lo; lo = 0.
                t = ST * sh + LT * lo
            s.cash -= t
        s.st = s.lt = s.i = 0.


class IbsTilt(QCAlgorithm):
    def initialize(self):
        self.set_start_date(2010, 1, 4); self.set_end_date(2026, 12, 18); self.set_cash(100000)
        self.sy = {}
        for k, t in (("C", "SPY"), ("X", "UPRO")):
            e = self.add_equity(t, Resolution.MINUTE); e.set_data_normalization_mode(DataNormalizationMode.ADJUSTED); self.sy[k] = e.symbol
        self.hi = self.lo = None; self.pday = None; self.last = None; self.pyr = None
        self.state = {"C": 0, "M45": 0, "Q45": 0, "Q55": 0, "Q58": 0}; self.agree = [0, 0]; self.days = 0; self.ondays = 0; self.spr = []
        self.bk = {}
        for n, c, x in (("C", .8, .2), ("M45", .8, .2), ("Q45", .8, .2), ("Q55", .8, .2), ("Q58", .8, .2), ("K", .8, .2), ("S", 1., 0.)):
            self.bk[n] = Bk(c, x, False); self.bk[n + "t"] = Bk(c, x, True)
        self.schedule.on(self.date_rules.every_day(self.sy["C"]), self.time_rules.before_market_close(self.sy["C"], 15), lambda: self.quote("45"))
        self.schedule.on(self.date_rules.every_day(self.sy["C"]), self.time_rules.before_market_close(self.sy["C"], 5), lambda: self.quote("55"))
        self.schedule.on(self.date_rules.every_day(self.sy["C"]), self.time_rules.before_market_close(self.sy["C"], 2), lambda: self.quote("58"))
        self.pend = {}

    def ibs(self, c): return .5 if self.hi is None or self.hi <= self.lo else (c - self.lo) / (self.hi - self.lo)

    def step(self, k, x):
        if x < .2: self.state[k] = 1
        elif x > .8: self.state[k] = 0

    def quote(self, tag):
        x = self.ibs(self.securities[self.sy["C"]].price)
        if tag == "45": self.step("M45", x); self.step("Q45", x)
        else: self.step("Q" + tag, x)
        self.pend["Q" + tag] = True                      # filled on the next minute bar

    def on_data(self, d):
        b = d.bars.get(self.sy["C"])
        if b is None: return
        day = self.time.date()
        if day != self.pday:
            if self.pday is not None: self.close_day(self.pday, day)
            self.pday = day; self.hi, self.lo = b.high, b.low
        self.hi = max(self.hi, b.high); self.lo = min(self.lo, b.low)
        if self.pend:
            for n in list(self.pend):
                self.fill(n, self.state[n], day, True)
            self.pend = {}
        self.last = {k: self.securities[s].price for k, s in self.sy.items()}

    def px(self, quotes):
        out = {}
        for k, s in self.sy.items():
            z = self.securities[s]; m = z.price; h = .0005 if k == "C" else .001
            if quotes and z.bid_price > 0 and z.ask_price > z.bid_price and (z.ask_price / z.bid_price - 1) < .02:
                h = max(.5 * (z.ask_price - z.bid_price) / m, .0001) + .0002
                if k == "X": self.spr.append(h)
            out[k] = (m, m * (1 + h), m * (1 - h))
        return out

    def fill(self, n, t, day, quotes, px=None):
        p = px or self.px(quotes)
        for b in (self.bk[n], self.bk[n + "t"]):
            if not b.started: continue
            if t != b.on:
                v = b.val({k: q[0] for k, q in p.items()}); have = b.cash + b.u["X"] * p["X"][0]
                b.to("X", max(min(b.ext * v * t, have * .998), 0), *p["X"], day); b.on = t

    def close_day(self, day, nxt):
        m = self.last; p = {k: (m[k], m[k] * (1 + (.0005 if k == "C" else .001)), m[k] * (1 - (.0005 if k == "C" else .001))) for k in m}
        self.step("C", self.ibs(m["C"])); self.days += 1; self.ondays += self.state["C"]
        self.agree[0] += self.state["C"] == self.state["M45"]; self.agree[1] += self.state["C"] == self.state["Q55"]
        rf = RATES[day.year] / 252; new = nxt.year != day.year
        for n, b in self.bk.items():
            if not b.started: b.to("C", b.core, *p["C"], day); b.started = True
            i = b.cash * rf if b.cash > 0 else 0; b.cash += i; b.i += i
            base = n[:-1] if n.endswith("t") else n
            if base in ("C", "M45"): self.fill_one(b, self.state[base], p, day)
            if base == "K" and b.on == 0: self.fill_one(b, .38, p, day)
            if new:
                b.year_end(); v = b.val(m)
                if b.core < 1:
                    b.to("C", b.core * v, *p["C"], day)
                    if b.on: b.to("X", max(min(b.ext * b.val(m) * b.on, b.cash + b.u["X"] * m["X"]), 0), *p["X"], day)
            v = b.val(m); b.pk = max(b.pk, v); b.dd = max(b.dd, 1 - v / b.pk)
            if new: b.yr[day.year] = v / b.v0 - 1; b.v0 = v

    def fill_one(self, b, t, p, day):
        if t != b.on:
            v = b.val({k: q[0] for k, q in p.items()}); have = b.cash + b.u["X"] * p["X"][0]
            b.to("X", max(min(b.ext * v * t, have * .998), 0), *p["X"], day); b.on = t

    def on_end_of_algorithm(self):
        self.close_day(self.pday, self.pday); m = self.last; y = self.days / 252.
        self.log(f"last bar {self.pday} days {self.days} time on {self.ondays / self.days:.3f} agree45 {self.agree[0] / self.days:.3f} agree55 {self.agree[1] / self.days:.3f} avg UPRO cost {sum(self.spr) / max(len(self.spr), 1):.5f}")
        for n, b in self.bk.items():
            v = b.val(m); b.yr[self.pday.year] = v / b.v0 - 1
            if n.endswith("t"):
                for a in ("C", "X"): b.to(a, 0, m[a], m[a], m[a], self.pday)
                b.year_end(); self.log(f"{n} after-tax {100 * (b.cash ** (1 / y) - 1):.2f}")
            else:
                self.log(f"{n} CAGR {100 * (v ** (1 / y) - 1):.2f} DD {100 * b.dd:.1f} trades/yr {b.n / y:.0f} | " + " ".join(f"{k % 100}:{100 * r:.0f}" for k, r in b.yr.items()))
