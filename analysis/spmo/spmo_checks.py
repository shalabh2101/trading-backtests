"""SPMO vs SPY checks from results/spmo-vs-s12-prereg.md. Usage: python3 spmo_checks.py ALM_DATA_DIR [END]"""
import sys, numpy as np, pandas as pd
D = sys.argv[1]; END = sys.argv[2] if len(sys.argv) > 2 else "2026-12-24"; LT = .214
def px(t):
    a = pd.read_csv(f"{D}/prices/{t}.csv", parse_dates=["date"]).set_index("date"); a = a[~a.index.duplicated()].loc[:END]
    return a.adj_close.pct_change().fillna(0), (a.dividend / a.close.shift(1)).fillna(0)
def held(r, y, cost=0.0005):
    """bought once, dividends taxed when paid, the rest taxed at the end"""
    v = b = 1 - cost; b = 1.0
    for x, d in zip(r, y):
        c = v * d; v = v * (1 + x) - c * LT; b += c * (1 - LT)
    v *= 1 - cost; return v - LT * (v - b)
def cagr(v, n): return (v ** (365.25 / n) - 1) * 100
def dd(r): e = np.r_[1, np.cumprod(1 + np.asarray(r))]; return (e / np.maximum.accumulate(e) - 1).min() * 100
S, Sy = px("SPY"); out = {}
def pair(F, Fy, a, z):
    i = F.loc[a:z].index.intersection(S.index); n = (i[-1] - i[0]).days
    return cagr(held(F[i][1:], Fy[i][1:]), n), cagr(held(S[i][1:], Sy[i][1:]), n), i, n
if __name__ == "__main__":
    for t in ("SPMO", "MTUM"):
        F, Fy = px(t); a, s, i, n = pair(F, Fy, None, None); i = i[1:]
        print(f"\n== {t} {i[0].date()}..{i[-1].date()} after tax {a:.2f} vs SPY {s:.2f}; pre-tax {cagr(np.prod(1+F[i]),n):.2f} vs {cagr(np.prod(1+S[i]),n):.2f}; DD {dd(F[i]):.1f} vs {dd(S[i]):.1f}")
        mid = i[len(i)//2]
        for x, z in ((None, mid), (mid, None)): p = pair(F, Fy, x, z); print(f"  half {p[2][0].date()}..{p[2][-1].date()} after tax {p[0]:.2f} vs {p[1]:.2f} = {p[0]-p[1]:+.2f}")
        Y = pd.DataFrame(dict(f=F[i], s=S[i])); Y = ((1 + Y).groupby(i.year).prod() - 1) * 100; Y["d"] = Y.f - Y.s
        print(Y.round(1).T.to_string()); L = (np.log1p(Y.f/100) - np.log1p(Y.s/100)) * 100
        print(f"  ahead {(Y.d>0).sum()} of {len(Y)} years; mean lead {L.mean():+.2f}; without best 1/2/3: " + " ".join(f"{L.drop(L.nlargest(k).index).mean():+.2f}" for k in (1, 2, 3)) + "; best " + ",".join(map(str, L.nlargest(3).index)))
        m = (1 + pd.DataFrame(dict(f=F[i], s=S[i]))).groupby(i.to_period("M")).prod() - 1; x = np.log1p(m.f) - np.log1p(m.s); b = np.cov(m.f, m.s)[0, 1] / m.s.var()
        rs = np.random.default_rng(0); bl = [np.concatenate([x.values[(k + np.arange(12)) % len(x)] for k in rs.integers(0, len(x), len(x)//12 + 1)])[:len(x)].mean() * 1200 for _ in range(4000)]
        print(f"  lead {x.mean()*1200:+.2f}/yr, 95% range {np.percentile(bl,2.5):+.2f} to {np.percentile(bl,97.5):+.2f} (12-month blocks); beta {b:.2f}")
        first = pd.Series(i, i).groupby(i.to_period("M")).first()
        for yrs in (1, 3, 5, 0):
            g = []
            for q in first:
                z = i[-1] if not yrs else q + pd.DateOffset(years=yrs)
                if z > i[-1] or (i[-1] - q).days < 365: continue
                p = pair(F, Fy, q, z); g.append(p[0] - p[1])
            g = np.array(g); print(f"  start any month, hold {yrs or 'to end'}: ahead after tax {np.mean(g>0)*100:.0f}% of {len(g)}, median {np.median(g):+.2f}, worst {g.min():+.2f}, best {g.max():+.2f}")
        for a0, z0, nme in (("2020-02-19", "2020-03-23", "2020 crash"), ("2022-01-03", "2022-10-12", "2022 bear")):
            print(f"  {nme}: {(np.prod(1+F.loc[a0:z0][1:])-1)*100:.1f} vs {(np.prod(1+S.loc[a0:z0][1:])-1)*100:.1f}")
