# region imports
from AlgorithmImports import *
import math
from array import array
# endregion
"""
Defined-risk option structures x regime filters, 30-60 DTE monthly options (2026-12-18, "regime playbook").

Everything is simulated INSIDE the algorithm on QuantConnect's own data; only aggregated results are logged
(QC's free tier caps logs at 10 KB, so OUTPUT picks which tables to print; the simulation is identical every run).
No orders are placed: positions are virtual and marked on the live option chain each week.

Mechanics (fixed before the run, not tuned):
- Underlyings SPY, QQQ, IWM; standard monthly options 0-100 DTE; daily bars (end-of-day bid/ask).
- Every structure is entered every Friday it qualifies (overlapping trades), marked and managed at each Friday close.
  Exits a daily trader would take mid-week (profit target, stop, breach) happen at the next Friday close.
- Fills: mid +/- PHI x (ask - bid) per leg per side. P&L is stored at mid plus the total spread paid, so any PHI can
  be evaluated afterwards: PHI 0.5 = natural bid/ask (project standard), 0.25 = mid-way, 0.075 = the brief's
  "10-20% of the spread per round trip". Fees $0.67 per contract per side.
- Expiry: legs settle at intrinsic on the expiry-day close. Early assignment: a short leg in the money with < $0.05
  of time value (calls: less than the last dividend in an ex-dividend month) closes the structure (short leg at
  intrinsic). A strike that left the filtered chain gets a synthetic quote (far OTM 0/0.05; deep ITM intrinsic/+0.10).
- R (max loss) = worst expiry payoff + fees (same-expiry structures); debit + fees for calendars/diagonals.
- Features use only data known at entry: 200-day average, 5-day return, 20-day realized vol, IV30/IV90 from the chain
  (Black-Scholes, no dividends), IV rank = min-max rank of IV30 over the past 52 weeks, VRP = IV30 - RV20,
  put skew (IV 5% OTM put - IV 5% OTM call) and its 52-week rank, VIX/VIX3M for SPY, FOMC dates.
- FOMC decision dates 2021-2026 from federalreserve.gov (fetched 2026-12-18); 2010-2020 from memory (not fetched).
"""

SYMBOLS = ["SPY", "QQQ", "IWM"]
START, END = (2010, 1, 1), (2026, 12, 1)
OUTPUT = "A"     # which tables go to the 10 KB log: A coverage + brief defaults, W IV direction + walk-forward, F filters, P years + portfolios.
                 # every table is also written to runtime statistics (L001...) in case those carry more than the log.
FEE = 0.67
IS_END = date(2017, 1, 1)

FOMC = """2010-01-27 2010-03-16 2010-04-28 2010-06-23 2010-08-10 2010-09-21 2010-11-03 2010-12-14 2011-01-26 2011-03-15
2011-04-27 2011-06-22 2011-08-09 2011-09-21 2011-11-02 2011-12-13 2012-01-25 2012-03-13 2012-04-25 2012-06-20 2012-08-01
2012-09-13 2012-10-24 2012-12-12 2013-01-30 2013-03-20 2013-05-01 2013-06-19 2013-07-31 2013-09-18 2013-10-30 2013-12-18
2014-01-29 2014-03-19 2014-04-30 2014-06-18 2014-07-30 2014-09-17 2014-10-29 2014-12-17 2015-01-28 2015-03-18 2015-04-29
2015-06-17 2015-07-29 2015-09-17 2015-10-28 2015-12-16 2016-01-27 2016-03-16 2016-04-27 2016-06-15 2016-07-27 2016-09-21
2016-11-02 2016-12-14 2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13 2018-01-31
2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19 2019-01-30 2019-03-20 2019-05-01 2019-06-19
2019-07-31 2019-09-18 2019-10-30 2019-12-11 2020-01-29 2020-03-03 2020-03-15 2020-04-29 2020-06-10 2020-07-29 2020-09-16
2020-11-05 2020-12-16 2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15 2022-01-26
2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14
2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07
2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18
2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09"""
FOMC = [date(int(x[:4]), int(x[5:7]), int(x[8:10])) for x in FOMC.split()]
RATES = {2010: .001, 2011: .001, 2012: .001, 2013: .001, 2014: .001, 2015: .002, 2016: .005, 2017: .01, 2018: .02,
         2019: .02, 2020: .005, 2021: .001, 2022: .02, 2023: .05, 2024: .05, 2025: .043, 2026: .038}


# ---------------- Black-Scholes ----------------
def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / 1.4142135623730951))


def bs(S, K, T, r, v, right):
    if T <= 0 or v <= 0:
        return max(S - K, 0.0) if right == "C" else max(K - S, 0.0)
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / sq
    d2 = d1 - sq
    if right == "C":
        return S * ncdf(d1) - K * math.exp(-r * T) * ncdf(d2)
    return K * math.exp(-r * T) * ncdf(-d2) - S * ncdf(-d1)


def implied(px, S, K, T, r, right):
    if T <= 0:
        return None
    intr = max(S - K * math.exp(-r * T), 0.0) if right == "C" else max(K * math.exp(-r * T) - S, 0.0)
    if px <= intr + 1e-4:
        return None
    lo, hi = 0.01, 3.0
    if bs(S, K, T, r, hi, right) < px:
        return None
    for _ in range(40):
        m = (lo + hi) / 2
        if bs(S, K, T, r, m, right) > px:
            hi = m
        else:
            lo = m
    return (lo + hi) / 2


def delta(S, K, T, r, v, right):
    d1 = (math.log(S / K) + (r + v * v / 2) * T) / (v * math.sqrt(T))
    return ncdf(d1) if right == "C" else ncdf(d1) - 1.0


def intrinsic(R, k, S):
    return max(S - k, 0.0) if R == "C" else max(k - S, 0.0)


