"""
ETF Rotation Runbook v2 (monthly dual momentum) - simulation engine.

Pure pandas/numpy, so the same code runs inside QuantConnect (etf_rotation_qc.py feeds it QC's daily
split+dividend adjusted bars) and locally (analysis/etf_rotation_local_test.py feeds it synthetic data).
Only aggregates leave QuantConnect.

Rules implemented exactly as in the handoff "Backtest Handoff - ETF Rotation Runbook v2" (2026-12-20):
  signal at the close of the signal day (base: last trading day of the month), execution at the NEXT day's open,
  score = mean(r3, r6, r12) on signal-day closes, rank descending (ties by r12),
  filter r12(s) > r12(cash) strictly, N = 3 slots, buffer B = 4, empty slots in cash,
  0.10% per side on every traded dollar (cash legs included, monthly re-equalisation included).
Defaults the handoff left open (fixed here before any run):
  - kept holdings re-equalised monthly (variant: drift)
  - a sector joins once it has a close 12 signal-months earlier (XLRE ~Oct 2016, XLC ~Jun 2019)
  - cash = 3-month T-bill index before BIL (May 2007), BIL until SGOV (Jun 2020), then SGOV; one series for
    the filter hurdle and for cash returns
  - random-3 control: each month, 3 sectors drawn at random from those that PASS the filter (eligible = passes
    step 2), no buffer, empty slots to cash; 1,000 runs
  - full portfolio: 25% SPY/QQQ 50/50, 15% GLD, 20% war chest (cash), 40% sleeve; annual July reset; while a
    war-chest drawdown episode is active the reset leaves war chest and deployed SPY alone and resets the rest
    pro rata; tranches 30%/40%/rest of the war chest's value at the episode's starting ATH; checked at month-end
    closes (variant: daily closes); episode ends at a new SPY ATH close; refill at episode end by moving the
    deployed SPY back to the war chest until it is 20% (leftover deployed SPY joins the core);
    variant: refill only at the annual reset.
"""
import numpy as np
import pandas as pd

SECT9 = ["XLK", "XLF", "XLV", "XLY", "XLP", "XLE", "XLI", "XLB", "XLU"]
SECT11 = SECT9 + ["XLRE", "XLC"]
CASH = "CASH"


# ----------------------------------------------------------------------------- data
class Market:
    """Daily adjusted opens/closes (columns = tickers, incl. CASH index whose open = previous close)."""

    def __init__(self, opens, closes):
        self.o = opens
        self.c = closes
        self.days = closes.index
        self.di = {pd.Timestamp(d): i for i, d in enumerate(self.days)}
        self.co = closes.values
        self.oo = opens.values
        self.col = {t: j for j, t in enumerate(closes.columns)}
        self._sched = {}

    def schedule(self, mode):
        """Signal days (one per month) and their execution days (next trading day)."""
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
        sig_i = np.array([self.di[pd.Timestamp(d)] for d in sig.values if self.di[pd.Timestamp(d)] + 1 < len(self.days)])
        exe_i = sig_i + 1
        self._sched[mode] = (sig_i, exe_i)
        return sig_i, exe_i


# ----------------------------------------------------------------------------- sleeve engine
def momentum_table(mk, sig_i, tickers, lookbacks, k):
    """Scores at signal index k (uses only closes at signal days <= k). Returns dict t -> (score, rL..)."""
    out = {}
    need = max(max(lookbacks), 12)
    if k < need:
        return out
    for t in tickers:
        j = mk.col[t]
        p_now = mk.co[sig_i[k], j]
        p12 = mk.co[sig_i[k - 12], j]           # eligibility: a close 12 signal-months earlier
        if not (np.isfinite(p_now) and np.isfinite(p12)):
            continue
        rs = {}
        ok = True
        for L in set(list(lookbacks) + [6, 12]):
            if k - L < 0:
                ok = False; break
            p0 = mk.co[sig_i[k - L], j]
            if not np.isfinite(p0):
                if L in lookbacks:
                    ok = False; break
                rs[L] = np.nan
                continue
            rs[L] = p_now / p0 - 1
        if not ok:
            continue
        out[t] = (float(np.mean([rs[L] for L in lookbacks])), rs)
    return out


