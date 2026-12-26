"""S&P's published returns to 30 Jun 2026 (Momentum: A Practitioner's Guide, Exhibit 2; back-tested before Nov 2014) split into separate periods, next to the rebuild."""
import re, numpy as np, pandas as pd
n = [31.25, 25, 20, 15, 10, 5, 3]; mo = [14.07, 12.39, 14.13, 18.16, 21.56, 23.79, 43.79]; sp = [11.08, 9.55, 11.39, 14.36, 15.51, 13.41, 20.61]
def clone(f, s):
    v = re.search(r"MONTHLY CLONE\|gross from (\S+) ([\d. ]+)", open(f"results/spmo/{f}").read()); x = [float(a) for a in v[2].split()]; return pd.Series(x, pd.period_range(v[1], periods=len(x), freq="M"))
C = {"500 largest": clone("qc_top500.txt", 0), "S&P members": clone("qc_spy.txt", 0)}
end = pd.Period("2026-06"); g = lambda r, y: (1 + r / 100) ** y
def row(i, j):
    y = n[i] - (n[j] if j is not None else 0); h = lambda a: ((g(a[i], n[i]) / (g(a[j], n[j]) if j is not None else 1)) ** (1 / y) - 1) * 100
    a, b = end - round(n[i] * 12), end - (round(n[j] * 12) if j is not None else 0)
    c = " ".join(f"{k} {((s[b]/s[a])**(1/y)-1)*100:.1f}" for k, s in C.items() if a in s.index); print(f"{a}..{b}: S&P Momentum {h(mo):.1f} vs S&P 500 {h(sp):.1f} ({h(mo)-h(sp):+.1f}) | rebuild: {c}")
for i in range(5): row(i, i + 1)
row(5, None); print("longer:"); row(1, 4); row(2, 4); row(4, None)
