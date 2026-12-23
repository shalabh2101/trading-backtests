# region imports
from AlgorithmImports import *
# endregion
"""
SOXL puts 50% below the price, cash-secured, tiers, 50% profit exit, wheel out with calls.
Source: UP Vibe, "How to Make Money With SOXL Selling Options" (youtu.be/ijQPtyUyGPM), 2026-12-20.

Virtual books at natural bid/ask on real SOXL option quotes, $74k each, all in one run.
RULES (S = stated in the video, A = assumed)
  S sell only on red days                      A SOXL at 15:00 ET below the previous close
  S about one month                            A expiry nearest 30 days (21-45) that lists a usable strike
  S strike 50% below the price                 A nearest listed strike at or below, skip if bid < $0.05
  S tiers at lower strikes if it keeps falling A 3 tiers, 1/3 of equity each, tiers 2/3 at -20%/-40% from the tier-1 entry
  S close at 50% of the premium                A buy at the ask once ask <= half the credit (checked hourly)
  S no stop                                    A hold to expiry, take the shares
  S calls at/near the money on assigned shares A first strike >= price, ~30 days, held to expiry
  S no calls in a new uptrend                  A SOXX above its 50-day average
  S cash earns interest                        A BIL total return; "x" books earn nothing on cash locked behind puts
Options are closed the day before each SOXL split (2015-05-20 4:1, 2021-03-02 15:1). No early assignment.
"""
START = (2012, 1, 3)
END = (2026, 12, 21)
CAP = 74000.0
FEE = 0.05          # Robinhood: no commission, small regulatory fees, $ per contract per side
MIN_BID = 0.05
SPLITS = {datetime(2015, 5, 20).date(): 4, datetime(2021, 3, 2).date(): 15}
PRE_SPLIT = {datetime(2015, 5, 19).date(), datetime(2021, 3, 1).date()}
HALF = 2019         # first year of the second half
MODE = "filters"    # "base" = the eight versions; "filters" = new puts only in a "good market" (all fixed before the run)
FILTERS = ["none", "SOXX>200", "SPY>200", "SOXX>50", "VIX<20", "SOXX>200+VIX<20", "all4", "CONTROL SOXX<200"]


class Book:
    def __init__(self, name, frac=0.5, tiers=3, red=True, take=0.5, wheel=True, hedge=False, lock=False, mid=False, delay=0, flt="none"):
        self.flt = flt
        self.name, self.frac, self.tiers, self.red, self.take = name, frac, tiers, red, take
        self.wheel, self.hedge_on, self.lock, self.mid, self.delay = wheel, hedge, lock, mid, delay
        self.cash = CAP
        self.sh = 0
        self.puts = {}           # tier -> dict
        self.calls = []
        self.hedges = []
        self.p0 = None
        self.pl = dict(int=0.0, put=0.0, call=0.0, sh=0.0, hedge=0.0)
        self.trades = []         # (year, pnl/collateral, days, reason)
        self.skips = {}
        self.eq = self.peak = self.y0 = CAP
        self.dd = 0.0
        self.years = {}
        self.basis = 0.0
        self.dep = 0.0
        self.assigned = self.called = self.nh = 0
        self.min_free = 0.0

    def coll(self):
        return sum(p["k"] * p["q"] * 100.0 for p in self.puts.values())


