# region imports
from AlgorithmImports import *
import math
# endregion
"""
Monthly-cycle option chain logger (2026-12-18, "defined-risk regime playbook" research).

Places NO real strategy trades. On the last trading day of every week it logs, for each underlying, the closing
bid/ask of the standard monthly options expiring in 0-100 days, on a FIXED strike lattice (multiples of a round
step close to 1% of the price, from -25% to +15%). A fixed lattice means a strike chosen at entry can be marked
again on every later Friday, so 30-60 DTE structures with profit targets, 21-DTE exits, stops and rolls can be
simulated offline (analysis/regime_playbook.js) from one backtest. Every variant is then reported from the same data.

Also logged: the underlying's daily closes for the week (trend, realized vol, settlement on any expiry day),
VIX and VIX3M closes (if the CBOE dataset serves VIX3M), and dividends.

Output rides in order TAGS (free tier logs are capped at 10 KB; QC truncates a tag at 200 characters), so each
(week, underlying, expiry, right) is split into chunks of consecutive lattice strikes, one 1-share order per chunk:
  H,<yymmdd>,<sym>,<S>,<vix>,<vix3m>,<div since last week>,<mmdd:close;...>                 (header, 1 per week+sym)
  Q,<yymmdd>,<sym>,<expiry yymmdd>,<P|C>,<first strike>,<step>,<bid:ask>,<bid:ask>,...       (empty = no quote)
bid/ask in cents, base 36. Puts are logged from -25% to +8% of spot, calls from -10% to +15%.
Test run (Mar 2020) found: tags cut at 200 chars; weekly expiries leak in unless standards_only(); daily bars end
at 16:00 of their own day.

Resolution: DAILY option and equity bars (end-of-day quotes) to keep the free-tier run short. Option quotes close
at 16:00-16:15 ET vs the underlying's 16:00 close; this is a weekly study, so that gap is accepted and stated.
"""

SYMBOLS = ["SPY", "QQQ", "IWM"]
START = (2010, 1, 1)
END = (2026, 12, 1)
RANGE = {"P": (-0.25, 0.08), "C": (-0.10, 0.15)}
MAXTAG = 196
MAX_DTE = 100


def b36(n):
    if n <= 0:
        return "0"
    out = ""
    while n:
        n, r = divmod(n, 36)
        out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
    return out


def lattice_step(px):
    tgt = 0.01 * px
    best = 1
    for s in (1, 2, 5, 10, 25):
        if s <= tgt:
            best = s
    return best


class MonthlyChainLogger(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(10_000_000)
        self.u = {}
        for s in SYMBOLS:
            eq = self.add_equity(s, Resolution.DAILY)
            eq.set_data_normalization_mode(DataNormalizationMode.RAW)
            opt = self.add_option(s, Resolution.DAILY)
            opt.set_filter(lambda f: f.standards_only().strikes(-100, 80).expiration(0, MAX_DTE))
            self.u[s] = {"eq": eq.symbol, "opt": opt.symbol, "chain": None, "closes": [], "div": 0.0, "step": None}
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.vix3m = None
        try:
            self.vix3m = self.add_data(CBOE, "VIX3M", Resolution.DAILY).symbol
        except Exception as e:
            self.debug(f"VIX3M unavailable: {e}")
        self.n_orders = 0
        self.n_weeks = 0
        self.skips = 0
        self.last_bar_day = None

    def bar_day(self):
        # daily bars end at 16:00 of their own day (if a slice arrives at midnight it belongs to the previous day)
        return self.time.date() if self.time.hour >= 9 else (self.time - timedelta(days=1)).date()

    def on_data(self, data: Slice):
        d = self.bar_day()
        for s, u in self.u.items():
            if data.dividends.contains_key(u["eq"]):
                u["div"] += float(data.dividends[u["eq"]].distribution)
            if data.bars.contains_key(u["eq"]):
                u["closes"].append((d, float(data.bars[u["eq"]].close)))
            c = data.option_chains.get(u["opt"])
            if c is not None and len(c) > 0:
                u["chain"] = (d, c)
        # last trading day of the ISO week?
        eqsym = self.u[SYMBOLS[0]]["eq"]
        if not data.bars.contains_key(eqsym):
            return
        hours = self.securities[eqsym].exchange.hours
        nxt = hours.get_next_trading_day(datetime(d.year, d.month, d.day, 12)).date()
        if nxt.isocalendar()[1] == d.isocalendar()[1]:
            return
        self.log_week(d)

    def log_week(self, d):
        vix = self.securities[self.vix].price
        v3 = self.securities[self.vix3m].price if self.vix3m is not None else 0.0
        self.n_weeks += 1
        for s, u in self.u.items():
            closes = [(dd, px) for dd, px in u["closes"] if (d - dd).days < 7]
            u["closes"] = [(dd, px) for dd, px in u["closes"] if (d - dd).days < 14]
            if not closes:
                self.skips += 1
                continue
            S = closes[-1][1]
            cl = ";".join(f"{dd.strftime('%m%d')}:{px:.2f}" for dd, px in closes)
            ymd = d.strftime("%y%m%d")
            self.emit(u, f"H,{ymd},{s},{S:.2f},{vix:.2f},{v3:.2f},{u['div']:.4f},{cl}"[:MAXTAG + 4])
            u["div"] = 0.0
            if u["chain"] is None or u["chain"][0] != d:
                self.skips += 1
                continue
            chain = u["chain"][1]
            # sticky lattice step: only change when the price drifts well away from it
            st = u["step"]
            want = lattice_step(S)
            if st is None or want >= 2 * st or want * 2 <= st:
                u["step"] = st = want
            quotes = {}
            for c in chain:
                e = c.expiry.date()
                if not (0 <= (e - d).days <= MAX_DTE) or not (15 <= e.day <= 21):
                    continue
                if c.ask_price <= 0:
                    continue
                k = float(c.strike)
                if abs(k / st - round(k / st)) > 1e-6:
                    continue
                r = "P" if c.right == OptionRight.PUT else "C"
                quotes[(e, r, int(round(k / st)))] = (max(float(c.bid_price), 0.0), float(c.ask_price))
            for e in sorted({key[0] for key in quotes}):
                for r in ("P", "C"):
                    lo, hi = RANGE[r]
                    n0, n1 = int(math.ceil(S * (1 + lo) / st)), int(math.floor(S * (1 + hi) / st))
                    head = f"Q,{ymd},{s},{e.strftime('%y%m%d')},{r},"
                    cur, first = [], None
                    for n in range(n0, n1 + 1):
                        q = quotes.get((e, r, n))
                        item = (b36(int(round(q[0] * 100))) + ":" + b36(int(round(q[1] * 100)))) if q else ""
                        if first is None:
                            first = n
                        trial = head + f"{first * st:g},{st:g}," + ",".join(cur + [item])
                        if len(trial) > MAXTAG and cur:
                            self.emit(u, head + f"{first * st:g},{st:g}," + ",".join(cur))
                            cur, first = [item], n
                        else:
                            cur.append(item)
                    if cur and any(cur):
                        self.emit(u, head + f"{first * st:g},{st:g}," + ",".join(cur))

    def emit(self, u, tag):
        q = -1 if self.portfolio[u["eq"]].invested else 1
        self.market_order(u["eq"], q, tag=tag)
        self.n_orders += 1

    def on_end_of_algorithm(self):
        self.log(f"END weeks={self.n_weeks} orders={self.n_orders} skips={self.skips} vix3m={self.vix3m is not None}")
