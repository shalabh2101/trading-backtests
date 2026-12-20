"""
Money-flow gauges and deployment tests (plan: Claude Doc "Money-flow dashboard and deployment test", 2026-12-20).

Pure numpy/pandas so the same code runs in QuantConnect (money_flow_qc.py feeds QC's daily split+dividend adjusted
bars) and locally on synthetic data (analysis/money_flow_local_test.py). Only aggregates leave QuantConnect.

Gauges (fixed before any run; each 1 = risk-off, 0 = risk-on, nan = not available yet), read at a signal-day close:
  g1 US trend        SPY 12m (252d) total return < cash 12m, OR SPY close < its 200-day average
  g2 sector breadth  share of SPDR sectors (with 12m history) whose 12m return beats cash < 50%
  g3 cyc vs def      mean 6m return of XLY,XLK,XLI < mean 6m return of XLP,XLU,XLV
  g4 credit          HYG 3m return < IEF 3m return (LQD vs IEF before HYG has 3m history)
  g5 US vs world     SPY 12m minus mean(EFA, EEM) 12m: context only, never in the score
  g6 global breadth  share of the 7 country/region ETFs above their 200-day average < 40%
  g7 safe havens     mean 3m return of GLD/TLT beats SPY 3m AND UUP 3m > 0 (UUP leg skipped before it exists)
  g8 fear and curve  VIX close > VIX3M close, OR 10y-3m spread > 0 now after being < 0 within the past 252 days
Composite score = number of risk-off gauges among g1,g2,g3,g4,g6,g7,g8 (0..7).

Decisions (fixed rules from the plan):
  SIP pacing  $1,000/month into SPY/QQQ 50/50. Score 0-1: 150% (extra from a T-bill buffer, if any), 2-4: 100%,
              5+: 50% with the rest parked in T-bills. Default: 100% every month.
  Lump sum    $50k into SPY. Score 0-2: all in now. 3+: one-sixth a month until the score is <= 2, then the rest.
              Defaults: all in now; one-twelfth a month for 12 months. Judged after 36 and 60 months.
  LEAP gate   $74k sleeve. Score 0-2: S11 LEAP sleeve (1.5x SPY via ~80-delta calls ~540 days out, rolled after
              367 days, Black-Scholes priced at VIX x K_IV, 1% half-spread); otherwise plain SPY.
              Defaults: LEAPs always; never (SPY); gated by g1 alone.
Trades at the next day's open, 5 bps per side on ETFs. Taxes (NJ): long-term 21.4%, short-term 35%, T-bill
interest 35% yearly, SPY dividend drag 1.7% x 21.4% yearly on SPY held; liquidation tax at the end.
"""
import math
import numpy as np
import pandas as pd

SECT11 = ["XLK", "XLF", "XLV", "XLY", "XLP", "XLE", "XLI", "XLB", "XLU", "XLRE", "XLC"]
STYLE = ["SPY", "QQQ", "IWM", "RSP"]
COUNTRIES = ["EFA", "EEM", "VGK", "EWJ", "FXI", "EWZ", "INDA"]
ASSETS = ["SHY", "IEF", "TLT", "TIP", "LQD", "HYG", "GLD", "DBC", "UUP", "VNQ"]
CASHETF = ["BIL", "SGOV"]
TICKERS = SECT11 + STYLE + COUNTRIES + ASSETS + CASHETF
CASH = "CASH"
SCORED = ["g1", "g2", "g3", "g4", "g6", "g7", "g8"]
ALLG = ["g1", "g2", "g3", "g4", "g5", "g6", "g7", "g8"]

LT, ST, INT_TAX, DIV_Y = 0.214, 0.35, 0.35, 0.017
SLIP = 0.0005
Y12, Y6, Y3 = 252, 126, 63


