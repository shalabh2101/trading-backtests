"""Candidate 1: SPY core plus extra exposure on oversold days (IBS). Usage: python3 c1_ibs_tilt.py DATA_DIR"""
import sys, numpy as np, pandas as pd
from multiprocessing import Pool
from common import *
D = sys.argv[1]
spy = px(D, "SPY"); r, on, dy = tr(spy); idx = spy.index; rf = rf_daily(D, idx)
ibs = ((spy.close - spy.low) / (spy.high - spy.low).replace(0, np.nan)).fillna(0.5).values
# 3x fund: calibrated synthetic, real UPRO once it exists
drag = 2 * (rf + 0.005 / 252) + (0.0095 + 0.03) / 252
u3, u3on, u3dy = 3 * r - drag, 3 * on, (1 + 3 * r - drag) / (1 + 3 * on) - 1
up = px(D, "UPRO"); a, b, c = tr(up); m = up.index[1:]
chk = (np.prod(1 + u3.loc[m]) ** (252 / len(m)), np.prod(1 + a.loc[m]) ** (252 / len(m)))
for s, t in ((u3, a), (u3on, b), (u3dy, c)): s.loc[m] = t.loc[m]
A = {"SPY": tuple(x.values for x in (r, on, dy)), "UPRO": tuple(x.values for x in (u3, u3on, u3dy))}
RF = rf.values; N = len(idx); YR = idx.year.values; DAYS = [d.date() for d in idx]

def signal(lo, hi):
    w, s = np.zeros(N), 0
    for i in range(N):
        if ibs[i] < lo: s = 1
        elif ibs[i] > hi: s = 0
        w[i] = s
    return w

def run(core, extra, asset, w, fill="close", i0=0, i1=None, margin=False, tax=True, cost3=.001):
    """core share in SPY; `extra` share of the portfolio goes to `asset` x w. Rebalanced to core each January."""
    i1 = N - 1 if i1 is None else i1
    X = ("CORE", "X"); src = {"CORE": A["SPY"], "X": A[asset]}
    ac = Acct(X, {"CORE": .0005, "X": .0005 if asset == "SPY" else cost3}, tax)
    ac.to("CORE", core * 1.0, DAYS[i0]); prev = 0.0; eq = [1.0]
    def trade(t, day):
        nonlocal prev
        if t != prev:
            v = ac.value(); d = extra * v * t
            if not margin: d = min(d, ac.cash + ac.u["X"] * ac.nav["X"])
            ac.to("X", max(d, 0) * (1 if margin or t < 1 else .999), day); prev = t
    if fill == "close": trade(w[i0], DAYS[i0])
    for i in range(i0 + 1, i1 + 1):
        ac.accrue(RF[i])
        if fill == "open":
            for k in X: ac.nav[k] *= 1 + src[k][1][i]
            trade(w[i - 1], DAYS[i])
            for k in X: ac.nav[k] *= 1 + src[k][2][i]
        else:
            for k in X: ac.nav[k] *= 1 + src[k][0][i]
            trade(w[i] if fill == "close" else w[i - 1], DAYS[i])
        if i < i1 and YR[i + 1] != YR[i]:
            ac.year_end(); v = ac.value(); ac.to("CORE", core * v, DAYS[i])
            if prev: 
                p, prev = prev, -1; trade(p, DAYS[i])
        eq.append(ac.value())
    e = pd.Series(eq, index=idx[i0:i1 + 1]); y = (idx[i1] - idx[i0]).days / 365.25
    fin = ac.liquidate(DAYS[i1])
    return e, fin ** (1 / y) - 1, ac.n / y

def bench(i0=0, i1=None): return run(1.0, 0.0, "SPY", np.zeros(N), i0=i0, i1=i1)

def line(name, *a, **k):
    pre, _, n = run(*a, tax=False, **k); _, at, _ = run(*a, **k); s = stats(pre)
    print(f"{name:46s} CAGR {s['cagr']*100:5.2f}  afterTax {at*100:5.2f}  DD {s['dd']*100:6.1f}  Sharpe {s['sharpe']:.2f}  trades/yr {n:5.1f}", flush=True)
    return pre, at