def cash_ret(mk, sig_i, k, L):
    j = mk.col[CASH]
    return mk.co[sig_i[k], j] / mk.co[sig_i[k - L], j] - 1


def passes(filt, rs, mk, sig_i, k):
    if filt == "cash12":
        return rs[12] > cash_ret(mk, sig_i, k, 12)
    if filt == "cash6":
        return rs[6] > cash_ret(mk, sig_i, k, 6)
    if filt == "zero12":
        return rs[12] > 0
    if filt == "none":
        return True
    raise ValueError(filt)


def select(table, held, N, B, filt, mk, sig_i, k, rng=None):
    """Return (target list of sectors, n_cash_slots, ranked list)."""
    names = list(table.keys())
    if rng is not None:
        order = list(rng.permutation(names))
    else:
        order = sorted(names, key=lambda t: (-table[t][0], -table[t][1][12]))
    rank = {t: i + 1 for i, t in enumerate(order)}
    ok = {t: passes(filt, table[t][1], mk, sig_i, k) for t in names}
    kept = [t for t in held if t in table and ok[t] and rank[t] <= B]
    target = list(kept)
    for t in order:
        if len(target) >= N:
            break
        if ok[t] and t not in target:
            target.append(t)
    return target, N - len(target), order, ok


class SleeveResult:
    pass


def run_sleeve(mk, universe=SECT11, lookbacks=(3, 6, 12), N=3, B=4, filt="cash12", sched="last",
               cost=0.001, drift=False, mode="rotate", start=None, end=None, rng=None, keep_log=False):
    """
    mode: "rotate" (the engine), "ew" (equal weight over eligible universe), "random" (rng picks among passers).
    Returns SleeveResult with daily NAV (pd.Series), per-period info.
    """
    sig_i, exe_i = mk.schedule(sched)
    cols = list(universe) + [CASH]
    jcols = [mk.col[t] for t in cols]
    ncol = len(cols)
    w = np.zeros(ncol)            # weights at last exec, after drift to current
    held = []
    V = 1.0
    nav_idx, nav_val = [], []
    turn_total = 0.0
    trades = 0
    cash_slot_months = 0
    slot_months = 0
    log = []
    holdcount = {}
    first = True
    ks = range(len(sig_i))
    for k in ks:
        d_sig = mk.days[sig_i[k]]
        if start is not None and d_sig < start:
            continue
        if end is not None and d_sig >= end:
            break
        table = momentum_table(mk, sig_i, universe, lookbacks, k)
        if not table:
            continue
        e = exe_i[k]
        # value at exec open, drifting old weights from previous exec
        if not first:
            pass  # handled at the end of previous loop (w already drifted to this open)
        wn = np.zeros(ncol)
        if mode == "ew":
            names = list(table.keys())
            for t in names:
                wn[cols.index(t)] = 1.0 / len(names)
            target, ncash = names, 0
        elif mode == "ewf":   # equal weight over the eligible universe, failing sectors' shares in cash
            names = list(table.keys())
            target = [t for t in names if passes(filt, table[t][1], mk, sig_i, k)]
            for t in target:
                wn[cols.index(t)] = 1.0 / len(names)
            wn[-1] = 1.0 - len(target) / len(names)
            ncash = len(names) - len(target)
            trades += len([t for t in target if t not in held]) + len([t for t in held if t not in target])
        else:
            target, ncash, order, ok = select(table, held, N, (N if mode == "random" else B), filt, mk, sig_i, k,
                                              rng if mode == "random" else None)
            if drift and not first:
                kept = [t for t in target if t in held]
                new = [t for t in target if t not in held]
                old_ncash = int(round(prev_ncash))
                keep_cash = min(old_ncash, ncash)
                wk = {t: w[cols.index(t)] for t in kept}
                cash_keep_w = w[-1] * (keep_cash / old_ncash) if old_ncash > 0 else 0.0
                free = 1.0 - sum(wk.values()) - cash_keep_w
                n_new = len(new) + (ncash - keep_cash)
                for t, x in wk.items():
                    wn[cols.index(t)] = x
                wn[-1] = cash_keep_w
                if n_new > 0:
                    for t in new:
                        wn[cols.index(t)] = free / n_new
                    wn[-1] += free * (ncash - keep_cash) / n_new
                else:  # nothing new: renormalise (only rounding)
                    wn = wn / wn.sum()
            else:
                for t in target:
                    wn[cols.index(t)] = 1.0 / N
                wn[-1] = ncash / N
            prev_ncash = ncash
            trades += len([t for t in target if t not in held]) + len([t for t in held if t not in target])
            cash_slot_months += ncash
            slot_months += N
        for t in target:
            holdcount[t] = holdcount.get(t, 0) + 1
        tv = np.abs(wn - w).sum() if not first else np.abs(wn).sum()
        turn_total += tv
        V *= (1 - cost * tv)
        if keep_log:
            log.append((mk.days[e], list(target), ncash, V))
        held = list(target)
        w = wn
        first = False
        # path from this exec open to next exec open
        e_next = exe_i[k + 1] if k + 1 < len(exe_i) else len(mk.days)
        if end is not None:
            # stop the last period at 'end'
            pass
        seg_c = mk.co[e:e_next][:, jcols]
        base = mk.oo[e, jcols]
        with np.errstate(invalid="ignore", divide="ignore"):
            rel = seg_c / base
        rel = np.where(np.isfinite(rel), rel, 1.0)
        rel = np.where(w > 0, rel, 1.0)
        navs = V * (rel @ w)
        nav_idx.extend(range(e, e_next))
        nav_val.extend(navs.tolist())
        if e_next < len(mk.days):
            with np.errstate(invalid="ignore", divide="ignore"):
                fin = mk.oo[e_next, jcols] / base
            fin = np.where(np.isfinite(fin) & (w > 0), fin, 1.0)
            gross = fin @ w
            w = w * fin / gross
            V *= gross
    r = SleeveResult()
    r.nav = pd.Series(nav_val, index=mk.days[nav_idx])
    r.turnover = turn_total / 2
    r.trades = trades
    r.cash_frac = cash_slot_months / slot_months if slot_months else 0.0
    r.log = log
    r.holdcount = holdcount
    return r