# ----------------------------------------------------------------------------- data
class Market:
    """closes/opens: DataFrames (days x tickers incl. CASH index). ext: DataFrame days x [vix, vix3m, y3m, y10]."""

    def __init__(self, opens, closes, ext):
        self.days = closes.index
        self.c = closes
        self.co = closes.values.astype(float)
        self.oo = opens.reindex(columns=closes.columns).values.astype(float)
        self.col = {t: j for j, t in enumerate(closes.columns)}
        self.ext = ext.reindex(self.days).ffill()
        self.vix = self.ext["vix"].values if "vix" in ext else np.full(len(self.days), np.nan)
        self.vix3m = self.ext["vix3m"].values if "vix3m" in ext else np.full(len(self.days), np.nan)
        self.y3m = self.ext["y3m"].values if "y3m" in ext else np.full(len(self.days), np.nan)
        self.y10 = self.ext["y10"].values if "y10" in ext else np.full(len(self.days), np.nan)
        self.di = {pd.Timestamp(d): i for i, d in enumerate(self.days)}
        self._sched = {}
        self._g = {}

    def px(self, t, i):
        j = self.col.get(t)
        return np.nan if j is None else self.co[i, j]

    def opx(self, t, i):
        j = self.col.get(t)
        v = np.nan if j is None else self.oo[i, j]
        return v if np.isfinite(v) else self.px(t, i - 1)

    def ret(self, t, i, L):
        if i - L < 0:
            return np.nan
        a, b = self.px(t, i - L), self.px(t, i)
        return b / a - 1 if (np.isfinite(a) and np.isfinite(b) and a > 0) else np.nan

    def sma(self, t, i, n):
        j = self.col.get(t)
        if j is None or i - n + 1 < 0:
            return np.nan
        w = self.co[i - n + 1:i + 1, j]
        return float(w.mean()) if np.isfinite(w).all() else np.nan

    def schedule(self, mode="last"):
        if mode in self._sched:
            return self._sched[mode]
        s = pd.Series(self.days, index=self.days)
        g = s.groupby([self.days.year, self.days.month])
        if mode == "last":
            sig = g.max()
        elif mode == "first":
            sig = g.min()
        elif mode == "mid":
            sig = g.apply(lambda x: x[x.dt.day >= 15].min() if (x.dt.day >= 15).any() else x.max())
        else:
            raise ValueError(mode)
        sig_i = np.array([self.di[pd.Timestamp(d)] for d in sig.values])
        sig_i = sig_i[sig_i + 1 < len(self.days)]
        self._sched[mode] = (sig_i, sig_i + 1)
        return self._sched[mode]


# ----------------------------------------------------------------------------- gauges
def gauges(mk, i):
    """Return (flags dict g->1/0/nan, raw dict) at day index i."""
    if i in mk._g:
        return mk._g[i]
    f, raw = {}, {}
    c12 = mk.ret(CASH, i, Y12)
    # g1
    r12 = mk.ret("SPY", i, Y12)
    s200 = mk.sma("SPY", i, 200)
    p = mk.px("SPY", i)
    raw["spy12"], raw["cash12"], raw["spy_vs_200"] = r12, c12, (p / s200 - 1 if np.isfinite(s200) else np.nan)
    f["g1"] = float((r12 < c12) or (p < s200)) if np.isfinite(r12) and np.isfinite(s200) and np.isfinite(c12) else np.nan
    # g2
    rs = [mk.ret(t, i, Y12) for t in SECT11]
    rs = [x for x in rs if np.isfinite(x)]
    raw["sect_n"] = len(rs)
    if len(rs) >= 5 and np.isfinite(c12):
        fr = float(np.mean([x > c12 for x in rs]))
        raw["sect_breadth"] = fr
        f["g2"] = float(fr < 0.5)
    else:
        f["g2"] = np.nan
    # g3
    cy = [mk.ret(t, i, Y6) for t in ("XLY", "XLK", "XLI")]
    de = [mk.ret(t, i, Y6) for t in ("XLP", "XLU", "XLV")]
    if all(np.isfinite(cy)) and all(np.isfinite(de)):
        raw["cyc_def"] = float(np.mean(cy) - np.mean(de))
        f["g3"] = float(raw["cyc_def"] < 0)
    else:
        f["g3"] = np.nan
    # g4
    ief = mk.ret("IEF", i, Y3)
    hy = mk.ret("HYG", i, Y3)
    src = hy if np.isfinite(hy) else mk.ret("LQD", i, Y3)
    raw["credit_src"] = "HYG" if np.isfinite(hy) else "LQD"
    if np.isfinite(src) and np.isfinite(ief):
        raw["credit"] = src - ief
        f["g4"] = float(raw["credit"] < 0)
    else:
        f["g4"] = np.nan
    # g5 (context)
    w = [mk.ret(t, i, Y12) for t in ("EFA", "EEM")]
    w = [x for x in w if np.isfinite(x)]
    if np.isfinite(r12) and w:
        raw["us_vs_world"] = r12 - float(np.mean(w))
        f["g5"] = float(raw["us_vs_world"] < 0)      # 1 = money leaning away from the US
    else:
        f["g5"] = np.nan
    # g6
    ab = []
    for t in COUNTRIES:
        s = mk.sma(t, i, 200)
        if np.isfinite(s):
            ab.append(mk.px(t, i) > s)
    raw["glob_n"] = len(ab)
    if len(ab) >= 3:
        raw["glob_breadth"] = float(np.mean(ab))
        f["g6"] = float(raw["glob_breadth"] < 0.4)
    else:
        f["g6"] = np.nan
    # g7
    hv = [mk.ret(t, i, Y3) for t in ("GLD", "TLT")]
    hv = [x for x in hv if np.isfinite(x)]
    s3 = mk.ret("SPY", i, Y3)
    uup = mk.ret("UUP", i, Y3)
    if hv and np.isfinite(s3):
        raw["haven_rel"] = float(np.mean(hv)) - s3
        raw["uup3"] = uup
        f["g7"] = float(raw["haven_rel"] > 0 and (uup > 0 if np.isfinite(uup) else True))
    else:
        f["g7"] = np.nan
    # g8
    v, v3 = mk.vix[i], mk.vix3m[i]
    sp = mk.y10[i] - mk.y3m[i]
    lo = i - Y12
    past = mk.y10[max(lo, 0):i + 1] - mk.y3m[max(lo, 0):i + 1]
    raw["vix"], raw["vix3m"], raw["curve"] = v, v3, sp
    stress = (v > v3) if (np.isfinite(v) and np.isfinite(v3)) else None
    resteep = (sp > 0 and np.nanmin(past) < 0) if (np.isfinite(sp) and np.isfinite(past).any()) else None
    if stress is None and resteep is None:
        f["g8"] = np.nan
    else:
        f["g8"] = float(bool(stress) or bool(resteep))
    mk._g[i] = (f, raw)
    return f, raw