W = signal(.2, .8)
def shuf(k):
    w = np.roll(W, k); return run(.8, .2, "UPRO", w)[1]

if __name__ == "__main__":
    f = W.mean(); half = N // 2
    print(f"data {idx[0].date()}..{idx[-1].date()}  synthetic UPRO vs real CAGR {chk[0]-1:.3f} {chk[1]-1:.3f}  time in signal {f:.3f}")
    # event study: next-period returns when in signal
    nx, nxo = pd.Series(r.values[1:]), pd.Series(dy.values[1:]); s = W[:-1] == 1
    for nm, z in (("close-to-close", nx), ("overnight", pd.Series(on.values[1:])), ("open-to-close", nxo)):
        for h, sl in (("all", slice(0, None)), ("H1", slice(0, half)), ("H2", slice(half, None))):
            zz, ss = z.values[sl], s[sl]; a_, b_ = zz[ss], zz[~ss]
            print(f"  next {nm:15s} {h:3s} in {a_.mean()*1e4:6.1f}bp  out {b_.mean()*1e4:6.1f}bp  diff {1e4*(a_.mean()-b_.mean()):5.1f} +/- {1.96e4*np.sqrt(a_.var()/len(a_)+b_.var()/len(b_)):4.1f}")
    for lab, i0, i1 in (("FULL", 0, N - 1), ("H1 " + str(idx[half].date()), 0, half), ("H2", half, N - 1), ("2010 on", int(np.searchsorted(idx, pd.Timestamp("2010-01-04"))), N - 1)):
        print("==", lab); k = dict(i0=i0, i1=i1)
        line("SPY hold", 1.0, 0.0, "SPY", np.zeros(N), **k)
        cf = np.full(N, W[i0:i1 + 1].mean())
        for core, ex, asset, mg in ((.8, .2, "UPRO", False), (.9, .1, "UPRO", False), (.8, .2, "SPY", False), (1.0, .5, "SPY", True)):
            nm = f"{int(core*100)}/{int(ex*100)} {asset}{' margin' if mg else ''}"
            for fl in ("close", "open", "close1"): line(f"{nm} IBS fill={fl}", core, ex, asset, W, fill=fl, margin=mg, **k)
            line(f"{nm} CONSTANT same avg", core, ex, asset, cf, margin=mg, **k)
    print("== thresholds, 80/20 UPRO, full, same close")
    for lo, hi in ((.1, .7), (.2, .8), (.3, .9)): line(f"IBS {lo}/{hi}", .8, .2, "UPRO", signal(lo, hi))
    p, _ = run(.8, .2, "UPRO", W, tax=False)[:2]; po = run(.8, .2, "UPRO", W, fill="open", tax=False)[0]
    c, _ = run(.8, .2, "UPRO", np.full(N, f), tax=False)[:2]; b = bench()[0]; b = run(1., 0., "SPY", np.zeros(N), tax=False)[0]
    yr = lambda e: e.groupby(e.index.year).last().pipe(lambda x: x / x.shift(1).fillna(1.0) - 1)
    T = pd.DataFrame(dict(ibs=yr(p), ibs_open=yr(po), const=yr(c), spy=yr(b))) * 100; print(T.round(1).to_string())
    for col in ("ibs", "ibs_open"):
        x = T[col] - T.const; keep = x.drop(x.nlargest(3).index); print(col, "excess vs constant: mean", x.mean().round(2), "without best 3", keep.mean().round(2), "years ahead", (x > 0).mean().round(2))
    with Pool(4) as P: S = np.array(P.map(shuf, np.random.default_rng(1).integers(50, N - 50, 500), chunksize=25))
    me = run(.8, .2, "UPRO", W)[1]; mo = run(.8, .2, "UPRO", W, fill="open")[1]
    print(f"shifted-pattern after-tax: median {np.median(S)*100:.2f} 5-95% {np.percentile(S,5)*100:.2f}..{np.percentile(S,95)*100:.2f}; signal same close {me*100:.2f} pct {np.mean(S<me):.3f}; next open {mo*100:.2f} pct {np.mean(S<mo):.3f}")
