# region imports
from AlgorithmImports import *
import math
from array import array
from datetime import date, timedelta
# endregion
"""Library for regime_playbook_qc.py (QC caps a file at 32,000 characters): constants, Black-Scholes, chain book,
strategy builders, trade record and table formatting. Upload as playbook_lib.py next to main.py."""

SYMBOLS = ["SPY", "QQQ", "IWM"]
START, END = (2010, 1, 1), (2026, 12, 1)
ORDER = "AWFP"   # sections A coverage+defaults, W IV direction+walk-forward, F filters, P years+portfolios. The text in this
                 # order fills the 10 KB log first, then 48 runtime statistics of 200 characters (QC truncates longer ones); a 2nd run with "FPWA" gets the rest.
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


# ---------------- condor upgrade run (2026-12-18, Sam): rules fixed before the run ----------------
RUN = "condor"   # "playbook" = the 13-structure catalog above; "condor" = iron-condor upgrades below


def b_condor2(b, f, P):
    g = P.get("gate")
    if g == "selloff" and not (f.get("ret5") is not None and f["ret5"] < -0.02):
        return None
    if g == "calm" and (f.get("vixterm") == "backw" or (f.get("vix") or 0) > 30):
        return None
    e = b.pick_exp(45, 31, 59)
    if not e:
        return None
    dp, dc = P["dp"], P["dc"]
    if g == "trend":   # Sam 2026-12-18: lean with the 200-day trend (below it: far put, close call)
        if f.get("trend") is None:
            return None
        if f["trend"] == "down":
            dp, dc = dc, dp
    kp, kc = b.by_delta(e, "P", dp), b.by_delta(e, "C", dc)
    if not kp or not kc or kc <= kp:
        return None
    lp, lc = b.nearest(e, "P", kp - b.S * P["wp"]), b.nearest(e, "C", kc + b.S * P["wc"])
    if lp is None or lc is None or lp >= kp or lc <= kc:
        return None
    q = P.get("qc", 1.0)
    legs = [(e, "P", kp, -1), (e, "P", lp, 1)]
    if q > 0:
        legs += [(e, "C", kc, -q), (e, "C", lc, q)]
    return legs, "credit", "neutral"


if RUN == "condor":
    BRK = dict(CREDIT_X, brk=0.01)
    _C = dict(dp=.16, dc=.16, wp=.05, wc=.05)
    CATALOG = [
        ("CdBase", b_condor2, [_C], [BRK]),                                         # the condor already tested
        ("CdBaseH", b_condor2, [_C], [HOLD]),                                       # 4. hold to expiry
        ("CdLop", b_condor2, [dict(_C, dp=.20, dc=.08)], [BRK]),                    # 1. lopsided 20d put / 8d call
        ("CdLopH", b_condor2, [dict(_C, dp=.20, dc=.08)], [HOLD]),
        ("CdHalfC", b_condor2, [dict(_C, qc=0.5)], [BRK]),                          # 1b. call side at half size
        ("CdWide10", b_condor2, [dict(_C, wp=.10, wc=.10)], [BRK]),                 # 3. 10% wings
        ("CdSell", b_condor2, [dict(_C, gate="selloff")], [BRK]),                   # 2. only after a > 2% down week
        ("CdSellLH", b_condor2, [dict(_C, dp=.20, dc=.08, gate="selloff")], [HOLD]),
        ("CdCalm", b_condor2, [dict(_C, gate="calm")], [BRK]),                      # 5. skip VIX backwardation / VIX > 30
        ("CdCombo", b_condor2, [dict(dp=.20, dc=.08, wp=.10, wc=.10, gate="calm")], [HOLD]),   # 1+3+4+5 together
        ("CdTrend", b_condor2, [dict(_C, dp=.20, dc=.08, gate="trend")], [BRK]),   # 6. skew with the trend
        ("CdTrendH", b_condor2, [dict(_C, dp=.20, dc=.08, gate="trend")], [HOLD]),
        ("PutRef", b_condor2, [dict(_C, dp=.20, qc=0)], [HOLD]),                    # reference: the put side alone
    ]
    DEFAULT = {n: {} for n, *_ in CATALOG}
    PF_NAMES = [n for n, *_ in CATALOG]
    ORDER = "AP"
else:
    PF_NAMES = ["BullPut", "Condor", "SelloffPut", "BullCall", "Hedge"]


def flabel(sp):
    return " ".join(k if v is True else f"{k}={v}" for k, v in sp.items()) or "none"


# trade record fields (tuple for memory): see PTrade below
class PTrade:
    __slots__ = ("sym", "inst", "d", "x", "pm", "wo", "wc", "fe", "r0", "side", "f", "why", "marks", "synth")

    def r(self, phi):
        R = self.r0 + phi * self.wo
        return (self.pm - phi * (self.wo + self.wc) - self.fe) / R

    def R(self, phi):
        return self.r0 + phi * self.wo

    def pnl(self, phi):
        return self.pm - phi * (self.wo + self.wc) - self.fe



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