def score_of(f, drop=None, only=None):
    """Composite count. only=g -> 0 or 7 from that single gauge (maps risk-on/off to the two extremes)."""
    if only is not None:
        v = f.get(only, np.nan)
        return np.nan if not np.isfinite(v) else 7.0 * v
    keys = [g for g in SCORED if g != drop]
    vals = [f[g] for g in keys if np.isfinite(f[g])]
    return float(sum(vals)) if vals else np.nan


def monthly_scores(mk, sched="last", drop=None, only=None, lag=0):
    sig_i, exe_i = mk.schedule(sched)
    out = np.full(len(sig_i), np.nan)
    for k, i in enumerate(sig_i):
        out[k] = score_of(gauges(mk, i)[0], drop=drop, only=only)
    if lag:
        out = np.r_[np.full(lag, np.nan), out[:-lag]]
    return out


# ----------------------------------------------------------------------------- helpers
def cagr(v0, v1, yrs):
    return (v1 / v0) ** (1 / yrs) - 1 if v0 > 0 and v1 > 0 and yrs > 0 else np.nan


def maxdd(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return np.nan
    return float((x / np.maximum.accumulate(x) - 1).min())


def irr_monthly(flows):
    """flows: list of (t_years, amount) with contributions negative and final value positive. Annualised IRR."""
    def npv(r):
        return sum(a / (1 + r) ** t for t, a in flows)
    lo, hi = -0.9, 1.0
    for _ in range(100):
        m = (lo + hi) / 2
        if npv(m) > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def span(mk, sig_i, start=None, end=None):
    """Indices k of signal months with start <= date <= end."""
    d = mk.days[sig_i]
    m = np.ones(len(sig_i), bool)
    if start is not None:
        m &= d >= pd.Timestamp(start)
    if end is not None:
        m &= d <= pd.Timestamp(end)
    return np.where(m)[0]


# ----------------------------------------------------------------------------- SIP pacing
def sip_mult_rule(lo=1, hi=5):
    def rule(s):
        if not np.isfinite(s):
            return 1.0
        if s <= lo:
            return 1.5
        if s >= hi:
            return 0.5
        return 1.0
    return rule


def run_sip(mk, scores, rule, start="2000-01-01", end=None, sched="last", C=1000.0, mix=(("SPY", .5), ("QQQ", .5))):
    """Monthly SIP. scores aligned to mk.schedule(sched). Returns dict of results."""
    sig_i, exe_i = mk.schedule(sched)
    ks = span(mk, sig_i, start, end)
    sh = {t: 0.0 for t, _ in mix}
    basis = 0.0
    buf = 0.0          # T-bill buffer, in $
    flows = []
    contributed = 0.0
    t0 = mk.days[exe_i[ks[0]]]
    first = exe_i[ks[0]]
    last = min(exe_i[ks[-1]] + 21, len(mk.days) - 1)
    month_at = {exe_i[k]: k for k in ks}
    cj = mk.col[CASH]
    vals, flow_day = [], []
    year, int_year, div_year = mk.days[first].year, 0.0, 0.0
    n_slow = n_fast = 0
    for i in range(first, last + 1):
        d = mk.days[i]
        if i > first:
            g = mk.co[i, cj] / mk.co[i - 1, cj] - 1
            int_year += buf * g
            buf *= 1 + g
        if d.year != year:          # year end: pay tax on interest, dividend drag
            buf -= INT_TAX * int_year
            for t, _ in mix:
                sh[t] *= 1 - DIV_Y * LT      # same crude dividend-tax drag on both legs and every variant
            int_year = 0.0
            year = d.year
        flow = 0.0
        if i in month_at:
            k = month_at[i]
            m = rule(scores[k])
            contributed += C
            flows.append(((d - t0).days / 365.25, -C))
            flow = C
            if m < 1:
                inv = C * m
                buf += C - inv
                n_slow += 1
            elif m > 1:
                extra = min(buf, C * (m - 1))
                buf -= extra
                inv = C + extra
                n_fast += extra > 0
            else:
                inv = C
            for t, w in mix:
                p = mk.opx(t, i) * (1 + SLIP)
                sh[t] += inv * w / p
            basis += inv
        eq = sum(sh[t] * mk.px(t, i) for t, _ in mix)
        vals.append(eq + buf)
        flow_day.append(flow)
    eq_end = vals[-1] - buf
    tax = LT * max(eq_end - basis, 0) + INT_TAX * int_year
    final_at = vals[-1] - tax
    T = (mk.days[last] - t0).days / 365.25
    irr_pre = irr_monthly(flows + [(T, vals[-1])])
    irr_at = irr_monthly(flows + [(T, final_at)])
    # time-weighted index for drawdown and yearly returns
    v = np.array(vals); fl = np.array(flow_day)
    tw = np.ones(len(v))
    for j in range(1, len(v)):
        tw[j] = tw[j - 1] * ((v[j] - fl[j]) / v[j - 1] if v[j - 1] > 0 else 1.0)
    days = mk.days[first:last + 1]
    ys = pd.Series(tw, index=days).groupby(days.year).last()
    yr = ys.pct_change()
    yr.iloc[0] = ys.iloc[0] - 1
    return dict(contrib=contributed, final_pre=vals[-1], final_at=final_at, irr_pre=irr_pre, irr_at=irr_at,
                dd=maxdd(tw), yearly=yr, slow=n_slow, fast=n_fast, buf_end=buf, months=len(ks))


# ----------------------------------------------------------------------------- lump sum
def run_lump(mk, scores, k0, H, mode, cut=2, L=50000.0, sched="last", ticker="SPY"):
    """mode: 'now' | 'dca12' | 'signal'. Returns (pre-tax value, after-tax value, months to fully invested)."""
    sig_i, exe_i = mk.schedule(sched)
    if k0 + H >= len(sig_i):
        return None
    cj = mk.col[CASH]
    cash, sh, basis, interest = L, 0.0, 0.0, 0.0
    done_at = None
    for k in range(k0, k0 + H):
        i = exe_i[k]
        if k > k0:
            g = mk.co[i, cj] / mk.co[exe_i[k - 1], cj] - 1
            interest += cash * g
            cash *= 1 + g
            if (k - k0) % 12 == 0:
                sh *= 1 - DIV_Y * LT
        if cash <= 0:
            continue
        if mode == "now":
            amt = cash
        elif mode == "dca12":
            amt = min(cash, L / 12) if k - k0 < 11 else cash
        else:
            s = scores[k]
            amt = cash if (not np.isfinite(s) or s <= cut) else min(cash, L / 6)
        p = mk.opx(ticker, i) * (1 + SLIP)
        sh += amt / p
        basis += amt
        cash -= amt
        if cash <= 1e-6 and done_at is None:
            done_at = k - k0
    iE = sig_i[k0 + H]
    g = mk.co[iE, cj] / mk.co[exe_i[k0 + H - 1], cj] - 1
    interest += cash * g
    cash *= 1 + g
    eq = sh * mk.px(ticker, iE)
    pre = eq + cash
    at = pre - LT * max(eq - basis, 0) - INT_TAX * interest
    return pre, at, (done_at if done_at is not None else H)


def lump_table(mk, scores, H, cut=2, start="2000-01-01", end=None, sched="last"):
    sig_i, _ = mk.schedule(sched)
    rows = []
    for k in span(mk, sig_i, start, end):
        a = run_lump(mk, scores, k, H, "now", sched=sched)
        if a is None:
            continue
        b = run_lump(mk, scores, k, H, "signal", cut=cut, sched=sched)
        c = run_lump(mk, scores, k, H, "dca12", sched=sched)
        rows.append(dict(date=mk.days[sig_i[k]], score=scores[k], now=a[1], sig=b[1], dca=c[1], staged=b[2] > 0,
                         months=b[2], now_pre=a[0], sig_pre=b[0]))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- LEAP gate
def _N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_call(S, K, T, r, v, q=0.018):
    if T <= 0:
        return max(S - K, 0.0), (1.0 if S > K else 0.0)
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + v * v / 2) * T) / sq
    return S * math.exp(-q * T) * _N(d1) - K * math.exp(-r * T) * _N(d1 - sq), math.exp(-q * T) * _N(d1)