# ---------------- weekly book ----------------
class Book:
    """One underlying's chain at one Friday close: quotes by (expiry, right, strike), with cached IV/delta."""

    def __init__(self, d, S, quotes, r):
        self.d, self.S, self.q, self.r = d, S, quotes, r
        self.by = {}
        for (e, R, k), ba in quotes.items():
            self.by.setdefault((e, R), {})[k] = ba
        self.exps = sorted({e for e, _ in self.by})
        self._dl = {}

    def dte(self, e):
        return (e - self.d).days

    def pick_exp(self, target, lo, hi):
        c = [e for e in self.exps if lo <= self.dte(e) <= hi]
        return min(c, key=lambda e: abs(self.dte(e) - target)) if c else None

    def strikes(self, e, R):
        return self.by.get((e, R), {})

    def nearest(self, e, R, x):
        ks = self.strikes(e, R)
        return min(ks, key=lambda k: abs(k - x)) if ks else None

    def deltas(self, e, R):
        key = (e, R)
        if key not in self._dl:
            T = self.dte(e) / 365.0
            out = {}
            for k, (b, a) in self.strikes(e, R).items():
                if b <= 0:
                    continue
                v = implied((b + a) / 2, self.S, k, T, self.r, R)
                if v:
                    out[k] = (abs(delta(self.S, k, T, self.r, v, R)), v)
            self._dl[key] = out
        return self._dl[key]

    def by_delta(self, e, R, target):
        dl = self.deltas(e, R)
        if not dl:
            return None
        k = min(dl, key=lambda kk: abs(dl[kk][0] - target))
        return k if abs(dl[k][0] - target) < 0.08 else None

    def by_money(self, e, R, m, tol=0.01):
        k = self.nearest(e, R, self.S * (1 + m))
        return k if k is not None and abs(k / self.S - 1 - m) <= tol else None

    def atm(self, e):
        P, C = self.strikes(e, "P"), self.strikes(e, "C")
        ks = [k for k in P if k in C]
        return min(ks, key=lambda k: abs(k - self.S)) if ks else None

    def quote(self, e, R, k):
        q = self.q.get((e, R, k))
        if q:
            return q
        ks = self.strikes(e, R)
        if not ks:
            return None
        lo, hi = min(ks), max(ks)
        if lo < k < hi:
            return None
        it = intrinsic(R, k, self.S)
        return (it, it + 0.10) if it > 0 else (0.0, 0.05)

    def atm_iv(self, e):
        k = self.atm(e)
        T = self.dte(e) / 365.0
        if k is None or T < 5 / 365 or abs(k / self.S - 1) > 0.03:
            return None
        vs = []
        for R in ("P", "C"):
            b, a = self.q[(e, R, k)]
            if b > 0:
                v = implied((b + a) / 2, self.S, k, T, self.r, R)
                if v:
                    vs.append(v)
        return sum(vs) / len(vs) if vs else None


# ---------------- strategies ----------------
def vert(e, R, ks, kl):
    if ks is None or kl is None or ks == kl:
        return None
    return [(e, R, ks, -1), (e, R, kl, 1)]


def b_bullput(b, f, P):
    e = b.pick_exp(P["dte"], P["dte"] - 14, P["dte"] + 14)
    ks = e and b.by_delta(e, "P", P["d"])
    if not ks:
        return None
    kl = b.nearest(e, "P", ks - b.S * P["wid"])
    if kl is None or kl >= ks:
        return None
    return vert(e, "P", ks, kl), "credit", "bull"


def b_bearcall(b, f, P):
    e = b.pick_exp(P["dte"], P["dte"] - 14, P["dte"] + 14)
    ks = e and b.by_delta(e, "C", P["d"])
    if not ks:
        return None
    kl = b.nearest(e, "C", ks + b.S * P["wid"])
    if kl is None or kl <= ks:
        return None
    return vert(e, "C", ks, kl), "credit", "bear"


def b_condor(b, f, P):
    a, c = b_bullput(b, f, P), b_bearcall(b, f, P)
    if not a or not c or a[0][0][0] != c[0][0][0]:
        return None
    return a[0] + c[0], "credit", "neutral"


def b_bwcondor(b, f, P):
    a, c = b_bullput(b, f, P), b_bearcall(b, f, dict(P, wid=P["wid"] / 2))
    if not a or not c or a[0][0][0] != c[0][0][0]:
        return None
    return a[0] + c[0], "credit", "neutral"


def b_ironfly(b, f, P):
    e = b.pick_exp(P["dte"], P["dte"] - 14, P["dte"] + 14)
    k0 = e and b.atm(e)
    if not k0:
        return None
    kp, kc = b.nearest(e, "P", k0 - b.S * P["wid"]), b.nearest(e, "C", k0 + b.S * P["wid"])
    if kp is None or kc is None or kp >= k0 or kc <= k0:
        return None
    return [(e, "P", k0, -1), (e, "C", k0, -1), (e, "P", kp, 1), (e, "C", kc, 1)], "credit", "neutral"


def b_selloff(b, f, P):
    if not (f.get("ret5") is not None and f["ret5"] < -0.02):
        return None
    e = b.pick_exp(P["dte"], P["dte"] - 10, P["dte"] + 10)
    if not e:
        return None
    legs = vert(e, "P", b.by_money(e, "P", -0.01), b.by_money(e, "P", -0.01 - P["wid"]))
    return (legs, "credit", "bull") if legs else None


def b_bullcall(b, f, P):
    e = b.pick_exp(P["dte"], P["dte"] - 14, P["dte"] + 14)
    if not e:
        return None
    kl, ks = b.by_delta(e, "C", P["dl"]), b.by_delta(e, "C", P["ds"])
    if not kl or not ks or ks <= kl:
        return None
    return [(e, "C", kl, 1), (e, "C", ks, -1)], "debit", "bull"


def b_bearput(b, f, P):
    e = b.pick_exp(P["dte"], P["dte"] - 14, P["dte"] + 14)
    if not e:
        return None
    kl, ks = b.by_delta(e, "P", P["dl"]), b.by_delta(e, "P", P["ds"])
    if not kl or not ks or ks >= kl:
        return None
    return [(e, "P", kl, 1), (e, "P", ks, -1)], "debit", "bear"


def b_diag(b, f, P):
    eL, eS = b.pick_exp(95, 70, 100), b.pick_exp(30, 21, 45)
    if not eL or not eS or eL <= eS:
        return None
    kl, ks = b.by_delta(eL, "C", 0.75), b.by_delta(eS, "C", 0.30)
    if not kl or not ks or ks <= kl:
        return None
    return [(eL, "C", kl, 1), (eS, "C", ks, -1)], "diag", "bull"


