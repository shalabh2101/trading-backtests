"""Candidate 2 free screen: is the S&P 500 likelier to be up N (default 10) trading days after RSI(14) < 35? Usage: DATA_DIR"""
import sys, numpy as np, pandas as pd
from common import px
D = sys.argv[1]; c = px(D, "^GSPC").close.loc["1950":]; idx = c.index; x = c.values; H = int(sys.argv[2]) if len(sys.argv) > 2 else 10
d = np.diff(x, prepend=x[0]); up, dn = np.maximum(d, 0), np.maximum(-d, 0); au = up[1:15].mean(); ad = dn[1:15].mean(); rsi = np.full(len(x), np.nan)
for i in range(15, len(x)):
    au, ad = (au*13 + up[i]) / 14, (ad*13 + dn[i]) / 14; rsi[i] = 100 - 100 / (1 + au / ad) if ad else 100
f = np.full(len(x), np.nan); f[:-H] = x[H:] / x[:-H] - 1; f1 = np.full(len(x), np.nan); f1[:-H-1] = x[H+1:] / x[1:-H] - 1
wk = np.full(len(x), np.nan); wk[5:] = x[5:] / x[:-5] - 1
def oneatatime(m):
    out, last = [], -99
    for i in np.where(m)[0]:
        if i - last >= H: out.append(i); last = i
    return np.array(out, int)
rng = np.random.default_rng(1)
def rep(nm, mask, per, F=f):
    ok = ~np.isnan(F) & per; b = F[ok]; base = (b > 0).mean(); a = F[mask & ok]; o = oneatatime(mask & ok); z = F[o]
    if len(z) < 5: return
    se = np.sqrt(base * (1 - base) / len(z)); p = (z > 0).mean()
    print(f"{nm:34s} base {base*100:5.1f}%  every day n={len(a):4d} up {100*(a>0).mean():5.1f}%  one at a time n={len(z):3d} up {100*p:5.1f}% (diff {100*(p-base):+5.1f} +/- {196*se:4.1f})  mean {100*z.mean():+.2f}% vs {100*b.mean():+.2f}%  worst {100*z.min():.1f}%")
Y = idx.year.values; P = {"1951-2026": Y >= 1951, "1951-1988": (Y >= 1951) & (Y <= 1988), "1989-2026": Y >= 1989, "2012-2026": Y >= 2012, "2021-2026": Y >= 2021}
print("PRIMARY RSI14 < 35, close to close, 10 trading days")
for k, p in P.items(): rep(k, rsi < 35, p)
print("one day late"); [rep(k, rsi < 35, p, f1) for k, p in P.items()]
print("neighbours")
for t in (25, 30, 40, 45): [rep(f"RSI<{t} {k}", rsi < t, P[k]) for k in ("1951-1988", "1989-2026", "2012-2026")]
print("opposite control"); [rep(f"RSI>65 {k}", rsi > 65, P[k]) for k in ("1951-1988", "1989-2026", "2012-2026")]
s13 = np.zeros(len(x), bool); wkday = idx.isocalendar().week.values; s13[:-1] = (wkday[:-1] != wkday[1:]) & (wk[:-1] < -.02)
print("S13 trigger"); [rep(k, s13, P[k]) for k in P]
m = rsi < 35; print("overlap: share of RSI<35 days within 5 days of an S13 trigger since 2012:", round(np.mean([s13[max(0,i-5):i+1].any() for i in np.where(m & P['2012-2026'])[0]]), 2))
rep("RSI<35 but no S13 trigger, 2012-26", m & ~pd.Series(s13).rolling(6, min_periods=1).max().astype(bool).values, P["2012-2026"]); rep("same, 1951-2026", m & ~pd.Series(s13).rolling(6, min_periods=1).max().astype(bool).values, P["1951-2026"])