# ----------------------------------------------------------------------------- metrics
def metrics(nav, cash_idx, start=None, end=None):
    s = nav
    if start is not None:
        s = s[s.index >= start]
    if end is not None:
        s = s[s.index < end]
    s = s / s.iloc[0]
    yrs = (s.index[-1] - s.index[0]).days / 365.25
    cagr = s.iloc[-1] ** (1 / yrs) - 1
    dr = s.pct_change().dropna()
    vol = dr.std() * np.sqrt(252)
    dd = (s / s.cummax() - 1)
    mdd = dd.min()
    me = s.resample("ME").last()
    mdd_m = (me / me.cummax() - 1).min()
    cm = cash_idx.reindex(me.index, method="ffill")
    mr = me.pct_change().dropna()
    cr = cm.pct_change().reindex(mr.index).fillna(0)
    ex = mr - cr
    sharpe = ex.mean() / ex.std() * np.sqrt(12) if ex.std() > 0 else np.nan
    dn = np.sqrt((np.minimum(ex, 0) ** 2).mean())
    sortino = ex.mean() / dn * np.sqrt(12) if dn > 0 else np.nan
    under = (me < me.cummax()).values
    longest, cur = 0, 0
    for u in under:
        cur = cur + 1 if u else 0
        longest = max(longest, cur)
    yr = s.resample("YE").last()
    yr = pd.concat([pd.Series([1.0], index=[s.index[0]]), yr]).pct_change().dropna()
    yr.index = yr.index.year
    yr = yr.groupby(level=0).last()
    return dict(cagr=cagr, vol=vol, mdd=mdd, mdd_m=mdd_m, mar=cagr / abs(mdd) if mdd < 0 else np.nan,
                mar_m=cagr / abs(mdd_m) if mdd_m < 0 else np.nan, sharpe=sharpe, sortino=sortino,
                ddmonths=longest, years=yr, monthly=mr, start=s.index[0], end=s.index[-1])


def bh_nav(mk, ticker, start_i, end_i=None):
    j = mk.col[ticker]
    end_i = end_i or len(mk.days)
    c = mk.co[start_i:end_i, j]
    return pd.Series(c / mk.oo[start_i, j], index=mk.days[start_i:end_i])


