# region imports
from AlgorithmImports import *
import numpy as np
import pandas as pd
# endregion
"""
SPMO vs S12 momentum. Rules: results/spmo-vs-s12-prereg.md
Several virtual accounts are run side by side from daily closes, so every version uses the same data in one backtest.
Orders decided on the close before a rebalance day are filled at later closes: sells on day 1, buys on day 2.
UNIVERSE "spy" = S&P 500 members from 2010 | "top500" = 500 largest US companies from 1999.
"""
UNIVERSE = "spy"
TOP, OUT_RANK, SLIP = 15, 30, 0.0010
ST, LT = 0.35, 0.214


class Book:
    def __init__(self, name, kind, day, regime, tax, start):
        self.name, self.kind, self.day, self.regime, self.tax, self.start = name, kind, day, regime, tax, pd.Timestamp(start)
        self.cash, self.pos, self.sells, self.buys, self.target, self.wait = 1.0, {}, [], [], None, 0
        self.st = self.lt = self.oi = 0.0      # realised this year
        self.cs = self.cl = 0.0                # loss carry-forwards (negative)
        self.year = None
        self.live = False
        self.first = None
        self.nav = []                          # (date, value)
        self.trades = self.wins = 0
        self.paid = 0.0

    def value(self):
        return self.cash + sum(p[0] for p in self.pos.values())

    def realise(self, gain, bought, date):
        if (date - bought).days > 365:
            self.lt += gain
        else:
            self.st += gain

    def due(self, st, lt, oi):
        st += self.cs
        lt += self.cl
        if st < 0 < lt:
            m = min(-st, lt); st += m; lt -= m
        elif lt < 0 < st:
            m = min(-lt, st); lt += m; st -= m
        return ST * max(st, 0) + LT * max(lt, 0) + ST * oi, min(st, 0), min(lt, 0)

    def pay_tax(self, date):
        t, self.cs, self.cl = self.due(self.st, self.lt, self.oi)
        self.st = self.lt = self.oi = 0.0
        self.paid += t
        short = max(t - self.cash, 0)
        if short > 0:
            f = short / sum(p[0] for p in self.pos.values()) / (1 - SLIP)
            for p in self.pos.values():
                out = p[0] * f
                self.cash += out * (1 - SLIP)
                self.realise(out * (1 - SLIP) - p[1] * f, p[2], date)
                p[0] -= out
                p[1] *= 1 - f
        self.cash -= t

    def after_tax(self, date):
        """value if everything were sold today and all tax paid"""
        if not self.tax:
            return self.value()
        st, lt, v = self.st, self.lt, self.cash
        for val, cost, bought in self.pos.values():
            v += val * (1 - SLIP)
            g = val * (1 - SLIP) - cost
            if (date - bought).days > 365:
                lt += g
            else:
                st += g
        return v - self.due(st, lt, self.oi)[0]

    def sell(self, s, date):
        val, cost, bought = self.pos.pop(s)
        out = val * (1 - SLIP)
        self.cash += out
        self.realise(out - cost, bought, date)
        self.trades += 1
        self.wins += out > cost

    def step(self, date, grow, price_ok, rf):
        """one trading day: grow = {symbol: today's close / yesterday's close}"""
        if self.tax and self.year is not None and date.year != self.year:
            self.pay_tax(date)
        self.year = date.year
        if self.cash > 0:
            i = self.cash * rf / 252
            self.cash += i
            self.oi += i
        for s, p in self.pos.items():
            p[0] *= grow.get(s, 1.0)
        if self.kind == "clone":
            if self.target is not None:
                if self.wait > 0:
                    self.wait -= 1
                else:
                    v = self.value()
                    old = {s: p[0] / v for s, p in self.pos.items()}
                    turn = sum(abs(self.target.get(s, 0) - old.get(s, 0)) for s in set(old) | set(self.target))
                    v *= 1 - 0.0005 * turn
                    self.pos = {s: [w * v, w * v, date] for s, w in self.target.items()}
                    self.cash = v * (1 - sum(self.target.values()))
                    self.target = None
            for p in self.pos.values():
                p[0] *= 1 - 0.0013 / 252
        else:
            if self.sells:
                for s in self.sells:
                    if s in self.pos:
                        self.sell(s, date)
                self.sells = []
            elif self.buys:
                nav = self.value()
                for s in self.buys:
                    a = min(nav / TOP, self.cash * 0.99)
                    if a > nav * 0.002 and s not in self.pos and price_ok(s):
                        self.cash -= a
                        self.pos[s] = [a * (1 - SLIP), a, date]
                self.buys = []
        if self.pos and self.first is None:
            self.first = date
        self.nav.append((date, self.value(), self.after_tax(date)))


