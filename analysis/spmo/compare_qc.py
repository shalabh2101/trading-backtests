"""Read the QuantConnect log of quantconnect/spmo_vs_s12_qc.py and compare every account with SPMO and SPY on its own dates.
Usage: python3 compare_qc.py ALM_DATA_DIR QC_LOG.txt [QC_LOG_2.txt]"""
import sys, re, os, numpy as np, pandas as pd
sys.argv, logs = [sys.argv[0], sys.argv[1]], sys.argv[2:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmo_checks as K
F, Fy = K.px("SPMO"); S, Sy = K.S, K.Sy
mon = lambda r, a, z: (1 + r.loc[a:z]).groupby(r.loc[a:z].index.to_period("M")).prod() - 1
def lead(x, y, name):
    """x, y monthly returns"""
    i = x.index.intersection(y.index); x, y = x[i], y[i]; e = np.log1p(x) - np.log1p(y); h = len(i) // 2
    Y = (np.log1p(pd.DataFrame(dict(x=x, y=y))).groupby(i.year).sum()); d = (Y.x - Y.y) * 100
    ann = lambda r: (np.prod(1 + r) ** (12 / len(r)) - 1) * 100
    rs = np.random.default_rng(0); v = e.values; bl = [np.concatenate([v[(k + np.arange(12)) % len(v)] for k in rs.integers(0, len(v), len(v)//12 + 1)])[:len(v)].mean() * 1200 for _ in range(3000)]
    print(f"  {name}: {i[0]}..{i[-1]} {ann(x):.1f} vs {ann(y):.1f}; halves {ann(x[:h])-ann(y[:h]):+.1f} / {ann(x[h:])-ann(y[h:]):+.1f}; lead {v.mean()*1200:+.1f}/yr (95% {np.percentile(bl,2.5):+.1f} to {np.percentile(bl,97.5):+.1f}); ahead {(d>0).sum()}/{len(d)} yrs; without best 3 {d.drop(d.nlargest(3).index).mean():+.1f} ({','.join(map(str,d.nlargest(3).index))}); corr {np.corrcoef(x,y)[0,1]:.2f}")
    return Y
for f in logs:
    T = open(f).read(); end = pd.Timestamp(re.search(r"last close (\S+)", T)[1]); print("\n=====", f, "to", end.date())
    for m in re.finditer(r"BOOK (.+?) first (\S+) v (\S+) net (\S+) DD (\S+) trades (\d+) win (\d+) tax (\S+)", T):
        a = pd.Timestamp(m[2]); n = (end - a).days; g, net = K.cagr(float(m[3]), n), K.cagr(float(m[4]), n); isnet = "|net|" in m[1]
        cmpr = lambda r, y: (K.cagr(K.held(r.loc[a:end][1:], y.loc[a:end][1:]), n) if isnet else K.cagr(np.prod(1 + r.loc[a:end][1:]), n))
        sp = f"SPMO {cmpr(F, Fy):6.2f}" if a >= F.index[0] else "SPMO    -  "
        r = S.loc[a:end][1:]
        print(f"{m[1]:28s} {a.date()} {'after tax' if isnet else 'pre-tax  '} {net if isnet else g:6.2f} | {sp} | SPY {cmpr(S, Sy):6.2f} | DD {m[5]} vs SPY {K.dd(r):.1f} | {m[6]} trades, {int(m[7])/max(int(m[6]),1)*100:.0f}% won")
    M = {}
    for m in re.finditer(r"MONTHLY (.+?) from (\S+) ([\d. e+]+)", T):
        v = np.array([float(x) for x in m[3].split()]); i = pd.period_range(m[2], periods=len(v), freq="M"); M[m[1]] = pd.Series(v[1:] / v[:-1] - 1, i[1:])
    sm, fm = mon(S, "1998-12", end), mon(F, "2015-11", end)
    for k, x in M.items():
        print("\n", k); lead(x, sm, "vs SPY"); Y = lead(x, fm, "vs SPMO") if x.index[-1] > fm.index[0] else None
        if "CLONE" in k:
            for a, z in (("1999-02", "2015-10"), ("2000-01", "2015-10"), ("2010-02", "2015-10")):
                if x.index[0] <= pd.Period(a):
                    q = x.loc[a:z]; s = sm.loc[a:z]; lead(q, s, "vs SPY before launch"); d = (1 + .018 / 12) ; y = np.full(len(q), .018 / 12)
                    print(f"     after tax {((K.held(q, y))**(12/len(q))-1)*100:.2f} vs {((K.held(s, y))**(12/len(q))-1)*100:.2f}; DD (monthly) {K.dd(q):.1f} vs {K.dd(s):.1f}")
    ks = {k: M[k] for k in M}; T2 = pd.DataFrame({k: ((1 + x).groupby(x.index.year).prod() - 1) * 100 for k, x in ks.items()})
    T2["SPMO"] = ((1 + fm).groupby(fm.index.year).prod() - 1) * 100; T2["SPY"] = ((1 + sm).groupby(sm.index.year).prod() - 1) * 100; print(T2.round(1).to_string())