def mix_nav(mk, weights, sched, start_d, cost=0.001):
    """Monthly-rebalanced fixed mix; weights dict ticker->w (missing data -> that weight to CASH)."""
    sig_i, exe_i = mk.schedule(sched)
    tick = list(weights.keys()) + ([CASH] if CASH not in weights else [])
    jc = [mk.col[t] for t in tick]
    V, w = 1.0, None
    idx, val = [], []
    for k in range(len(exe_i)):
        e = exe_i[k]
        if mk.days[sig_i[k]] < start_d:
            continue
        wn = np.zeros(len(tick))
        for i, t in enumerate(tick):
            if t in weights:
                if np.isfinite(mk.oo[e, mk.col[t]]) and np.isfinite(mk.co[e, mk.col[t]]):
                    wn[i] += weights[t]
                else:
                    wn[tick.index(CASH)] += weights[t]
        tv = np.abs(wn - (w if w is not None else 0)).sum()
        V *= (1 - cost * tv)
        w = wn
        e_next = exe_i[k + 1] if k + 1 < len(exe_i) else len(mk.days)
        base = mk.oo[e, jc]
        with np.errstate(invalid="ignore", divide="ignore"):
            rel = mk.co[e:e_next][:, jc] / base
        rel = np.where(np.isfinite(rel) & (w > 0), rel, 1.0)
        idx.extend(range(e, e_next)); val.extend((V * (rel @ w)).tolist())
        if e_next < len(mk.days):
            with np.errstate(invalid="ignore", divide="ignore"):
                fin = mk.oo[e_next, jc] / base
            fin = np.where(np.isfinite(fin) & (w > 0), fin, 1.0)
            g = fin @ w
            w = w * fin / g
            V *= g
    return pd.Series(val, index=mk.days[idx])


def after_tax_cagr(nav, st_rate=0.35):
    """Crude: each calendar year's net gain taxed at st_rate (losses carried forward). Overstates tax a little."""
    yr = nav.resample("YE").last()
    yr = pd.concat([pd.Series([nav.iloc[0]], index=[nav.index[0]]), yr])
    rets = yr.pct_change().dropna().values
    V, carry = 1.0, 0.0
    for r in rets:
        g = V * r
        taxable = g + carry
        if taxable > 0:
            V += g - st_rate * taxable
            carry = 0.0
        else:
            V += g
            carry = taxable
    yrs = (nav.index[-1] - nav.index[0]).days / 365.25
    return V ** (1 / yrs) - 1


def bh_after_tax_cagr(nav, lt_rate=0.214, div_yield=0.017, div_rate=0.214):
    """Buy and hold: dividends taxed yearly (approx), gain taxed once at the end at the long-term rate."""
    yrs = (nav.index[-1] - nav.index[0]).days / 365.25
    g = nav.iloc[-1] / nav.iloc[0]
    drag = (1 - div_yield * div_rate) ** yrs
    end = g * drag
    end = end - lt_rate * max(end - 1, 0)
    return end ** (1 / yrs) - 1


