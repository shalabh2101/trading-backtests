"""Treasury-yield stand-in for the RateTQ futures gate.
proxy = 1-year Treasury yield (FRED DGS1) minus effective fed funds (FRED DFF), points.
Fits proxy -> futures spread on 2000-01..2023-09 (linear), maps the 0.50/0.25 thresholds, checks
gate agreement and the strategy. python3 -I proxy.py DATA"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratetq import *
D = sys.argv[1]
g1 = pd.read_csv(f"{D}/DGS1.csv", na_values=".").iloc[:, :2]; g1.columns = ["d", "v"]
ff = pd.read_csv(f"{D}/DFF.csv", na_values=".").iloc[:, :2]; ff.columns = ["d", "v"]
g1 = g1.set_index(pd.to_datetime(g1.d)).v.astype(float); ff = ff.set_index(pd.to_datetime(ff.d)).v.astype(float)
base = build(D, f"{D}/ff9.csv")
idx = base.index
px = (g1.reindex(idx) - ff.reindex(idx).ffill())
fut = base.spread
ok = fut.notna() & px.notna() & (idx >= "2000-01-01") & (idx <= "2023-09-15")
b, a = np.polyfit(px[ok], fut[ok], 1)
corr = np.corrcoef(px[ok], fut[ok])[0, 1]
print(f"fit 2000-2023: futures spread = {a:.3f} + {b:.3f} x (DGS1-DFF), corr {corr:.2f}")
mapped = a + b * px  # proxy in 'futures spread' units, so the post's 0.50/0.25 apply unchanged
for lab, ser in [("futures", fut), ("proxy", mapped)]:
    pass
def gate_series(sp, hi=0.5, lo=0.25, nd=5):
    allow, nh, nl, out = True, 0, 0, []
    for x in sp.values:
        if np.isnan(x): nh = nl = 0
        else:
            nh = nh + 1 if x >= hi else 0; nl = nl + 1 if x <= lo else 0
            if nh >= nd: allow = False
            if nl >= nd: allow = True
        out.append(allow)
    return pd.Series(out, index=sp.index)
gf = gate_series(fut.where(idx >= "1999-01-01")); gp = gate_series(mapped)
w = (idx >= "2000-01-01") & (idx <= "2023-09-15")
print(f"gate agreement 2000-2023-09: {np.mean(gf[w] == gp[w])*100:.1f}% of days")
gp_raw = gate_series(px, hi=0.50, lo=0.25)
print(f"gate agreement with raw (unmapped) proxy and the post's thresholds: {np.mean(gf[w] == gp_raw[w])*100:.1f}%")
# blocked periods by year
bl = pd.DataFrame({"futures": ~gf, "proxy": ~gp}).loc["2000":]
print("share of days BLOCKED per year (futures | proxy):")
yy = bl.resample("YE").mean()
print(" ".join(f"{d.year}:{r.futures*100:.0f}|{r.proxy*100:.0f}" for d, r in yy.iterrows()))
P = [("2000-01-03", "2025-12-31"), ("2003-01-02", "2025-12-31"), ("2010-02-11", "2025-12-31"), ("2010-02-11", "2017-12-29"), ("2018-01-02", "2025-12-31"), ("2026-01-02", "2026-12-16")]
def row(name, df, p):
    sig = signals(df, p); o = [f"{name:34s}"]
    for st, en in P:
        eq, tr = run(df, sig, st, en); c, dd = stats(eq); o.append(f"{c*100:5.1f}/{dd*100:4.0f}")
    print(" | ".join(o))
print(f"\n{'(CAGR%/maxDD%)':34s} | 2000-25   | 2003-25   | 2010-25   | 2010-17   | 2018-25   | 2026")
row("futures gate (open after 2023-09)", base, dict(gate_open_after=pd.Timestamp("2023-09-15")))
d2 = base.copy(); d2["spread"] = mapped.ffill(limit=3)
row("proxy gate, mapped thresholds", d2, {})
d3 = base.copy(); d3["spread"] = px.ffill(limit=3)
row("proxy gate, raw, 0.50/0.25", d3, {})
for hi, lo in [(0.40, 0.15), (0.60, 0.35), (0.30, 0.10)]:
    row(f"proxy raw, {hi:.2f}/{lo:.2f}", d3, dict(hi=hi, lo=lo))
print("\nlatest proxy values:"); print(pd.DataFrame({"DGS1": g1.reindex(idx), "DFF": ff.reindex(idx), "raw": px, "mapped": mapped}).dropna().tail(3).round(3))
# live data arrive a day late (FRED posts DGS1/DFF the next business day): test with the proxy lagged 1 and 2 days
for lag in [1, 2]:
    d4 = base.copy(); d4["spread"] = px.shift(lag).ffill(limit=3)
    row(f"proxy raw 0.50/0.25, {lag}-day data lag", d4, {})