class SoxlPutWheel(QCAlgorithm):
    def initialize(self):
        self.set_start_date(*START); self.set_end_date(*END); self.set_cash(100000)
        e = self.add_equity("SOXL", Resolution.HOUR)
        e.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.s = e.symbol
        self.soxx = self.add_equity("SOXX", Resolution.HOUR).symbol
        self.spy = self.add_equity("SPY", Resolution.HOUR, data_normalization_mode=DataNormalizationMode.TOTAL_RETURN).symbol
        self.bil = self.add_equity("BIL", Resolution.HOUR, data_normalization_mode=DataNormalizationMode.TOTAL_RETURN).symbol
        self.ma = self.sma(self.soxx, 50, Resolution.DAILY)
        o = self.add_option("SOXL", Resolution.HOUR)
        o.set_filter(lambda u: u.standards_only().strikes(-250, 12).expiration(19, 47))
        self.o = o.symbol
        self.set_warm_up(320, Resolution.DAILY)
        B = Book
        self.books = [B("1full"), B("2putsonly", wheel=False), B("3onetier", tiers=1), B("4anyday", red=False),
                      B("5hold", take=None), B("6a_30below", frac=0.7), B("6b_40below", frac=0.6), B("7hedge", hedge=True)]
        self.books += [B("1x", lock=True), B("2x", wheel=False, lock=True), B("3x", tiers=1, lock=True), B("4x", red=False, lock=True),
                       B("5x", take=None, lock=True), B("6ax", frac=0.7, lock=True), B("6bx", frac=0.6, lock=True), B("7x", hedge=True, lock=True)]
        self.books += [B("1mid", mid=True), B("1late10", delay=10), B("3putsonly1tier", tiers=1, wheel=False)]
        if MODE == "filters":
            self.books = []
            for f in FILTERS:
                self.books += [B("full|" + f, flt=f), B("puts|" + f, wheel=False, flt=f), B("hold1|" + f, tiers=1, take=None, wheel=False, flt=f)]
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.ma200 = self.sma(self.soxx, 200, Resolution.DAILY); self.spy200 = self.sma(self.spy, 200, Resolution.DAILY)
        self.day = None; self.last = None; self.prev = None
        self.nd = 0; self.held = set()
        self.bil0 = None
        self.bench = {}
        self.cov = {}            # year -> [days checked, no expiry, no strike, bid too low, ok, sum bid/k, sum spread/mid]
        self.sx_f = 1.0
        self.ev = []             # event study: every red day, one put per strike fraction, held to expiry
        self.ev_open = []
        self.gaps = []; self.last_day = None

    # ---- quotes ----
    def q(self, sym):
        if not self.securities.contains_key(sym): return None
        x = self.securities[sym]
        b, a = float(x.bid_price), float(x.ask_price)
        if a <= 0 or b < 0 or b > a: return None
        return b, a

    def markpx(self, p, right):
        z = self.q(p["s"])
        intr = max(p["k"] - self.last, 0) if right == "P" else max(self.last - p["k"], 0)
        if z is None:
            m = p.get("m", p["c"])
        else:
            m = 0.5 * (z[0] + z[1])
        m = max(m, intr); p["m"] = m
        return m

    def equity(self, b):
        v = b.cash + b.sh * self.last
        v -= sum(self.markpx(p, "P") * p["q"] * 100 for p in b.puts.values())
        v -= sum(self.markpx(p, "C") * p["q"] * 100 for p in b.calls)
        v += sum(self.markpx(p, "P") * p["q"] * 100 for p in b.hedges)
        return v

    def hold(self, sym):
        if sym not in self.held:
            self.held.add(sym); self.add_option_contract(sym, Resolution.HOUR)

    # ---- closing ----
    def close_put(self, b, t, px, why):
        p = b.puts.pop(t)
        fee = FEE * p["q"] if px > 0 and why != "assign" else 0
        b.cash -= px * p["q"] * 100 + fee
        pnl = (p["c"] - px) * p["q"] * 100 - fee - FEE * p["q"]
        b.pl["put"] += pnl
        b.trades.append((p["d"].year, pnl / (p["k"] * p["q"] * 100), (self.time.date() - p["d"]).days, why, p["d"], pnl, p["k"] * p["q"] * 100))

    def settle(self, today):
        S = self.last
        for x in list(self.ev_open):
            if x[2] < today:
                self.ev_open.remove(x); self.ev.append((x[0], x[1], (x[4] - max(x[3] - S, 0.0)) / x[3], x[5], self.spy_last / x[6] - 1, (x[2] - x[1]).days))
        if self.last_day and (today - self.last_day).days > 5: self.gaps.append(f"{self.last_day}->{today}")
        for b in self.books:
            for t in list(b.puts):
                p = b.puts[t]
                if p["e"] >= today: continue
                intr = max(p["k"] - S, 0.0)
                if intr > 0:
                    b.assigned += 1
                    n = p["q"] * 100
                    if b.wheel:                       # loss below strike booked to the put, shares carried at market
                        b.sh += n; b.cash -= S * n    # plus intrinsic paid in close_put = strike paid in total
                        b.basis += S * n
                    self.close_put(b, t, intr, "assign")
                else:
                    self.close_put(b, t, 0.0, "expire")
            for p in list(b.calls):
                if p["e"] >= today: continue
                intr = max(S - p["k"], 0.0)
                n = p["q"] * 100
                b.cash -= intr * n
                b.pl["call"] += (p["c"] - intr) * n - FEE * p["q"]
                if intr > 0:                          # called away: sold at market less intrinsic = strike
                    b.called += 1
                    b.cash += S * n
                    b.pl["sh"] += S * n - b.basis * n / b.sh
                    b.basis -= b.basis * n / b.sh; b.sh -= n
                b.calls.remove(p)
            for p in list(b.hedges):
                if p["e"] >= today: continue
                v = max(p["k"] - S, 0.0) * p["q"] * 100
                b.cash += v; b.pl["hedge"] += v - p["c"] * p["q"] * 100 - FEE * p["q"]
                b.hedges.remove(p)

    # ---- main ----
    def on_data(self, data):
        bar = data.bars.get(self.s)
        if bar is None or self.is_warming_up:
            if bar is not None: self.last = float(bar.close)
            return
        today = self.time.date(); hr = self.time.hour
        if today != self.day:
            if self.day is not None and self.last is not None:
                self.settle(today)
            f = SPLITS.get(today)
            if f and self.last is not None:
                self.last /= f; self.sx_f *= f
                for b in self.books:
                    b.sh *= f
                    if b.p0: b.p0 /= f
            self.prev = self.last
            self.new_day(today)
            self.day = today
        self.last = float(bar.close); self.last_day = today; self.spy_last = float(self.securities[self.spy].price)
        if self.prev is None: return
        self.exits()
        if hr == 15:
            if today in PRE_SPLIT: self.flat_options()
            else: self.entries(data, today)
        if hr == 16: self.mark(today)

    def new_day(self, today):
        px = float(self.securities[self.bil].price)
        if px > 0:
            if self.bil0:
                r = px / self.bil0 - 1
                for b in self.books:
                    base = max(b.cash - (b.coll() if b.lock else 0), 0)
                    b.cash += base * r; b.pl["int"] += base * r
            self.bil0 = px

    def exits(self):
        for b in self.books:
            if b.take:
                for t in list(b.puts):
                    p = b.puts[t]
                    if p["t"] == self.time: continue
                    z = self.q(p["s"])
                    if z is None: continue
                    px = 0.5 * (z[0] + z[1]) if b.mid else z[1]
                    if px <= b.take * p["c"] + 1e-9: self.close_put(b, t, px, "take")
            if b.hedges and not b.puts: self.sell_hedges(b)

    def sell_hedges(self, b):
        for p in list(b.hedges):
            z = self.q(p["s"])
            if z is None: continue
            b.cash += z[0] * p["q"] * 100 - FEE * p["q"]
            b.pl["hedge"] += (z[0] - p["c"]) * p["q"] * 100 - 2 * FEE * p["q"]
            b.hedges.remove(p)

    def flat_options(self):
        for b in self.books:
            for t in list(b.puts):
                z = self.q(b.puts[t]["s"])
                self.close_put(b, t, z[1] if z else self.markpx(b.puts[t], "P"), "split")
            for p in list(b.calls):
                z = self.q(p["s"]); px = z[1] if z else self.markpx(p, "C")
                b.cash -= px * p["q"] * 100
                b.pl["call"] += (p["c"] - px) * p["q"] * 100 - 2 * FEE * p["q"]
                b.calls.remove(p)
            self.sell_hedges(b)

    def entries(self, data, today):
        ch = data.option_chains.get(self.o)
        S = self.last
        red = S < self.prev
        up = self.ma.is_ready and float(self.securities[self.soxx].price) > self.ma.current.value
        px = lambda a: float(self.securities[a].price)
        a, b_, c_, v = px(self.soxx) > self.ma200.current.value, px(self.spy) > self.spy200.current.value, up, px(self.vix)
        self.ok = {"none": True, "SOXX>200": a, "SPY>200": b_, "SOXX>50": c_, "VIX<20": 0 < v < 20, "SOXX>200+VIX<20": a and 0 < v < 20,
                   "all4": a and b_ and c_ and 0 < v < 20, "CONTROL SOXX<200": not a}
        self.nd2 = getattr(self, "nd2", {})
        for k_, x_ in self.ok.items(): self.nd2[k_] = self.nd2.get(k_, 0) + int(x_)
        cs = []
        if ch is not None:
            for c in ch:
                a, bd = float(c.ask_price), float(c.bid_price)
                dte = (c.expiry.date() - today).days
                if a > 0 and 0 <= bd <= a and 21 <= dte <= 45:
                    cs.append((abs(dte - 30), c.expiry.date(), float(c.strike), c.right == OptionRight.PUT, bd, a, c.symbol))

        def put(frac):
            best = None
            for d, e, k, isp, bd, a, sym in cs:
                if isp and 0.8 * frac * S <= k <= frac * S:
                    key = (d, e, -k)
                    if best is None or key < best[0]: best = (key, e, k, bd, a, sym)
            return best

        def call():
            best = None
            for d, e, k, isp, bd, a, sym in cs:
                if not isp and S <= k <= 1.15 * S and bd > 0:
                    key = (d, e, k)
                    if best is None or key < best[0]: best = (key, e, k, bd, a, sym)
            return best

        pk = {f: put(f) for f in (0.5, 0.6, 0.7, 0.75)}
        ck = call()
        if red:
            v = self.cov.setdefault(today.year, [0, 0, 0, 0, 0, 0.0, 0.0])
            v[0] += 1
            x = pk[0.5]
            if not cs: v[1] += 1
            elif x is None: v[2] += 1
            elif x[3] < MIN_BID: v[3] += 1
            else:
                v[4] += 1; v[5] += x[3] / x[2]; v[6] += (x[4] - x[3]) / (0.5 * (x[4] + x[3]))
            for f in (0.5, 0.6, 0.7):
                x = pk[f]
                if x is not None and x[3] >= MIN_BID and not any(today < d <= x[1] for d in SPLITS):
                    self.ev_open.append((f, today, x[1], x[2], x[3], dict(self.ok), float(self.securities[self.spy].price)))
        self.nd += 1
        for b in self.books:
            if self.nd <= b.delay: continue
            # calls on uncovered shares
            if b.sh and b.wheel and not up:
                unc = (b.sh - sum(p["q"] for p in b.calls) * 100) // 100
                if unc > 0:
                    if ck is None: b.skips["no_call"] = b.skips.get("no_call", 0) + 1
                    else:
                        _, e, k, bd, a, sym = ck
                        px = 0.5 * (bd + a) if b.mid else bd
                        self.hold(sym); b.cash += px * unc * 100 - FEE * unc
                        b.calls.append(dict(s=sym, k=k, q=int(unc), c=px, e=e, d=today, t=self.time))
            # puts
            if (red or not b.red) and self.ok[b.flt]:
                want = None
                if 1 not in b.puts: want = 1
                elif b.tiers == 3 and 2 not in b.puts and S <= 0.8 * b.p0: want = 2
                elif b.tiers == 3 and 3 not in b.puts and S <= 0.6 * b.p0: want = 3
                if want:
                    x = pk[b.frac]
                    if x is None: b.skips["no_strike"] = b.skips.get("no_strike", 0) + 1
                    elif x[3] < MIN_BID: b.skips["low_bid"] = b.skips.get("low_bid", 0) + 1
                    else:
                        _, e, k, bd, a, sym = x
                        px = 0.5 * (bd + a) if b.mid else bd
                        free = b.cash - b.coll()
                        q = int(min(self.equity(b) / b.tiers, free) / (k * 100))
                        if q < 1: b.skips["no_cash"] = b.skips.get("no_cash", 0) + 1
                        else:
                            self.hold(sym); b.cash += px * q * 100 - FEE * q
                            b.puts[want] = dict(s=sym, k=k, q=q, c=px, e=e, d=today, t=self.time)
                            if want == 1: b.p0 = S
            # hedge
            if b.hedge_on and not b.hedges and len(b.puts) >= 2 and not up and pk[0.75] is not None:
                _, e, k, bd, a, sym = pk[0.75]
                q = int(min(sum(p["q"] for p in b.puts.values()), max(b.cash - b.coll(), 0) / (a * 100)))
                if q > 0:
                    self.hold(sym); b.cash -= a * q * 100 + FEE * q; b.nh += 1
                    b.hedges.append(dict(s=sym, k=k, q=q, c=a, e=e, d=today, t=self.time))

    def mark(self, today):
        vals = dict(SPY=float(self.securities[self.spy].price), BIL=float(self.securities[self.bil].price), SOXL=self.last * self.sx_f)
        for n, v in vals.items():
            x = self.bench.setdefault(n, dict(v0=v, pk=v, dd=0.0, y={}))
            x["pk"] = max(x["pk"], v); x["dd"] = max(x["dd"], 1 - v / x["pk"]); x["y"][today.year] = v
        for b in self.books:
            b.eq = self.equity(b)
            b.peak = max(b.peak, b.eq); b.dd = max(b.dd, 1 - b.eq / b.peak)
            b.dep += b.coll() / b.eq
            b.years[today.year] = b.eq
            b.min_free = min(b.min_free, b.cash - b.coll())
        self.nm = getattr(self, "nm", 0) + 1

    def on_end_of_algorithm(self):
        if MODE == "filters": return self.report_filters()
        yrs = (self.last_day - datetime(*START).date()).days / 365.25
        self.log(f"DATA last SOXL bar {self.last_day} px {self.last} gaps {self.gaps}")
        for f in (0.5, 0.6, 0.7):
            ev = [(x[1], x[2] * 100) for x in self.ev if x[0] == f]
            if len(ev) < 2: continue
            by = {}
            for d, r in ev: by.setdefault((d.year, d.month), []).append(r)
            m = [float(np.mean(v)) for v in by.values()]       # monthly clusters, entries overlap
            r = [x for _, x in ev]
            yy = {}
            for d, x in ev: yy.setdefault(d.year, []).append(x)
            self.log(f"EVENT {f} n={len(r)} mean%={np.mean(r):.2f} clusterCI={1.96*np.std(m, ddof=1)/len(m)**0.5:.2f} win={100*np.mean([x > 0 for x in r]):.1f} worst={min(r):.0f} losers={sum(x < 0 for x in r)} | "
                     + " ".join(f"{y%100}:{np.mean(v):+.2f}/{sum(x < 0 for x in v)}" for y, v in sorted(yy.items())))
        def yret(y, v0):
            out = []; p = v0
            for k in sorted(y): out.append((k, y[k] / p - 1)); p = y[k]
            return out
        def halves(yr):
            a = [1 + r for y, r in yr if y < HALF]; z = [1 + r for y, r in yr if y >= HALF]
            g = lambda x: (float(np.prod(x)) ** (1 / len(x)) - 1) * 100 if x else 0
            ex = sorted((1 + r for _, r in yr))[:-3]
            return f"{g(a):.1f}/{g(z):.1f}/{g(ex):.1f}"
        self.log("COV year red,noexp,nostrike,lowbid,ok,bid/k%,spread%mid")
        for y, v in sorted(self.cov.items()):
            n = max(v[4], 1)
            self.log(f"{y} {v[0]},{v[1]},{v[2]},{v[3]},{v[4]},{100*v[5]/n:.2f},{100*v[6]/n:.0f}")
        for n, x in self.bench.items():
            yr = yret(x["y"], x["v0"]); last = x["y"][max(x["y"])]
            self.log(f"{n} cagr={((last/x['v0'])**(1/yrs)-1)*100:.2f} dd={x['dd']*100:.1f} h1/h2/ex3={halves(yr)} | " + " ".join(f"{y%100}:{r*100:.1f}" for y, r in yr))
        self.log("book|cagr dd h1/h2/ex3|n win% mean% ci% worst% days|exits assigned called hedges|PL$k int put call sh hedge open|dep% minfree skips")
        for b in self.books:
            yr = yret(b.years, CAP); r = [t[1] * 100 for t in b.trades]; n = len(r)
            mu = float(np.mean(r)) if n else 0; ci = 1.96 * float(np.std(r, ddof=1)) / n ** 0.5 if n > 1 else 0
            ex = {}
            for t in b.trades: ex[t[3]] = ex.get(t[3], 0) + 1
            p = b.pl; op = b.eq - CAP - sum(p.values())
            self.log(f"{b.name}|{((b.eq/CAP)**(1/yrs)-1)*100:.2f} {b.dd*100:.1f} {halves(yr)}|{n} {100*sum(x>0 for x in r)/max(n,1):.0f} {mu:.2f} {ci:.2f} {min(r or [0]):.1f} {np.mean([t[2] for t in b.trades]) if n else 0:.0f}"
                     f"|{ex} {b.assigned} {b.called} {b.nh}|{b.eq/1e3:.1f}: {p['int']/1e3:.1f} {p['put']/1e3:.1f} {p['call']/1e3:.1f} {p['sh']/1e3:.1f} {p['hedge']/1e3:.1f} {op/1e3:.1f}|{100*b.dep/self.nm:.0f} {b.min_free:.0f} {b.skips}")
        self.log("T26 " + " ".join(f"{t[4]:%m%d}/{t[2]}d/{t[1]*100:.1f}/{t[3][:2]}" for t in self.books[0].trades if t[0] == 2026))
        for b in self.books[:8] + self.books[16:]:
            self.log(f"Y {b.name} " + " ".join(f"{y%100}:{r*100:.1f}" for y, r in yret(b.years, CAP)))

    def report_filters(self):
        yrs = (self.last_day - datetime(*START).date()).days / 365.25
        ci = lambda v: 1.96 * float(np.std(v, ddof=1)) / len(v) ** 0.5 if len(v) > 1 else 0
        self.log(f"DATA last {self.last_day} days on: " + " ".join(f"{k}:{v}" for k, v in self.nd2.items()) + f" of {self.nd}")
        self.log("EVENT every red day, 50% below, held to expiry: filter|n months mean% ci% win% losers worst% | h1 h2 | SPY same days% | loser months")
        for frac in (0.5, 0.6):
            for f in FILTERS:
                e = [x for x in self.ev if x[0] == frac and x[3][f]]
                if len(e) < 3: self.log(f"E{frac} {f}|{len(e)}"); continue
                by = {}
                for x in e: by.setdefault((x[1].year, x[1].month), []).append(x[2] * 100)
                r = [x[2] * 100 for x in e]; m = [float(np.mean(v)) for v in by.values()]
                h = lambda t: float(np.mean([x[2] * 100 for x in e if (x[1].year < HALF) == t] or [0]))
                self.log(f"E{frac} {f}|{len(r)} {len(m)} {np.mean(r):.2f} {ci(m):.2f} {100*np.mean([x > 0 for x in r]):.1f} {sum(x < 0 for x in r)} {min(r):.0f} | {h(True):.2f} {h(False):.2f} | {100*np.mean([x[4] for x in e]):.2f} | "
                         + " ".join(sorted({f"{x[1]:%y%m}" for x in e if x[2] < 0})))
        self.log("BOOK|cagr dd|n win% mean% ci% worst% days|ann% on cash used|end int put call sh|dep%|losers (entry:ret%)")
        for b in self.books:
            r = [t[1] * 100 for t in b.trades]; n = len(r)
            if not n: self.log(f"{b.name} no trades"); continue
            cd = sum(t[6] * max(t[2], 1) for t in b.trades) / 365.0; p = b.pl
            self.log(f"{b.name}|{((b.eq/CAP)**(1/yrs)-1)*100:.2f} {b.dd*100:.1f}|{n} {100*sum(x > 0 for x in r)/n:.0f} {np.mean(r):.2f} {ci(r):.2f} {min(r):.0f} {np.mean([t[2] for t in b.trades]):.0f}|{100*sum(t[5] for t in b.trades)/cd:.1f}|"
                     f"{b.eq/1e3:.1f} {p['int']/1e3:.1f} {p['put']/1e3:.1f} {p['call']/1e3:.1f} {p['sh']/1e3:.1f}|{100*b.dep/self.nm:.0f}|" + " ".join(f"{t[4]:%y%m%d}:{t[1]*100:.0f}" for t in b.trades if t[1] < -0.02))
        for b in self.books[::3]:
            y = b.years; q = CAP; o = []
            for k in sorted(y): o.append(f"{k%100}:{(y[k]/q-1)*100:.1f}"); q = y[k]
            self.log("Y " + b.name + " " + " ".join(o))
