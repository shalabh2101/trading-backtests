"""RateTQ replication (Reddit r/TQQQ post, Dec 2026). Daily engine.
Signals after the close on QQQ split-adjusted closes; switch at next open.
Holds TQQQ (or simulated 3x before 2010-02-11, or QQQ with --asset qqq) or T-bills
(BIL from 2007-05-30, SGOV from 2020-06-02, DTB3 before BIL).
Data: alm0421/alm0421 data/prices/*.csv (raw OHLC + adj_close), DTB3, ff spread CSV."""
import pandas as pd, numpy as np

def load_px(D, t):
    a = pd.read_csv(f"{D}/alm_{t}.csv", parse_dates=["date"]).set_index("date")
    f = a.adj_close / a.close
    return pd.DataFrame({"o": a.open * f, "c": a.adj_close, "raw": a.close})

def build(D, ff_csv, gate_open_after=None):
    q = load_px(D, "QQQ"); t = load_px(D, "TQQQ"); b = load_px(D, "BIL"); s = load_px(D, "SGOV")
    idx = q.index
    rf = pd.read_csv(f"{D}/DTB3.csv", na_values=".")
    rf = rf.set_index(pd.to_datetime(rf.iloc[:, 0])).iloc[:, 1].astype(float).reindex(idx).ffill().bfill() / 100
    rfd = rf / 252
    ff = pd.read_csv(ff_csv, parse_dates=["date"]).set_index("date").spread.reindex(idx)
    df = pd.DataFrame({"qo": q.o, "qc": q.c, "qraw": q.raw, "rfd": rfd, "spread": ff})
    # simulated 3x before TQQQ: daily 3x QQQ TR minus financing on 2 units and 2%/yr
    qr = q.c.pct_change(); qon = q.o / q.c.shift(1) - 1; qid = q.c / q.o - 1
    cost = (2 * rfd + 0.02 / 252)
    sim_c = (1 + 3 * qr - cost).fillna(1).cumprod()
    # intraday split: overnight leg 3x overnight, intraday leg 3x intraday, cost on close
    sim_o = sim_c.shift(1) * (1 + 3 * qon)
    tc = t.c.reindex(idx); to = t.o.reindex(idx)
    first = t.index[0]
    k = tc.loc[first] / sim_c.loc[first]
    lev_c = sim_c * k; lev_o = sim_o * k
    lev_c[idx >= first] = tc[idx >= first]; lev_o[idx >= first] = to[idx >= first]
    df["lo"], df["lc"] = lev_o, lev_c
    # cash: DTB3 accrual, then BIL, then SGOV (from 2020-06-02)
    cash = (1 + rfd).cumprod()
    for etf, start in ((b, pd.Timestamp("2007-05-30")), (s, pd.Timestamp("2020-06-02"))):
        ec = etf.c.reindex(idx); eo = etf.o.reindex(idx)
        m = idx >= start
        kk = cash[m].iloc[0] / ec[m].iloc[0]
        cash = cash.copy(); cash[m] = ec[m] * kk
    cash_o = cash.copy()
    df["co"], df["cc"] = cash_o, cash  # T-bill ETFs barely move intraday; use close as open
    df["gate_open_after"] = gate_open_after
    return df

def signals(df, p):
    """p: dict of params. Returns daily target (1 = levered asset, 0 = cash) decided at close."""
    c = df.qraw
    r = c.pct_change()
    sd = r.shift(1).rolling(p.get("vol_n", 63)).std(ddof=1)
    s10 = c.rolling(p.get("fast", 10)).mean(); s20 = c.rolling(p.get("slow", 20)).mean()
    r5 = c / c.shift(5) - 1
    hi, lo, nd = p.get("hi", 0.50), p.get("lo", 0.25), p.get("ndays", 5)
    use_gate, use_drop4, use_3sd = p.get("gate", True), p.get("drop4", True), p.get("sd3", True)
    sp = df.spread.values
    gate_cut = p.get("gate_open_after")
    allow, nh, nl = True, 0, 0
    out = np.zeros(len(df)); state = 0
    dates = df.index
    for i in range(len(df)):
        x = sp[i]
        if gate_cut is not None and dates[i] > gate_cut:
            allow = True
        elif np.isnan(x):
            nh = nl = 0
        else:
            nh = nh + 1 if x >= hi else 0
            nl = nl + 1 if x <= lo else 0
            if nh >= nd: allow = False
            if nl >= nd: allow = True
        a = allow if use_gate else True
        if np.isnan(sd.iloc[i]) or np.isnan(s20.iloc[i]):
            out[i] = state; continue
        sd3 = use_3sd and r.iloc[i] <= -p.get("vm", 3) * sd.iloc[i]
        d4 = use_drop4 and r.iloc[i] <= p.get("d4", -0.04)
        trend_up = s10.iloc[i] > s20.iloc[i]
        if state == 1:
            if ((not a) and not trend_up) or d4 or sd3: state = 0
            if p.get("trend_always", False) and not trend_up: state = 0
        else:
            if a and trend_up and not sd3 and r5.iloc[i] > p.get("r5", -0.035): state = 1
        out[i] = state
    return pd.Series(out, index=df.index)

def run(df, sig, start, end, asset="lev", fee=0.001, delay=1):
    d = df.loc[start:end]
    sg = sig.loc[start:end]
    if asset == "lev": ao, ac = d.lo, d.lc
    else: ao, ac = d.qo, d.qc
    co, cc = d.co, d.cc
    pos = 0; v = 1.0; vals = []; trades = []
    tgt_prev = sg.shift(delay).fillna(0).values  # decided at close of i-delay, executed at open of i
    for i in range(len(d)):
        if i == 0:
            pos = 0; vals.append(v); continue
        tgt = tgt_prev[i]
        # overnight leg in current pos
        if pos == 1: v *= ao.iloc[i] / ac.iloc[i - 1]
        else: v *= co.iloc[i] / cc.iloc[i - 1]
        if tgt != pos:
            v *= (1 - fee); pos = int(tgt); trades.append((d.index[i], pos))
        if pos == 1: v *= ac.iloc[i] / ao.iloc[i]
        else: v *= cc.iloc[i] / co.iloc[i]
        vals.append(v)
    eq = pd.Series(vals, index=d.index)
    return eq, trades

def stats(eq):
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    cagr = (eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1
    dd = (eq / eq.cummax() - 1).min()
    return cagr, dd

def bh(df, start, end, col="lc"):
    d = df.loc[start:end, col]
    return d / d.iloc[0]