def b_calendar(b, f, P):
    eS = b.pick_exp(30, 21, 40)
    if not eS:
        return None
    eL = [e for e in b.exps if 25 <= (e - eS).days <= 40]
    if not eL:
        return None
    eL = eL[0]
    S1, S2 = b.strikes(eS, "C"), b.strikes(eL, "C")
    ks = [k for k in S1 if k in S2]
    if not ks:
        return None
    k = min(ks, key=lambda x: abs(x - b.S))
    if abs(k / b.S - 1) > 0.01:
        return None
    return [(eS, "C", k, -1), (eL, "C", k, 1)], "cal", "neutral"


def b_fomc(b, f, P):
    nx = next((x for x in FOMC if x > b.d), None)
    if nx is None or not (14 <= (nx - b.d).days <= 28):
        return None
    e = b.pick_exp(45, 30, 60)
    if not e or e <= nx:
        return None
    kp, kc = b.by_delta(e, "P", 0.20), b.by_delta(e, "C", 0.20)
    if not kp or not kc:
        return None
    return [(e, "P", kp, 1), (e, "C", kc, 1)], "long", "neutral", {"after": nx}


def b_volbreak(b, f, P):
    if not (f.get("rv20") and f.get("ivmin") and f["rv20"] < f["ivmin"]):
        return None
    e = b.pick_exp(45, 30, 60)
    k = e and b.atm(e)
    if not k:
        return None
    return [(e, "P", k, 1), (e, "C", k, 1)], "long", "neutral", {"iv": f.get("iv30")}


def b_hedge(b, f, P):
    if f.get("wk", 0) % 4 != 0:
        return None
    e = b.pick_exp(60, 45, 75)
    if not e:
        return None
    kl, ks = b.by_money(e, "P", -0.05, 0.015), b.by_money(e, "P", -0.15, 0.02)
    if not kl or not ks or ks >= kl:
        return None
    return [(e, "P", kl, 1), (e, "P", ks, -1)], "debit", "bear"


CREDIT_X = {"tp": 0.5, "stop": 2.0, "d21": True}
HOLD = {}
CATALOG = [
    ("BullPut", b_bullput, [dict(d=.30, wid=.05, dte=45), dict(d=.16, wid=.05, dte=45), dict(d=.30, wid=.10, dte=45), dict(d=.16, wid=.10, dte=45), dict(d=.30, wid=.05, dte=30)],
     [CREDIT_X, {"tp": .5, "d21": True}, HOLD]),
    ("BearCall", b_bearcall, [dict(d=.30, wid=.05, dte=45), dict(d=.16, wid=.05, dte=45), dict(d=.30, wid=.10, dte=45), dict(d=.16, wid=.10, dte=45), dict(d=.30, wid=.05, dte=30)],
     [CREDIT_X, {"tp": .5, "d21": True}, HOLD]),
    ("Condor", b_condor, [dict(d=.16, wid=.05, dte=45), dict(d=.16, wid=.03, dte=45), dict(d=.10, wid=.05, dte=45)], [dict(CREDIT_X, brk=0.01), CREDIT_X, HOLD]),
    ("IronFly", b_ironfly, [dict(wid=.05, dte=45), dict(wid=.10, dte=45)], [{"tp": .30, "d21": True}, {"tp": .25, "d21": True, "stop": 2.0}, HOLD]),
    ("BWCondor", b_bwcondor, [dict(d=.16, wid=.06, dte=45), dict(d=.20, wid=.08, dte=45)], [CREDIT_X, HOLD]),
    ("SelloffPut", b_selloff, [dict(wid=.01, dte=30), dict(wid=.02, dte=30)], [CREDIT_X, {"tp": .5}, HOLD]),
    ("BullCall", b_bullcall, [dict(dl=.575, ds=.30, dte=52), dict(dl=.55, ds=.30, dte=45), dict(dl=.60, ds=.30, dte=60)], [{"tp": .5, "d21": True}, {"tp": .75, "d21": True}, HOLD]),
    ("BearPut", b_bearput, [dict(dl=.575, ds=.30, dte=52), dict(dl=.55, ds=.30, dte=45), dict(dl=.60, ds=.30, dte=60)], [{"tp": .5, "d21": True}, {"tp": .75, "d21": True}, HOLD]),
    ("Diagonal", b_diag, [{}], [{}]),
    ("Calendar", b_calendar, [{}], [{"tp": .25}, {}]),
    ("FomcStrangle", b_fomc, [{}], [{"tp": 1.0}, {}]),
    ("VolBreakout", b_volbreak, [{}], [{"d21": True}, {}]),
    ("Hedge", b_hedge, [{}], [{}, {"d21": True}]),
]
# the brief's own regime for each strategy (variant 0, exit 0)
DEFAULT = {"BullPut": dict(ivr="high", vrp="pos", trend="with"), "BearCall": dict(ivr="high", vrp="pos", trend="with"),
           "Condor": dict(ivr="high", vrp="pos"), "IronFly": dict(ivr="gt70"), "BWCondor": dict(skew=True), "SelloffPut": {},
           "BullCall": dict(ivr="low", trend="with"), "BearPut": dict(ivr="low", trend="with"), "Diagonal": dict(trend="up"),
           "Calendar": dict(ivr="low"), "FomcStrangle": {}, "VolBreakout": {}, "Hedge": {}}
FILTERS = [{}, dict(trend="with"), dict(trend="against"), dict(ivr="low"), dict(ivr="mid"), dict(ivr="high"), dict(vrp="pos"),
           dict(vrp="neg"), dict(term="contango"), dict(term="backw"), dict(blackout=True), dict(trend="with", vrp="pos"),
           dict(trend="with", vrp="pos", term="contango"), dict(trend="with", ivr="high"), dict(trend="with", vrp="pos", blackout=True)]


def flabel(sp):
    return " ".join(k if v is True else f"{k}={v}" for k, v in sp.items()) or "none"


# trade record fields (tuple for memory): see Trade below
class Trade:
    __slots__ = ("sym", "inst", "d", "x", "pm", "wo", "wc", "fe", "r0", "side", "f", "why", "marks", "synth")

    def r(self, phi):
        R = self.r0 + phi * self.wo
        return (self.pm - phi * (self.wo + self.wc) - self.fe) / R

    def R(self, phi):
        return self.r0 + phi * self.wo

    def pnl(self, phi):
        return self.pm - phi * (self.wo + self.wc) - self.fe


