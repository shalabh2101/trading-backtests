import sys, json, datetime as dt, math
sys.path.insert(0, "/home/user/lev")
from lev_timing import *
DATA = sys.argv[1]
data = load(DATA, "spx")
d, n = data["d"], len(data["d"])
funds = {L: fund_returns(data["r"], data["rf"], L) for L in (1, 2, 3)}
rules, v20, s = build_rules(data)
rules.update(vol_target_rules(data, v20, s[200]))
rules.update(dip_rules(data, s[200]))
def idx(y, m=1, dd=1): return next(i for i in range(n) if d[i] >= dt.date(y, m, dd))
i0, i1 = 300, n - 1
Z = [0.0] * n
def W(L, w): return {Lx: (w if Lx == L else Z) for Lx in (1, 2, 3)}
cands = [(nm, L) for nm in rules for L in (1, 2, 3) if not ((nm.startswith("Vol") and nm.startswith("VolTarget")) or nm.startswith("Dip")) or L == 3]
cands = [(nm, L) for nm, L in cands if not ((nm.startswith("VolTarget") or nm.startswith("Dip")) and L != 3)]
print("candidates", len(cands))
# precompute pre-tax daily curves (lag1) for each candidate over the full period
curves = {}
for nm, L in cands:
    curves[(nm, L)] = simulate(data, funds, W(L, rules[nm]), i0, i1, 1, tax=False)["curve"]
def cagr_dd(c, a, b):
    seg = c[a - i0:b - i0 + 1]; yrs = (d[b] - d[a]).days / 365.25
    pk, m = seg[0], 0
    for x in seg: pk = max(pk, x); m = max(m, 1 - x / pk)
    return (seg[-1] / seg[0]) ** (1 / yrs) - 1, m
bounds = [idx(y) for y in range(1971, 2027, 5)] + [i1]
for crit in ("cagr", "cagr_dd<=60%", "calmar"):
    for look in ("expanding", "20y"):
        wts = {L: [0.0] * n for L in (1, 2, 3)}
        picks = []
        for k in range(len(bounds) - 1):
            a, b = bounds[k], bounds[k + 1]
            st = i0 if look == "expanding" else max(i0, a - 252 * 20)
            best, bv = None, -9
            for key in cands:
                g, m = cagr_dd(curves[key], st, a)
                v = g if crit == "cagr" else (g if m <= 0.60 else -9 + g) if crit == "cagr_dd<=60%" else g / max(m, 0.05)
                if v > bv: bv, best = v, key
            picks.append(f"{d[a].year}:{best[0]}x{best[1]}")
            nm, L = best
            for i in range(a, b + (1 if b == i1 else 0)):
                wts[L][i] = rules[nm][i]
        res = simulate(data, funds, wts, bounds[0], i1, 1)
        m = metrics(res)
        print(f"WF {crit:13s} {look:9s}: {m['cagr']:.1%} AT {m['at']:.1%} DD {m['mdd']:.0%} worstY {m['worst_year']:.0%} | " + ", ".join(picks))
spy = metrics(simulate(data, funds, W(1, [1.0] * n), bounds[0], i1, 1))
print(f"SPY 1971-2026: {spy['cagr']:.1%} AT {spy['at']:.1%} DD {spy['mdd']:.0%}")
