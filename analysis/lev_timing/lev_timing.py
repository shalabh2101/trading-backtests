"""
Leveraged index timing study (follow-up to the Implied Edge TQQQ / 200-day video, lesson 30).

Question: is there a rule for WHEN to hold a 2x/3x index fund (and when to sit in T-bills) that beats
SPY buy-and-hold after NJ tax, with a drawdown Sam can hold, over 1951-2026 (incl. 1973-74, 1987, 2000-02, 2008)?

Data (public, checked against a second source and against QuantConnect 1999-2026):
  S&P 500 daily closes 1950-2026; Shiller monthly dividends (total return); FRED DTB3 3-month T-bill;
  Nasdaq-100 daily closes 1985-2024 (dividend approximated at 0.8%/yr).
Funds: synthetic daily-reset L x index total return - (L-1) x (T-bill + 0.5%) - 0.95% fee - calibrated extra drag
  (3x: 3.0%/yr, 2x: 1.75%/yr, from real TQQQ/UPRO/QLD/SSO in QC). 1x = SPY with a 0.09% fee.
Execution: signal at a close, trade at the NEXT close (lag 1) unless stated. Cost 10 bps of traded value.
Tax (NJ): FIFO lots, 35% short-term (<= 365 days) / 21.4% long-term, T-bill interest 35%, losses carried forward,
  tax paid each year end, everything liquidated at the end. Dividend tax and wash sales ignored for all strategies
  (ignoring dividend tax flatters SPY buy-and-hold slightly).

Usage: python3 -I lev_timing.py DATA_DIR OUT_DIR
"""
import csv, math, sys, json, datetime as dt
from collections import defaultdict

ST, LT = 0.35, 0.214
COST = 0.0010
EXTRA = {1: 0.0, 2: 0.0175, 3: 0.030}
FEE = {1: 0.0009, 2: 0.0095, 3: 0.0095}


# ------------------------------------------------------------------ data
def load(data_dir, which="spx"):
    D = data_dir.rstrip("/") + "/"
    if which == "spx":
        rows = list(csv.reader(open(D + "billionkmstudio_WorksHub_master_data_spx_history.csv")))[1:]
        div_from_shiller = True
    else:
        rows = list(csv.reader(open(D + "Yizhan-Oliver-Shu_jump-models_main_examples_nasdaq_data_NDX.csv")))[1:]
        div_from_shiller = False
    dates = [dt.date.fromisoformat(r[0][:10]) for r in rows]
    px = [float(r[1]) for r in rows]
    # dividend yield by month
    dy = {}
    for r in list(csv.reader(open(D + "shiller.csv")))[1:]:
        if r[2]:
            dy[r[0][:7]] = float(r[2]) / float(r[1])
    last = 0.02
    divs = []
    for d in dates:
        if div_from_shiller:
            last = dy.get(d.strftime("%Y-%m"), last)
            divs.append(last)
        else:
            divs.append(0.008)
    # T-bills
    tb = {}
    for r in list(csv.reader(open(D + "Acelogic_Testfol-MarginStresser_main_data_DTB3.csv")))[1:]:
        if r[1] not in ("", "."):
            tb[dt.date.fromisoformat(r[0])] = float(r[1]) / 100
    rf, lastr = [], 0.011
    for d in dates:
        lastr = tb.get(d, lastr)
        rf.append(lastr / 252)
    ret = [0.0] + [px[i] / px[i - 1] - 1 + divs[i] / 252 for i in range(1, len(px))]
    return dict(d=dates, px=px, r=ret, rf=rf)


def fund_returns(r, rf, L):
    return [L * x - (L - 1) * (f + 0.005 / 252) - (FEE[L] + EXTRA[L]) / 252 for x, f in zip(r, rf)]