# ----------------------------------------------------------------------------- full portfolio
def run_portfolio(mk, sleeve_nav, start_d, check="month", refill="ath", rebal="annual", cost=0.001,
                  sched="last", wts=(0.25, 0.15, 0.20, 0.40)):
    """Daily simulation. Buckets: SPYc, QQQc, GLD, WAR (cash), DEP (deployed SPY), SLV (sleeve)."""
    w_core, w_gld, w_war, w_slv = wts
    days = mk.days
    sig_i, exe_i = mk.schedule(sched)
    month_end_i = set(mk.schedule("last")[0].tolist())
    exec_set = {}
    for k, e in enumerate(exe_i):
        exec_set[e] = k
    i0 = next(e for k, e in enumerate(exe_i) if days[sig_i[k]] >= start_d)
    sl = sleeve_nav.reindex(days).ffill()
    sl_r = (sl / sl.shift(1)).values
    c = mk.co; o = mk.oo
    J = {t: mk.col[t] for t in ["SPY", "QQQ", "GLD", CASH]}
    b = {"SPYc": w_core / 2, "QQQc": w_core / 2, "GLD": w_gld, "WAR": w_war, "DEP": 0.0, "SLV": w_slv}
    tick = {"SPYc": "SPY", "QQQc": "QQQ", "GLD": "GLD", "WAR": CASH, "DEP": "SPY"}
    ath = np.nanmax(c[:i0 + 1, J["SPY"]])
    ep_active, ep_base, fired = False, None, [False, False, False]
    war_at_ath = b["WAR"]
    pending = []          # actions to do at next open
    navs = []
    costs_paid = 0.0
    tranche_log = []
    for i in range(i0, len(days)):
        # overnight move (prev close -> today open), trades at open, then intraday
        if i > i0:
            for k_, t in tick.items():
                j = J[t]
                r = o[i, j] / c[i - 1, j] if np.isfinite(o[i, j]) and np.isfinite(c[i - 1, j]) else 1.0
                b[k_] *= r
        tot = sum(b.values())
        # execute pending actions
        for act in pending:
            if act[0] == "tranche":
                amt = min(act[1], b["WAR"])
                b["WAR"] -= amt; b["DEP"] += amt; costs_paid += cost * 2 * amt; b["DEP"] -= cost * 2 * amt
            elif act[0] == "refill":
                need = max(w_war * tot - b["WAR"], 0)
                amt = min(need, b["DEP"])
                b["DEP"] -= amt; b["WAR"] += amt * (1 - 2 * cost); costs_paid += 2 * cost * amt
                b["SPYc"] += b["DEP"]; b["DEP"] = 0.0
            elif act[0] == "rebal":
                tot = sum(b.values())
                if ep_active and (fired[0] or fired[1] or fired[2]):
                    rest = tot - b["WAR"] - b["DEP"]
                    s_ = w_core + w_gld + w_slv
                    tgt = {"SPYc": rest * w_core / 2 / s_, "QQQc": rest * w_core / 2 / s_, "GLD": rest * w_gld / s_,
                           "SLV": rest * w_slv / s_, "WAR": b["WAR"], "DEP": b["DEP"]}
                else:
                    tgt = {"SPYc": tot * w_core / 2, "QQQc": tot * w_core / 2, "GLD": tot * w_gld,
                           "WAR": tot * w_war, "DEP": 0.0, "SLV": tot * w_slv}
                # SPYc and DEP are both SPY: net them
                traded = sum(abs(tgt[k_] - b[k_]) for k_ in ["QQQc", "GLD", "WAR", "SLV"])
                traded += abs((tgt["SPYc"] + tgt["DEP"]) - (b["SPYc"] + b["DEP"]))
                b = tgt
                b["SPYc"] -= cost * traded; costs_paid += cost * traded
        pending = []
        # intraday open -> close
        for k_, t in tick.items():
            j = J[t]
            r = c[i, j] / o[i, j] if np.isfinite(o[i, j]) and np.isfinite(c[i, j]) else 1.0
            b[k_] *= r
        if i > i0 and np.isfinite(sl_r[i]):
            b["SLV"] *= sl_r[i]
        tot = sum(b.values())
        navs.append(tot)
        # SPY drawdown state at close
        spy = c[i, J["SPY"]]
        new_ath = spy > ath
        if new_ath:
            ath = spy
            if ep_active:
                ep_active = False
                if refill == "ath":
                    pending.append(("refill",))
                fired = [False, False, False]
            war_at_ath = b["WAR"]
        dd = spy / ath - 1
        if not ep_active and dd < 0:
            ep_active = True
            ep_base = war_at_ath
            fired = [False, False, False]
        is_check = (check == "day") or (i in month_end_i)
        if is_check and ep_active:
            levels = [(-0.10, 0.30), (-0.20, 0.40), (-0.30, None)]
            for n, (lv, frac) in enumerate(levels):
                if dd <= lv and not fired[n]:
                    fired[n] = True
                    amt = ep_base * frac if frac is not None else 1e18
                    pending.append(("tranche", amt))
                    tranche_log.append((days[i].date(), n + 1, round(dd, 3)))
        # rebalance schedule: on exec days of July (annual) / Jan,Apr,Jul,Oct (quarterly)
        if i + 1 < len(days) and (i + 1) in exec_set and rebal != "never":
            m = days[i + 1].month
            if (rebal == "annual" and m == 7) or (rebal == "quarterly" and m in (1, 4, 7, 10)):
                pending.append(("rebal",))
    nav = pd.Series(navs, index=days[i0:])
    return nav, tranche_log, costs_paid
