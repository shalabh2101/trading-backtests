"""Candidate 3: 90% SPY + 10% SVXY sleeve only while VIX < VIX3M. Usage: DATA_DIR"""
import sys, numpy as np, pandas as pd
from common import *
D = sys.argv[1]; s = px(D, "SVXY"); idx = s.index; r = tr(px(D, "SPY"))[0].reindex(idx).fillna(0).values; v = s.adj_close.pct_change().fillna(0).copy()
v[v.index < "2018-02-28"] *= 0.5; v = v.values; rf = rf_daily(D, idx).values
q = (px(D, "^VIX").close / px(D, "^VIX3M").close).reindex(idx).ffill().values; N = len(idx); YR = idx.year.values; DAY = [d.date() for d in idx]
def run(sl, w, off="CASH", tax=True, i0=0, i1=None, core_only=False):
    i1 = N - 1 if i1 is None else i1; ac = Acct(("CORE", "V", "S2"), {"CORE": .0005, "V": .001, "S2": .0005}, tax); ac.to("CORE", 1 - sl, DAY[i0]); prev = None; eq = [1.]
    def trade(t, d):
        nonlocal prev
        if t == prev: return
        val = ac.value()
        if t: ac.to("S2", 0, d); ac.to("V", min(sl * val, ac.cash + ac.u["V"]*ac.nav["V"]) * .998, d)
        else: ac.to("V", 0, d); (off == "SPY") and ac.to("S2", max(min(sl * val, ac.cash) * .998, 0), d)
        prev = t
    trade(w[i0], DAY[i0])
    for i in range(i0 + 1, i1 + 1):
        ac.accrue(rf[i]); ac.nav["CORE"] *= 1 + r[i]; ac.nav["S2"] *= 1 + r[i]; ac.nav["V"] *= 1 + v[i]; trade(w[i], DAY[i])
        if i < i1 and YR[i+1] != YR[i]:
            ac.year_end()
            if sl: ac.to("CORE", (1 - sl) * ac.value(), DAY[i]); p, prev = prev, None; trade(p, DAY[i])
        eq.append(ac.value())
    e = pd.Series(eq, index=idx[i0:i1+1]); y = (idx[i1] - idx[i0]).days / 365.25; return e, ac.liquidate(DAY[i1]) ** (1 / y) - 1, ac.n / y
ONE, Z = np.ones(N, int), np.zeros(N, int); sig = (q < 1).astype(int); lag = lambda w: np.r_[0, w[:-1]]
def line(nm, *a, **k):
    e, _, n = run(*a, tax=False, **k); at = run(*a, **k)[1]; st = stats(e); print(f"{nm:38s} CAGR {st['cagr']*100:5.2f} afterTax {at*100:5.2f} DD {st['dd']*100:6.1f} Sharpe {st['sharpe']:.2f} trades/yr {n:4.1f}")
    return e
print(idx[0].date(), idx[-1].date(), "signal on", sig.mean().round(3), "2018-02-02..06 half-strength", (np.prod(1 + v[(idx >= '2018-02-05') & (idx <= '2018-02-06')]) - 1).round(3), "signal those closes", q[(idx >= '2018-02-01') & (idx <= '2018-02-07')].round(3))
h = N // 2
for lab, a, b in (("FULL", 0, N-1), ("H1", 0, h), ("H2 from " + str(idx[h].date()), h, N-1), ("after Feb 2018 redesign", int(np.searchsorted(idx, pd.Timestamp("2018-03-01"))), N-1)):
    print("==", lab); k = dict(i0=a, i1=b); line("SPY", 0., Z, **k); line("PRIMARY 10% VIX<VIX3M", .1, sig, **k); line("10% off=SPY", .1, sig, "SPY", **k); line("10% always SVXY", .1, ONE, **k); line("10% opposite", .1, 1 - sig, **k); line("10% T-bills only", .1, Z, **k)
    if lab == "FULL":
        line("5%", .05, sig, **k); line("20%", .2, sig, **k); line("10% next close", .1, lag(sig), **k); line("10% ratio<0.95", .1, (q < .95).astype(int), **k); line("10% ratio<0.90", .1, (q < .90).astype(int), **k)
        e = line("sleeve alone 100%", 1.0, sig, **k); line("SVXY alone always", 1.0, ONE, **k)
p = run(.1, sig, tax=False)[0]; b = run(0., Z, tax=False)[0]; y = lambda e: e.groupby(e.index.year).last().pipe(lambda x: x / x.shift(1).fillna(1.) - 1) * 100
print(pd.DataFrame(dict(sleeve=y(p), spy=y(b), alone=y(e))).round(1).to_string())