# ------------------------------------------------------------------ indicators
def sma(px, n):
    out, s = [None] * len(px), 0.0
    for i, x in enumerate(px):
        s += x
        if i >= n:
            s -= px[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def ema(px, n):
    out, a, e = [None] * len(px), 2 / (n + 1), None
    for i, x in enumerate(px):
        e = x if e is None else e + a * (x - e)
        out[i] = e if i >= n else None
    return out


def rvol(px, n):
    out = [None] * len(px)
    lr = [0.0] + [math.log(px[i] / px[i - 1]) for i in range(1, len(px))]
    s = s2 = 0.0
    for i in range(len(px)):
        s += lr[i]; s2 += lr[i] ** 2
        if i >= n:
            s -= lr[i - n]; s2 -= lr[i - n] ** 2
        if i >= n:
            m = s / n
            out[i] = math.sqrt(max(s2 / n - m * m, 0) * 252)
    return out


def above(px, ma, band=0.0):
    w, prev = [0.0] * len(px), 0.0
    for i, (p, m) in enumerate(zip(px, ma)):
        if m is None:
            continue
        if band == 0:
            prev = 1.0 if p > m else 0.0
        elif prev and p < m * (1 - band):
            prev = 0.0
        elif not prev and p > m * (1 + band):
            prev = 1.0
        w[i] = prev
    return w


# ------------------------------------------------------------------ simulation
def simulate(data, funds, weights, i0, i1, lag=1, tax=True, min_trade=0.05):
    """funds: {L: daily returns}; weights: {L: list of target weights decided at close i}.
    Returns dict with equity curve (pre-tax) and after-tax final value."""
    d, rf = data["d"], data["rf"]
    nav = {L: 1.0 for L in funds}
    units = {L: 0.0 for L in funds}
    lots = {L: [] for L in funds}  # [date, units, cost/unit]
    cash = 1.0
    eq_curve = [1.0]
    pre = 1.0  # pre-tax curve (no taxes paid)
    pre_units = {L: 0.0 for L in funds}
    pre_cash = 1.0
    st = lt = carry = interest = 0.0
    trades = 0
    exposure = 0.0
    yearly = {}
    y_start_val = 1.0

    def sell(L, u, day):
        nonlocal st, lt
        while u > 1e-12 and lots[L]:
            lot = lots[L][0]
            take = min(u, lot[1])
            g = take * (nav[L] - lot[2])
            if (day - lot[0]).days > 365:
                lt += g
            else:
                st += g
            lot[1] -= take
            u -= take
            if lot[1] <= 1e-12:
                lots[L].pop(0)

    for i in range(i0 + 1, i1 + 1):
        # 1) mark to market with day i returns
        for L in funds:
            nav[L] *= 1 + funds[L][i]
        inc = cash * rf[i] if cash > 0 else 0.0
        interest += inc
        cash += inc
        pre_cash += pre_cash * rf[i]
        # 2) trade at close i to the weights decided at close i - lag
        j = i - lag
        tot = cash + sum(units[L] * nav[L] for L in funds)
        ptot = pre_cash + sum(pre_units[L] * nav[L] for L in funds)
        for L in funds:
            tw = weights[L][j] if j >= 0 else 0.0
            cur = units[L] * nav[L] / tot if tot > 0 else 0
            if abs(tw - cur) > min_trade or (tw == 0 and cur > 0) or (tw > 0 and cur == 0 and tw > 1e-9):
                dv = tw * tot - units[L] * nav[L]
                if dv > 0:
                    u = dv / nav[L]
                    lots[L].append([d[i], u, nav[L]])
                    units[L] += u
                    cash -= dv * (1 + COST)
                elif dv < 0:
                    u = min(-dv / nav[L], units[L])
                    sell(L, u, d[i])
                    units[L] -= u
                    cash += u * nav[L] * (1 - COST)
                trades += 1
                pdv = tw * ptot - pre_units[L] * nav[L]
                pre_units[L] += pdv / nav[L]
                pre_cash -= pdv + abs(pdv) * COST
        tot = cash + sum(units[L] * nav[L] for L in funds)
        exposure += sum(units[L] * nav[L] * L for L in funds) / tot if tot > 0 else 0
        last = i == i1
        if last:
            for L in funds:
                if units[L] > 0:
                    sell(L, units[L], d[i])
                    cash += units[L] * nav[L]
                    units[L] = 0.0
        if last or d[i + 1].year != d[i].year:
            st += interest
            interest = 0.0
            if tax:
                tot_g = st + lt + carry
                if tot_g > 0:
                    sa, la = st + carry, lt
                    if sa < 0:
                        la, sa = la + sa, 0.0
                    if la < 0:
                        sa, la = sa + la, 0.0
                    tx = ST * sa + LT * la
                    carry = 0.0
                else:
                    tx, carry = 0.0, tot_g
                cash -= tx
                if cash < 0 and not last:  # sell fund units to pay the tax (gain realised next year)
                    need = -cash
                    for L in funds:
                        if units[L] > 0 and need > 0:
                            u = min(need / nav[L], units[L])
                            sell(L, u, d[i])
                            units[L] -= u
                            cash += u * nav[L]
                            need -= u * nav[L]
            st = lt = 0.0
            ptot = pre_cash + sum(pre_units[L] * nav[L] for L in funds)
            yearly[d[i].year] = ptot / y_start_val - 1
            y_start_val = ptot
        ptot = pre_cash + sum(pre_units[L] * nav[L] for L in funds)
        eq_curve.append(ptot)
    yrs = (d[i1] - d[i0]).days / 365.25
    return dict(curve=eq_curve, after_tax=cash, yrs=yrs, trades=trades, yearly=yearly,
                exposure=exposure / (i1 - i0))


def metrics(res):
    c = res["curve"]
    yrs = res["yrs"]
    cagr = c[-1] ** (1 / yrs) - 1
    at = res["after_tax"] ** (1 / yrs) - 1 if res["after_tax"] > 0 else -1
    pk, mdd = c[0], 0.0
    for x in c:
        pk = max(pk, x)
        mdd = max(mdd, 1 - x / pk)
    rets = [c[k] / c[k - 1] - 1 for k in range(1, len(c))]
    m = sum(rets) / len(rets)
    sd = (sum((x - m) ** 2 for x in rets) / len(rets)) ** 0.5
    return dict(cagr=cagr, at=at, mdd=mdd, sharpe=(m * 252) / (sd * 252 ** 0.5) if sd else 0,
                worst_year=min(res["yearly"].values()), trades_yr=res["trades"] / yrs, expo=res["exposure"])


# ------------------------------------------------------------------ rules
def build_rules(data):
    px = data["px"]
    n = len(px)
    one = [1.0] * n
    s = {k: sma(px, k) for k in (50, 100, 150, 200, 250, 300)}
    e = {k: ema(px, k) for k in (100, 200)}
    v20 = rvol(px, 20)
    rules = {}
    rules["B&H"] = one
    for k in s:
        rules[f"SMA{k}"] = above(px, s[k])
    for b in (0.01, 0.02, 0.03, 0.05):
        rules[f"SMA200 band{int(b*100)}%"] = above(px, s[200], b)
    for k in e:
        rules[f"EMA{k}"] = above(px, e[k])
    for f, sl in ((50, 200), (20, 100)):
        fa, sa = sma(px, f), sma(px, sl)
        rules[f"Cross{f}/{sl}"] = [1.0 if fa[i] is not None and sa[i] is not None and fa[i] > sa[i] else 0.0 for i in range(n)]
    # month-end check of the 200-day
    w, cur = [0.0] * n, 0.0
    a = rules["SMA200"]
    for i in range(n):
        if i + 1 < n and data["d"][i + 1].month != data["d"][i].month:
            cur = a[i]
        w[i] = cur
    rules["SMA200 monthly"] = w
    for v in (0.15, 0.20, 0.25):
        rules[f"Vol20<{int(v*100)}%"] = [1.0 if x is not None and x < v else 0.0 for x in v20]
    for v in (0.20, 0.25, 0.30):
        rules[f"SMA200+Vol20<{int(v*100)}%"] = [1.0 if v20[i] is not None and v20[i] < v and a[i] else 0.0 for i in range(n)]
    return rules, v20, s


def vol_target_rules(data, v20, s200):
    """Continuous: fraction of the 3x fund = min(1, target / (3 x 20-day vol)); optionally 0 below the 200-day."""
    out = {}
    px = data["px"]
    for t in (0.15, 0.20, 0.25, 0.30):
        out[f"VolTarget{int(t*100)}%"] = [0.0 if x is None or x == 0 else min(1.0, t / (3 * x)) for x in v20]
        out[f"VolTarget{int(t*100)}%+SMA200"] = [0.0 if x is None or x == 0 or s200[i] is None or px[i] <= s200[i]
                                                 else min(1.0, t / (3 * x)) for i, x in enumerate(v20)]
    return out


def dip_rules(data, s200):
    """Swing: in an uptrend (above the 200-day), after a 3-day drop of more than x%, hold for h days."""
    px, n = data["px"], len(data["px"])
    out = {}
    for x in (0.02, 0.03, 0.04):
        for h in (5, 10):
            w, left = [0.0] * n, 0
            for i in range(3, n):
                if left > 0:
                    left -= 1
                if s200[i] is not None and px[i] > s200[i] and px[i] / px[i - 3] - 1 < -x:
                    left = h
                w[i] = 1.0 if left > 0 else 0.0
            out[f"Dip{int(x*100)}%/{h}d"] = w
    return out