def strike_for_delta(S, T, r, v, target=0.8):
    lo, hi = 0.3 * S, S
    for _ in range(40):
        m = (lo + hi) / 2
        if bs_call(S, m, T, r, v)[1] > target:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


class Taxer:
    """Realized gains taxed at year end; a net loss is carried forward (as a tax credit) instead of refunded."""
    def __init__(self):
        self.year_tax = 0.0
        self.carry = 0.0

    def realize(self, gain, held_days):
        self.year_tax += gain * (LT if held_days > 365 else ST)

    def settle(self):
        t = self.year_tax - self.carry
        self.year_tax = 0.0
        if t < 0:
            self.carry, t = -t, 0.0
        else:
            self.carry = 0.0
        return t


def run_leap(mk, gate, start="2000-01-01", end=None, sched="last", V0=74000.0, LEV=1.5, K_IV=1.0, HS=0.01,
             q=0.018, tax=True):
    """gate: array aligned to schedule: True = LEAP sleeve, False = plain SPY; None = always LEAP; 'never' = SPY.
    Returns dict with pre-tax and after-tax equity curves (daily), yearly returns, switch count."""
    sig_i, exe_i = mk.schedule(sched)
    ks = span(mk, sig_i, start, end)
    exe_map = {exe_i[k]: k for k in ks}
    first = exe_i[ks[0]]
    lastd = len(mk.days) - 1 if end is None else int(np.searchsorted(mk.days, pd.Timestamp(end), side="right") - 1)
    sj, cj = mk.col["SPY"], mk.col[CASH]
    cash, spy_sh, spy_basis, spy_date = V0, 0.0, 0.0, None
    qty, K, exp, entry, c_basis = 0.0, 0.0, None, None, 0.0
    tx = Taxer()
    int_year = 0.0
    year = mk.days[first].year
    curve, switches = [], 0
    mode = None

    def rate(i):
        y = mk.y3m[i]
        return (y / 100.0) if np.isfinite(y) else 0.02

    def vol(i):
        v = mk.vix[i]
        return max((v if np.isfinite(v) else 20.0) / 100 * K_IV, 0.08)

    def call_val(i, S):
        return bs_call(S, K, max((exp - mk.days[i]).days, 0) / 365.0, rate(i), vol(i), q)

    def sell_calls(i, S):
        nonlocal cash, qty
        p = call_val(i, S)[0]
        proceeds = qty * p * (1 - HS) * 100
        tx.realize(proceeds - c_basis, (mk.days[i] - entry).days)
        cash += proceeds
        qty = 0.0

    def buy_calls(i, S):
        nonlocal cash, qty, K, exp, entry, c_basis
        T = 540 / 365.0
        r, v = rate(i), vol(i)
        K = strike_for_delta(S, T, r, v)
        p, dl = bs_call(S, K, T, r, v, q)
        n = LEV * cash / (dl * S * 100)
        cost = n * p * (1 + HS) * 100
        if cost > 0.97 * cash:
            n = 0.97 * cash / (p * (1 + HS) * 100)
            cost = n * p * (1 + HS) * 100
        qty, cash, c_basis = n, cash - cost, cost
        exp, entry = mk.days[i] + pd.Timedelta(days=540), mk.days[i]

    def sell_spy(i):
        nonlocal cash, spy_sh, spy_basis
        p = mk.opx("SPY", i) * (1 - SLIP)
        proceeds = spy_sh * p
        tx.realize(proceeds - spy_basis, (mk.days[i] - spy_date).days)
        cash += proceeds
        spy_sh, spy_basis = 0.0, 0.0

    def buy_spy(i):
        nonlocal cash, spy_sh, spy_basis, spy_date
        p = mk.opx("SPY", i) * (1 + SLIP)
        spy_sh += cash / p
        spy_basis += cash
        spy_date = mk.days[i]
        cash = 0.0

    for i in range(first, lastd + 1):
        d = mk.days[i]
        S = mk.co[i, sj]
        if i > first:
            g = mk.co[i, cj] / mk.co[i - 1, cj] - 1
            int_year += cash * g
            cash *= 1 + g
        if d.year != year:
            if tax:
                due = tx.settle() + INT_TAX * int_year
                if spy_sh > 0:
                    spy_sh *= 1 - DIV_Y * LT
                cash -= due
                if cash < 0 and spy_sh > 0:          # pay from SPY (ignores the small extra tax on that sale)
                    px = mk.co[i - 1, sj]
                    n = min(-cash / px, spy_sh)
                    spy_basis *= (spy_sh - n) / spy_sh
                    spy_sh -= n
                    cash = 0.0
            int_year = 0.0
            year = d.year
        # desired mode
        if i in exe_map or mode is None:
            k = exe_map.get(i, ks[0])
            if gate is None:
                want = "L"
            elif isinstance(gate, str) and gate == "never":
                want = "S"
            else:
                gv = gate[k]
                want = mode if gv is None or (isinstance(gv, float) and not np.isfinite(gv)) else ("L" if gv else "S")
                if want is None:
                    want = "S"
            if want != mode:
                So = mk.opx("SPY", i)
                if mode == "L":
                    sell_calls(i, So)
                elif mode == "S":
                    sell_spy(i)
                if want == "L":
                    buy_calls(i, So)
                else:
                    buy_spy(i)
                if mode is not None:
                    switches += 1
                mode = want
        if mode == "L":
            if (d - entry).days >= 367 or (exp - d).days <= 120:
                sell_calls(i, S)
                buy_calls(i, S)
            val = cash + qty * call_val(i, S)[0] * 100
        else:
            val = cash + spy_sh * S
        curve.append(val)
    # liquidation
    i = lastd
    S = mk.co[i, sj]
    pre = curve[-1]
    if mode == "L":
        p = call_val(i, S)[0]
        proceeds = qty * p * (1 - HS) * 100
        tx.realize(proceeds - c_basis, (mk.days[i] - entry).days)
        at = cash + proceeds
    else:
        proceeds = spy_sh * S
        tx.realize(proceeds - spy_basis, (mk.days[i] - spy_date).days)
        at = cash + proceeds
    at -= (tx.settle() + INT_TAX * int_year) if tax else 0.0
    days = mk.days[first:lastd + 1]
    cs = pd.Series(curve, index=days)
    yrs = (days[-1] - days[0]).days / 365.25
    ys = cs.groupby(days.year).last()
    yr = ys.pct_change()
    yr.iloc[0] = ys.iloc[0] / V0 - 1
    return dict(cagr_pre=cagr(V0, pre, yrs), cagr_at=cagr(V0, at, yrs), dd=maxdd(cs.values), yearly=yr,
                switches=switches, final_at=at, final_pre=pre, yrs=yrs, curve=cs)


# ----------------------------------------------------------------------------- forward-return diagnostics
def fwd_table(mk, scores, sched="last"):
    """Per signal month: score, SPY fwd 3m/12m return minus cash, fwd 12m worst drawdown from the signal close."""
    sig_i, _ = mk.schedule(sched)
    sj, cj = mk.col["SPY"], mk.col[CASH]
    rows = []
    for k, i in enumerate(sig_i):
        if not np.isfinite(scores[k]):
            continue
        r = {"date": mk.days[i], "score": scores[k]}
        for L, nm in ((Y3, "x3"), (Y12, "x12")):
            if i + L < len(mk.days):
                r[nm] = (mk.co[i + L, sj] / mk.co[i, sj]) - (mk.co[i + L, cj] / mk.co[i, cj])
            else:
                r[nm] = np.nan
        if i + Y12 < len(mk.days):
            w = mk.co[i:i + Y12 + 1, sj]
            r["dd12"] = float(w.min() / w[0] - 1)
        else:
            r["dd12"] = np.nan
        rows.append(r)
    return pd.DataFrame(rows)