class RegimePlaybook(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(1_000_000)
        self.u = {}
        for s in SYMBOLS:
            eq = self.add_equity(s, Resolution.DAILY)
            eq.set_data_normalization_mode(DataNormalizationMode.RAW)
            opt = self.add_option(s, Resolution.DAILY)
            opt.set_filter(lambda f: f.standards_only().strikes(-100, 80).expiration(0, 100))
            self.u[s] = dict(eq=eq.symbol, opt=opt.symbol, chain=None, closes=[], cdates=[], div=0.0, lastdiv=0.0,
                             ivh=[], skh=[], wk=0, open=[], weeks=0, nochain=0, books={})
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.vix3m = self.add_data(CBOE, "VIX3M", Resolution.DAILY).symbol
        self.insts = []
        for name, fn, vars_, exits in CATALOG:
            for vi, P in enumerate(vars_):
                for xi, X in enumerate(exits):
                    self.insts.append((name, fn, vi, P, xi, X))
        self.trades = []
        self.spy_w = []      # (date, S, div) weekly for benchmarks
        self.counters = dict(synth=0, assigned=0, capped=0, unmarked=0)

    def bar_day(self):
        return self.time.date() if self.time.hour >= 9 else (self.time - timedelta(days=1)).date()

    def on_data(self, data: Slice):
        d = self.bar_day()
        for s, u in self.u.items():
            if data.dividends.contains_key(u["eq"]):
                u["div"] += float(data.dividends[u["eq"]].distribution)
                u["lastdiv"] = float(data.dividends[u["eq"]].distribution)
            if data.bars.contains_key(u["eq"]):
                u["closes"].append(float(data.bars[u["eq"]].close))
                u["cdates"].append(d)
            c = data.option_chains.get(u["opt"])
            if c is not None and len(c) > 0:
                u["chain"] = (d, c)
        eqsym = self.u["SPY"]["eq"]
        if not data.bars.contains_key(eqsym):
            return
        nxt = self.securities[eqsym].exchange.hours.get_next_trading_day(datetime(d.year, d.month, d.day, 12)).date()
        if nxt.isocalendar()[1] == d.isocalendar()[1]:
            return
        self.week(d)

    # ---------------- weekly step ----------------
    def week(self, d):
        r = RATES.get(d.year, 0.03)
        for s, u in self.u.items():
            if not u["closes"]:
                continue
            S = u["closes"][-1]
            if s == "SPY":
                self.spy_w.append((d, S, u["div"]))
            u["div_w"], u["div"] = u["div"], 0.0
            if u["chain"] is None or u["chain"][0] != d:
                u["nochain"] += 1
                continue
            u["weeks"] += 1
            quotes = {}
            for c in u["chain"][1]:
                e = c.expiry.date()
                if not (0 <= (e - d).days <= 100) or not (15 <= e.day <= 21) or c.ask_price <= 0:
                    continue
                quotes[(e, "P" if c.right == OptionRight.PUT else "C", float(c.strike))] = (max(float(c.bid_price), 0.0), float(c.ask_price))
            b = Book(d, S, quotes, r)
            f = self.features(s, u, b)
            self.manage(s, u, b)
            self.enter(s, u, b, f)
            u["wk"] += 1

    def features(self, s, u, b):
        cl, S = u["closes"], b.S
        f = {"wk": u["wk"]}
        n = len(cl)
        if n >= 200:
            f["sma"] = sum(cl[-200:]) / 200
            f["trend"] = "up" if S > f["sma"] else "down"
        if n >= 6:
            f["ret5"] = S / cl[-6] - 1
        if n >= 21:
            rs = [math.log(cl[j] / cl[j - 1]) for j in range(n - 20, n)]
            f["rv20"] = math.sqrt(sum(x * x for x in rs) / 20 * 252)
        pts = []
        for e in b.exps:
            t = b.dte(e)
            if t >= 7:
                v = b.atm_iv(e)
                if v:
                    pts.append((t, v))

        def at(t):
            if not pts:
                return None
            if t <= pts[0][0]:
                return pts[0][1]
            if t >= pts[-1][0]:
                return pts[-1][1]
            for j in range(1, len(pts)):
                if pts[j][0] >= t:
                    (t0, v0), (t1, v1) = pts[j - 1], pts[j]
                    tv = v0 * v0 * t0 + (v1 * v1 * t1 - v0 * v0 * t0) * (t - t0) / (t1 - t0)
                    return math.sqrt(max(tv, 1e-8) / t)
        f["iv30"] = at(30)
        f["iv90"] = at(90) if pts and pts[-1][0] >= 60 else None
        if f["iv30"] and f["iv90"]:
            f["term"] = "backw" if f["iv30"] > f["iv90"] else "contango"
        if s == "SPY":
            vx, v3 = self.securities[self.vix].price, self.securities[self.vix3m].price
            f["vix"] = vx
            if vx > 0 and v3 > 0:
                f["vixterm"] = "backw" if vx > v3 else "contango"
        if f["iv30"] and f.get("rv20"):
            f["vrp"] = "pos" if f["iv30"] > f["rv20"] else "neg"
        past = u["ivh"][-52:]
        if f["iv30"] and len(past) >= 26:
            lo, hi = min(past), max(past)
            f["ivr"] = 50.0 if hi <= lo else max(0.0, min(100.0, (f["iv30"] - lo) / (hi - lo) * 100))
            f["ivband"] = "low" if f["ivr"] < 30 else ("mid" if f["ivr"] < 60 else "high")
            f["ivmin"] = lo
        if f["iv30"]:
            u["ivh"].append(f["iv30"])
        e = b.pick_exp(30, 20, 50)
        if e:
            kp, kc = b.nearest(e, "P", S * 0.95), b.nearest(e, "C", S * 1.05)
            T = b.dte(e) / 365
            vp = vc = None
            if kp is not None:
                bb, aa = b.q[(e, "P", kp)]
                vp = bb > 0 and implied((bb + aa) / 2, S, kp, T, b.r, "P")
            if kc is not None:
                bb, aa = b.q[(e, "C", kc)]
                vc = bb > 0 and implied((bb + aa) / 2, S, kc, T, b.r, "C")
            if vp and vc:
                sk = vp - vc
                p = u["skh"][-52:]
                if len(p) >= 26:
                    f["skew"] = sum(1 for x in p if x < sk) / len(p) >= 2 / 3
                u["skh"].append(sk)
        return f

    # ---------------- entries ----------------
    def enter(self, s, u, b, f):
        for ii, (name, fn, vi, P, xi, X) in enumerate(self.insts):
            res = fn(b, f, P)
            if not res or not res[0]:
                continue
            legs, kind, side = res[0], res[1], res[2]
            extra = res[3] if len(res) > 3 else {}
            mid, wo = 0.0, 0.0
            ok = True
            for (e, R, k, q) in legs:
                qq = b.q.get((e, R, k))
                if not qq or qq[1] <= 0 or (q < 0 and qq[0] <= 0):
                    ok = False
                    break
                mid += q * (qq[0] + qq[1]) / 2
                wo += abs(q) * (qq[1] - qq[0])
            if not ok:
                continue
            nl = sum(abs(l[3]) for l in legs)
            same = all(l[0] == legs[0][0] for l in legs)
            if same:
                ks = [l[2] for l in legs]
                pts = [0.0] + ks + [max(ks) * 3]
                pay = lambda x: sum(l[3] * intrinsic(l[1], l[2], x) for l in legs)
                if pay(max(ks) * 6) < pay(max(ks) * 3) - 1e-9:
                    continue
                ml = -min(pay(x) - mid for x in pts)
                r0 = ml * 100 + 2 * nl * FEE
                maxgain = max(pay(x) for x in pts) - mid
            else:
                r0 = max(mid, 0) * 100 + 2 * nl * FEE
                maxgain = None
            if r0 <= 5:
                continue
            first = min(l[0] for l in legs)
            planned = first - timedelta(days=21) if X.get("d21") else first
            t = Trade()
            t.sym, t.inst, t.d, t.side = s, ii, b.d, side
            t.f = (f.get("trend"), f.get("ivband"), f.get("ivr"), f.get("vrp"), f.get("term"), bool(f.get("skew")),
                   any(b.d < x <= planned for x in FOMC), f.get("vixterm"), f.get("vix"))
            t.pm, t.wo, t.wc, t.fe, t.r0 = -mid * 100, wo * 100, 0.0, nl * FEE, r0
            t.marks, t.synth, t.why, t.x = array("f"), 0, None, None
            u["open"].append(dict(t=t, legs=[list(l) + [False] for l in legs], kind=kind, X=X, credit=-mid, debit=mid,
                                  maxgain=maxgain, extra=extra, name=name))

    # ---------------- management ----------------
    def manage(self, s, u, b):
        keep = []
        S = b.S
        for p in u["open"]:
            t, legs, X = p["t"], p["legs"], p["X"]
            done = self.step(s, u, b, p)
            if done:
                t.x = b.d
                if t.pnl(0.5) < -t.R(0.5) * 1.0001:
                    self.counters["capped"] += 1
                self.trades.append(t)
            else:
                keep.append(p)
        u["open"] = keep

    def close_on(self, u, e):
        # close of the expiry day (or the last close before it)
        cd = u["cdates"]
        for j in range(len(cd) - 1, -1, -1):
            if cd[j] <= e:
                return u["closes"][j]
        return u["closes"][-1]

    def close_legs(self, b, t, legs, assigned=False):
        """close live legs at mid; spread cost added to t.wc; returns proceeds per share (None: a leg is unquoted)."""
        for l in legs:
            if not (assigned and l[3] < 0) and b.quote(l[0], l[1], l[2]) is None:
                return None
        v = 0.0
        for l in legs:
            e, R, k, q = l[0], l[1], l[2], l[3]
            if assigned and q < 0:
                v += q * intrinsic(R, k, b.S)
                continue
            qq = b.quote(e, R, k)
            if (e, R, k) not in b.q:
                t.synth += 1
            v += q * (qq[0] + qq[1]) / 2
            t.wc += abs(q) * (qq[1] - qq[0]) * 100
            t.fe += abs(q) * FEE
        return v

    def step(self, s, u, b, p):
        t, legs, X, kind = p["t"], p["legs"], p["X"], p["kind"]
        d, S = b.d, b.S
        for l in legs:
            if not l[4] and l[0] <= d:
                Se = self.close_on(u, l[0])
                t.pm += l[3] * intrinsic(l[1], l[2], Se) * 100
                l[4] = True
        live = [l for l in legs if not l[4]]
        if not live:
            t.why = "expiry"
            return True
        if kind == "cal" and len(live) < len(legs):
            v = self.close_legs(b, t, live)
            if v is None:
                return False
            t.pm += v * 100
            t.why = "front expired"
            return True
        if kind == "diag" and len(live) < len(legs):
            L = live[0]
            if (L[0] - d).days > 35:
                eS = b.pick_exp(30, 14, min(45, (L[0] - d).days - 7))
                ks = eS and b.by_delta(eS, "C", 0.30)
                if eS and ks and ks > L[2]:
                    qq = b.q.get((eS, "C", ks))
                    if qq and qq[0] > 0:
                        t.pm += (qq[0] + qq[1]) / 2 * 100
                        t.wo += (qq[1] - qq[0]) * 100
                        t.fe += FEE
                        p["legs"] = [L, [eS, "C", ks, -1, False]]
                        return False
            v = self.close_legs(b, t, live)
            if v is None:
                return False
            t.pm += v * 100
            t.why = "long leg done"
            return True
        # mark at mid
        mv, unmarked = 0.0, False
        for l in live:
            qq = b.quote(l[0], l[1], l[2])
            if qq is None:
                unmarked = True
                break
            mv += l[3] * (qq[0] + qq[1]) / 2
        if unmarked:
            self.counters["unmarked"] += 1
            return False
        t.marks.append(t.pm + mv * 100 - t.fe)
        exit_ = None
        for l in live:
            if l[3] < 0:
                qq = b.q.get((l[0], l[1], l[2]))
                if not qq:
                    continue
                it = intrinsic(l[1], l[2], S)
                tv = (qq[0] + qq[1]) / 2 - it
                exm = d.month in (3, 6, 9, 12) and d.day <= 21
                if it > 0 and (tv < 0.05 or (l[1] == "C" and exm and tv < u["lastdiv"])):
                    exit_ = "assigned"
        ex = p["extra"]
        if not exit_ and ex.get("after") and d > ex["after"]:
            exit_ = "event passed"
        if not exit_ and ex.get("iv"):
            cl = u["closes"]
            if len(cl) >= 21:
                rs = [math.log(cl[j] / cl[j - 1]) for j in range(len(cl) - 20, len(cl))]
                if math.sqrt(sum(x * x for x in rs) / 20 * 252) > ex["iv"]:
                    exit_ = "rv above iv"
        if not exit_ and kind == "credit":
            cost = -mv
            if X.get("tp") and cost <= (1 - X["tp"]) * p["credit"]:
                exit_ = "profit"
            elif X.get("stop") and cost >= X["stop"] * p["credit"]:
                exit_ = "stop"
            elif X.get("brk") and any(l[3] < 0 and ((l[1] == "P" and S < l[2] * (1 - X["brk"])) or (l[1] == "C" and S > l[2] * (1 + X["brk"]))) for l in live):
                exit_ = "breach"
        elif not exit_ and kind in ("debit", "long", "cal") and X.get("tp"):
            if kind == "debit" and p["maxgain"] and mv - p["debit"] >= X["tp"] * p["maxgain"]:
                exit_ = "profit"
            elif kind != "debit" and mv >= (1 + X["tp"]) * p["debit"]:
                exit_ = "profit"
        first = min(l[0] for l in live)
        if not exit_ and X.get("d21") and (first - d).days <= 24:
            exit_ = "dte21"
        if exit_:
            v = self.close_legs(b, t, live, assigned=(exit_ == "assigned"))
            if v is None:
                return False
            if exit_ == "assigned":
                self.counters["assigned"] += 1
            t.pm += v * 100
            t.why = exit_
            return True
        return False

    # ---------------- analysis ----------------
    def on_end_of_algorithm(self):
        sections = {}
        for key, fn in (("A", self.out_a), ("W", self.out_w), ("F", self.out_f), ("P", self.out_p)):
            L = []
            try:
                fn(L.append)
            except Exception as e:
                L.append(f"ERR {key} {e}")
            sections[key] = L
        txt = "\n".join(sections[OUTPUT])
        for i in range(0, len(txt), 3000):
            self.log(txt[i:i + 3000])
        n = 0
        for key in ("A", "W", "F", "P"):
            for line in sections[key]:
                n += 1
                self.set_runtime_statistic(f"{key}{n:03d}", line[:250])

    def sel(self, sym, name, vi, xi, spec, ds=None, de=None):
        if not hasattr(self, "tix"):
            self.tix = {}
            for t in self.trades:
                self.tix.setdefault((t.sym, self.insts[t.inst][0], self.insts[t.inst][2], self.insts[t.inst][4]), []).append(t)
        out = []
        pool = self.tix.get((sym, name, vi, xi), []) if sym else [t for s in SYMBOLS for t in self.tix.get((s, name, vi, xi), [])]
        for t in pool:
            if ds and t.d < ds or de and t.d >= de:
                continue
            if passes(t, spec):
                out.append(t)
        return out

    def out_a(self, P):
        c = self.counters
        P("COVERAGE " + " ".join(f"{s}:wk{u['weeks']}/nochain{u['nochain']}" for s, u in self.u.items()) +
          f" trades={len(self.trades)} synthQuotes={sum(t.synth for t in self.trades)} assigned={c['assigned']} capped={c['capped']} unmarkedWeeks={c['unmarked']}")
        P("# brief default (variant 0, exit 0, its regime). r at phi .5 | .25 | .075; n win/be IS/OOS h1/h2 Ryr Ryr-best3 crisis-years worst")
        for name, *_ in CATALOG:
            spec = DEFAULT[name]
            for s in SYMBOLS:
                tr = self.sel(s, name, 0, 0, spec)
                P(f"{name[:8]} {s} [{flabel(spec)}] " + fmt(tr))
    def out_w(self, P):
        P("# (a) IV direction: mean r(.5) +- CI by IV-rank band and by VIX (SPY), variant 0 exit 0, no other filter")
        for name in ("BullPut", "BearCall", "Condor", "IronFly", "SelloffPut", "BullCall", "BearPut", "Calendar"):
            row = []
            for s in SYMBOLS:
                for band in ("low", "mid", "high"):
                    row.append(f"{s[0]}{band[0]}:" + short(self.sel(s, name, 0, 0, dict(ivr=band))))
            spy = [t for t in self.sel("SPY", name, 0, 0, {})]
            for lo, hi in ((0, 15), (15, 20), (20, 25), (25, 99)):
                row.append(f"vix{lo}:" + short([t for t in spy if t.f[8] and lo <= t.f[8] < hi]))
            P(f"{name[:8]} " + " ".join(row))
        P("# walk-forward: best (variant,exit,filter) on 2010-16 entries with n>=30, then 2017-26 untouched. tried=combos searched")
        for name, fn, vars_, exits in CATALOG:
            for s in SYMBOLS:
                best, tried = None, 0
                for vi in range(len(vars_)):
                    for xi in range(len(exits)):
                        for spec in FILTERS + [DEFAULT[name]]:
                            tried += 1
                            tr = self.sel(s, name, vi, xi, spec, de=IS_END)
                            if len(tr) < 30:
                                continue
                            m = mean([t.r(0.5) for t in tr])
                            if best is None or m > best[0]:
                                best = (m, vi, xi, spec, len(tr))
                if not best:
                    P(f"WF {name[:8]} {s} tried={tried} none")
                    continue
                oos = self.sel(s, name, best[1], best[2], best[3], ds=IS_END)
                self.wfp = getattr(self, "wfp", [])
                self.wfp.append((name, s, best[1], best[2], best[3], best[0], oos))
                P(f"WF {name[:8]} {s} tried={tried} pick=v{best[1]}x{best[2]}[{flabel(best[3])}] IS {best[0]:+.3f}(n{best[4]}) OOS " + short(oos) + " oos.25 " + short(oos, 0.25) + " oos+25%slip " + short(oos, 0.625))

    def out_f(self, P):
        P("# filters one at a time, variant 0 exit 0, all 3 symbols pooled: mean r(.5)/n; then SPY only. Index: " + "; ".join(f"{i}={flabel(sp)}" for i, sp in enumerate(FILTERS)))
        for name in ("BullPut", "BearCall", "Condor", "IronFly", "BWCondor", "SelloffPut", "BullCall", "BearPut", "Calendar", "Diagonal"):
            for s in (None, "SPY"):
                P(f"F {name[:8]} {s or 'ALL'} " + " ".join(f"{i}:" + sh2(self.sel(s, name, 0, 0, sp)) for i, sp in enumerate(FILTERS)))

    def out_p(self, P):
        # yearly R sums for the brief default of each strategy, SPY
        P("# yearly sum of r(.5), SPY, brief default")
        for name, *_ in CATALOG:
            tr = self.sel("SPY", name, 0, 0, DEFAULT[name])
            ys = {}
            for t in tr:
                ys[t.d.year] = ys.get(t.d.year, 0) + t.r(0.5)
            P(f"Y {name[:8]} " + " ".join(f"{y % 100:02d}:{v:+.1f}" for y, v in sorted(ys.items())))
        # portfolios: brief default of each credit strategy on SPY + a book of all positive-IS picks
        P("# portfolios 2010-26 ($50k, 1% risk/trade, 5% open, 2% per symbol; fractional size; phi .5): CAGR maxDD sharpe worstMonth / after tax")
        spyb = self.bench()
        P(f"SPY buy&hold CAGR {spyb[0]:.2%} DD {spyb[1]:.1%} after-tax {spyb[2]:.2%}")
        for name in ("BullPut", "Condor", "SelloffPut", "BullCall", "Hedge"):
            tr = self.sel(None, name, 0, 0, DEFAULT[name])
            for mode in ("alone", "margin", "cash90"):
                r = self.portfolio(tr, mode)
                P(f"PF {name[:8]} {mode} {r}")
        # combination: every walk-forward pick whose in-sample mean was > 0, traded only out of sample (2017-26)
        picks = [x for x in getattr(self, "wfp", []) if x[5] > 0]
        book = [t for x in picks for t in x[6]]
        b2 = self.bench(IS_END)
        P(f"# combo of {len(picks)} WF picks with IS>0, OOS 2017-26 only; SPY 2017-26 CAGR {b2[0]:.2%} DD {b2[1]:.1%} AT {b2[2]:.2%}")
        for mode in ("alone", "margin", "cash90"):
            P(f"PFC all-picks {mode} " + self.portfolio(book, mode, d0=IS_END))
        for x in picks:
            P(f"PFC {x[0][:8]} {x[1]} alone " + self.portfolio(x[6], "alone", d0=IS_END))
        # correlation of monthly R between picks (OOS)
        series = []
        for x in picks:
            m = {}
            for t in x[6]:
                m[(t.d.year, t.d.month)] = m.get((t.d.year, t.d.month), 0) + t.r(0.5)
            series.append((x[0][:6] + x[1][0], m))
        months = sorted({k for _, m in series for k in m})
        cors = []
        for i in range(len(series)):
            for j in range(i + 1, len(series)):
                a = [series[i][1].get(k, 0) for k in months]
                c_ = [series[j][1].get(k, 0) for k in months]
                ma, mc = mean(a), mean(c_)
                sa = sum((x - ma) ** 2 for x in a) ** .5
                sc = sum((x - mc) ** 2 for x in c_) ** .5
                if sa > 0 and sc > 0:
                    cors.append((sum((x - ma) * (y - mc) for x, y in zip(a, c_)) / sa / sc, series[i][0], series[j][0]))
        if cors:
            cors.sort()
            P(f"CORR mean {mean([c[0] for c in cors]):+.2f} min {cors[0][0]:+.2f}({cors[0][1]}/{cors[0][2]}) max {cors[-1][0]:+.2f}({cors[-1][1]}/{cors[-1][2]})")

    def bench(self, d0=None):
        w = [x for x in self.spy_w if d0 is None or x[0] >= d0]
        sh, cash, peak, mdd, yd = 1.0, 0.0, w[0][1], 0.0, 0.0
        tax = 0.0
        for i, (d, S, dv) in enumerate(w):
            sh += sh * dv / S
            tax += sh * dv * 0.214 / S
            v = sh * S
            peak = max(peak, v)
            mdd = max(mdd, 1 - v / peak)
        yrs = (w[-1][0] - w[0][0]).days / 365.25
        v = sh * w[-1][1]
        at = v - (v - w[0][1]) * 0.214 - tax * w[-1][1]
        return (v / w[0][1]) ** (1 / yrs) - 1, mdd, (max(at, 1) / w[0][1]) ** (1 / yrs) - 1

    def portfolio(self, trades, mode, start=50000.0, risk=0.01, maxopen=0.05, maxsym=0.02, phi=0.5, tax=0.35, d0=None):
        w = [x for x in self.spy_w if d0 is None or x[0] >= d0]
        w0 = {"alone": 0.0, "margin": 1.0, "cash90": 0.9}[mode]
        sh = start * w0 / w[0][1]
        cash = start * (1 - w0)
        byd = {}
        for t in trades:
            byd.setdefault(t.d, []).append(t)
        open_, peak, mdd, eqs = [], start, 0.0, []
        yo = yi = yd = 0.0
        carry = 0.0
        eqT_adj = 0.0
        for i, (d, S, dv) in enumerate(w):
            for o in [o for o in open_ if o[0].x <= d]:
                cash += o[1] * o[0].pnl(phi)
                yo += o[1] * o[0].pnl(phi)
                open_.remove(o)
            if w0 > 0 and dv > 0:
                cash += sh * dv
                yd += sh * dv
            mtm = 0.0
            for t, n, j0 in open_:
                k = min(len(t.marks), i - j0) - 1
                mtm += n * (t.marks[k] if k >= 0 else 0.0)
            eq = sh * S + cash + mtm
            for t in byd.get(d, []):
                orisk = sum(n * o.R(phi) for o, n, _ in open_)
                srisk = sum(n * o.R(phi) for o, n, _ in open_ if o.sym == t.sym)
                R = t.R(phi)
                n = min(risk * eq / R, (maxopen * eq - orisk) / R, (maxsym * eq - srisk) / R)
                if mode == "cash90":
                    n = min(n, (cash - orisk) / R)
                if n >= 0.05:
                    open_.append((t, n, i))
            if i + 1 < len(w):
                dd = (w[i + 1][0] - d).days
                rr = RATES.get(d.year, 0.03)
                it = cash * (rr if cash >= 0 else rr + 0.015) * dd / 365
                cash += it
                yi += it
                if w[i + 1][0].year != d.year:
                    g = yo + carry
                    tx = 0.0
                    if g > 0:
                        tx += g * tax
                        carry = 0.0
                    else:
                        carry = g
                    tx += max(yi, 0) * 0.35 + yd * 0.214
                    eqT_adj += tx
                    yo = yi = yd = 0.0
            peak = max(peak, eq)
            mdd = max(mdd, 1 - eq / peak)
            eqs.append(eq)
        yrs = (w[-1][0] - w[0][0]).days / 365.25
        eq = eqs[-1]
        rets = [eqs[j] / eqs[j - 1] - 1 for j in range(1, len(eqs))]
        ex = [x - 0.015 / 52 for x in rets]
        sd = (sum((x - mean(ex)) ** 2 for x in ex) / (len(ex) - 1)) ** 0.5
        sharpe = mean(ex) / sd * 52 ** 0.5 if sd > 0 else 0
        dn = (sum(min(x, 0) ** 2 for x in ex) / len(ex)) ** 0.5
        sortino = mean(ex) / dn * 52 ** 0.5 if dn > 0 else 0
        mo = {}
        for (dd_, _, _), e_ in zip(w, eqs):
            mo.setdefault((dd_.year, dd_.month), [e_, e_])[1] = e_
        ks = sorted(mo)
        wm = min(((mo[ks[j]][1] / mo[ks[j - 1]][1] - 1), ks[j]) for j in range(1, len(ks))) if len(ks) > 1 else (0, None)
        # after tax: approximate by removing yearly taxes paid (no compounding effect on later sizing) and SPY LT gain
        eqT = eq - eqT_adj - (max(sh * w[-1][1] - start * w0, 0) * 0.214 if w0 else 0)
        return (f"{(eq / start) ** (1 / yrs) - 1:+.2%} DD {mdd:.1%} Sh {sharpe:.2f} So {sortino:.2f} wm {wm[0]:+.1%}@{wm[1][0] % 100 if wm[1] else 0}-{wm[1][1] if wm[1] else 0}"
                f" / AT {(max(eqT, 1) / start) ** (1 / yrs) - 1:+.2%}")


def passes(t, sp):
    trend, band, ivr, vrp, term, skew, black, vixterm, vix = t.f
    if "ivr" in sp:
        if ivr is None:
            return False
        if sp["ivr"] == "gt70":
            if ivr <= 70:
                return False
        elif band != sp["ivr"]:
            return False
    if "vrp" in sp and vrp != sp["vrp"]:
        return False
    if "term" in sp and term != sp["term"]:
        return False
    if sp.get("blackout") and black:
        return False
    if sp.get("skew") and not skew:
        return False
    tr = sp.get("trend")
    if tr in ("up", "down") and trend != tr:
        return False
    if tr in ("with", "against"):
        if trend is None:
            return False
        if t.side != "neutral":
            aligned = (t.side == "bull") == (trend == "up")
            if (tr == "with") != aligned:
                return False
    return True


def mean(a):
    return sum(a) / len(a) if a else float("nan")


def ci(trs, phi=0.5):
    xs = [t.r(phi) for t in trs]
    n = len(xs)
    if n < 2:
        return float("nan")
    m = mean(xs)
    sd = (sum((x - m) ** 2 for x in xs) / (n - 1)) ** 0.5
    hold = mean([(t.x - t.d).days / 7 for t in trs])
    return 1.96 * sd / (n / max(1.0, hold)) ** 0.5


def sh2(trs, phi=0.5):
    return f"{mean([t.r(phi) for t in trs]):+.3f}/{len(trs)}" if len(trs) >= 2 else f"-/{len(trs)}"


def short(trs, phi=0.5):
    if len(trs) < 2:
        return f"n{len(trs)}"
    return f"{mean([t.r(phi) for t in trs]):+.3f}±{ci(trs, phi):.3f}(n{len(trs)})"


def fmt(trs):
    if len(trs) < 2:
        return f"n{len(trs)}"
    xs = [t.r(0.5) for t in trs]
    w = [x for x in xs if x > 0]
    l_ = [x for x in xs if x <= 0]
    be = (-mean(l_) / (mean(w) - mean(l_))) if w and l_ else float("nan")
    IS = [t.r(0.5) for t in trs if t.d < IS_END]
    OS = [t.r(0.5) for t in trs if t.d >= IS_END]
    h1 = [t.r(0.5) for t in trs if t.d.year < 2018]
    h2 = [t.r(0.5) for t in trs if t.d.year >= 2018]
    ys = {}
    for t in trs:
        ys[t.d.year] = ys.get(t.d.year, 0) + t.r(0.5)
    srt = sorted(ys.values(), reverse=True)
    ny = max(len(ys), 1)
    cr = " ".join(f"{y % 100}:{ys.get(y, 0):+.1f}" for y in (2011, 2015, 2018, 2020, 2022))
    return (f"{mean(xs):+.3f}|{mean([t.r(.25) for t in trs]):+.3f}|{mean([t.r(.075) for t in trs]):+.3f} ±{ci(trs):.3f} n{len(xs)} "
            f"w{len(w) / len(xs):.2f}/{be:.2f} IS{mean(IS):+.3f} OOS{mean(OS):+.3f} h{mean(h1):+.3f}/{mean(h2):+.3f} "
            f"Ry{sum(srt) / ny:+.2f}/{sum(srt[3:]) / max(ny - 3, 1):+.2f} [{cr}] min{min(xs):+.2f} R${mean([t.R(.5) for t in trs]):.0f}")