class SpmoVsS12(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2010 if UNIVERSE == "spy" else 1999, 1, 1)
        self.set_end_date(2026, 11, 27)
        self.set_cash(100000)
        self.universe_settings.resolution = Resolution.DAILY
        spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.sym, self.size = {}, {}           # id text -> Symbol, id text -> market value
        self.spy = self.key(spy)
        if UNIVERSE == "spy":
            self.add_universe(self.universe.etf(spy, self.universe_settings, self.etf_members))
            s, w = "2010-01-01", "2015-10-12"
            self.books = [Book(f"{n}|{'net' if t else 'gross'}|{b[:4]}", "s12", d, r, t, b)
                          for n, d, r in (("S12 d1", 1, True), ("S12 d15", 15, True), ("S12 d1 nofilter", 1, False)) for t in (False, True) for b in (w, s)]
            self.books += [Book(f"S12 d1|net|{y}", "s12", 1, True, True, f"{y}-01-01") for y in (2013, 2017, 2018, 2019, 2020, 2021)]
        else:
            self.universe_settings.schedule.on(self.date_rules.month_start())
            self.add_universe(self.top500)
            s = "1999-01-01"
            self.books = [Book(f"{n}|{'net' if t else 'gross'}|{b[:4]}", "s12", d, r, t, b)
                          for n, d, r in (("S12 d1", 1, True), ("S12 d15", 15, True)) for t in (False, True) for b in (s, "2000-01-01", "2005-01-01")]
        self.books.append(Book("CLONE|gross", "clone", 15, False, False, s))
        self.done = {1: None, 15: None}
        self.mark = None
        self.blocked = 0
        self.schedule.on(self.date_rules.every_day(spy), self.time_rules.after_market_open(spy, 30), self.daily)

    def key(self, symbol):
        k = str(symbol.id) if hasattr(symbol, "id") else str(symbol)
        self.sym.setdefault(k, symbol)
        return k

    def etf_members(self, constituents):
        self.size = {self.key(c.symbol): float(c.weight) for c in constituents if c.symbol is not None and c.weight}
        return [self.sym[k] for k in self.size]

    def top500(self, fundamental):
        f = [x for x in fundamental if x.has_fundamental_data and x.market_cap > 0 and x.price > 1]
        f.sort(key=lambda x: x.market_cap, reverse=True)
        self.size = {self.key(x.symbol): float(x.market_cap) for x in f[:500]}
        return [self.sym[k] for k in self.size]

    def daily(self):
        for d in (1, 15):
            key = (self.time.year, self.time.month)
            if self.done[d] != key and self.time.day >= d and self.size:
                self.done[d] = key
                self.run_pass(d)

    def panel(self):
        syms = set(self.size) | {self.spy}
        for b in self.books:
            syms |= set(b.pos) | set(b.buys) | set(b.target or {})
        h = self.history([self.sym[k] for k in syms], 300, Resolution.DAILY)
        if h.empty:
            return None
        c = h["close"].unstack(level=0)
        c.columns = [str(x.id) if hasattr(x, "id") else str(x) for x in c.columns]
        c.index = (pd.DatetimeIndex(c.index) - pd.Timedelta(minutes=1)).normalize()   # a bar stamped midnight belongs to the day before
        c = c[~c.index.duplicated(keep="last")].sort_index()
        return c.loc[c[self.spy].notna()] if self.spy in c else None

    def advance(self, c):
        """bring every account up to the last close in the panel"""
        f = c.ffill()
        dates = [d for d in f.index if self.mark is None or d > self.mark]
        if self.mark is None:
            self.mark = f.index[-1]
            return
        g = f / f.shift(1)
        ok = c.notna()
        for d in dates:
            row = g.loc[d]
            row = row[row.notna()].to_dict()
            okr = ok.loc[d]
            rf = float(self.risk_free_interest_rate_model.get_interest_rate(d))
            for b in self.books:
                if b.live:
                    b.step(d, row, lambda s: s in okr.index and bool(okr[s]), rf)
        self.mark = f.index[-1]

    def run_pass(self, day):
        c = self.panel()
        if c is None or len(c) < 253:
            return
        self.advance(c)
        f = c.ffill()
        today = pd.Timestamp(self.time.date())
        for b in self.books:
            if not b.live and today >= b.start:
                b.live = True
        members = [s for s in self.size if s in f]
        last, full = f.iloc[-1], f.iloc[-253]
        m = [s for s in members if not np.isnan(last[s]) and not np.isnan(full[s])]
        score = sum(last[m] / f[m].iloc[-1 - k] - 1 for k in (21, 63, 126, 252)) / 4
        ranked = list(score.sort_values(ascending=False).index)
        rank = {s: i + 1 for i, s in enumerate(ranked)}
        spy = f[self.spy]
        ma50 = f[members].iloc[-50:].mean()
        block = spy.iloc[-1] < spy.iloc[-200:].mean() or (last[members] < ma50).mean() > 0.5
        self.blocked += block and day == 1
        for b in self.books:
            if not b.live or b.day != day:
                continue
            if b.kind == "s12":
                b.sells = [s for s in b.pos if rank.get(s, 10 ** 6) > OUT_RANK]
                if not b.sells:
                    b.sells = [None]           # keeps buys on day 2
                b.buys = []
                if not (b.regime and block):
                    keep = [s for s in b.pos if s not in b.sells]
                    b.buys = [s for s in ranked[:TOP] if s not in keep][:max(TOP - len(keep), 0)]
            elif self.time.month in (3, 9) or not b.pos:
                b.target = self.clone_weights(f, members, set(b.pos))
                b.wait = 1

    def clone_weights(self, f, members, held):
        per = f.index.to_period("M")
        now = pd.Period(self.time.strftime("%Y-%m"), "M")
        ends = [i for i in range(len(f)) if i + 1 == len(f) or per[i] != per[i + 1]]
        a = [i for i in ends if per[i] == now - 14]
        e = [i for i in ends if per[i] == now - 2]
        i0, i1 = (a[0] if a else 0), e[0]
        x = f[members].iloc[i0:i1 + 1]
        x = x.loc[:, x.iloc[0].notna()]
        r = (x.iloc[-1] / x.iloc[0] - 1) / x.pct_change().iloc[1:].std()
        r = r.replace([np.inf, -np.inf], np.nan).dropna()
        z = ((r - r.mean()) / r.std()).clip(-3, 3)
        sc = pd.Series(np.where(z > 0, 1 + z, 1 / (1 - z)), z.index).sort_values(ascending=False)
        order = list(sc.index)
        pick = order[:80]
        pick += [s for s in order[80:120] if s in held][:20]
        pick += [s for s in order[80:] if s not in pick][:100 - len(pick)]
        tot = sum(self.size.values())
        mw = pd.Series({s: self.size[s] / tot for s in pick})
        w = mw * sc[pick]
        w /= w.sum()
        cap = np.minimum(0.09, 3 * mw)
        cap = cap * max(1.0, 1.0001 / cap.sum())
        for _ in range(50):
            over = w > cap + 1e-12
            if not over.any():
                break
            extra = (w[over] - cap[over]).sum()
            w[over] = cap[over]
            room = w < cap - 1e-12
            if not room.any():
                break
            w[room] += extra * w[room] / w[room].sum()
        return (w / w.sum()).to_dict()

    def on_end_of_algorithm(self):
        c = self.panel()
        if c is not None:
            self.advance(c)
        self.log(f"END universe={UNIVERSE} last close {self.mark.date()} blocked months {self.blocked}")
        for b in self.books:
            n = pd.DataFrame(b.nav, columns=["d", "v", "a"]).set_index("d")
            n = n[n.index >= b.first]
            dd = (n.v / n.v.cummax() - 1).min() * 100
            self.log(f"BOOK {b.name} first {b.first.date()} v {n.v.iloc[-1]:.4f} net {n.a.iloc[-1]:.4f} DD {dd:.1f} trades {b.trades} win {b.wins} tax {b.paid:.3f} held {len(b.pos)}")
            if b.name in ("S12 d1|gross|2015", "S12 d15|gross|2015", "CLONE|gross", "S12 d1|gross|1999", "S12 d1|net|2015"):
                m = n.v.groupby(n.index.to_period("M")).last()
                self.log(f"MONTHLY {b.name} from {m.index[0]} " + " ".join(f"{x:.3g}" if x < 10 else f"{x:.4g}" for x in m))
