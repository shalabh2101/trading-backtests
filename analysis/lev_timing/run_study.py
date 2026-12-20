import sys, json, datetime as dt
sys.path.insert(0, "/home/user/lev")
from lev_timing import *

DATA, OUT, WHICH = sys.argv[1], sys.argv[2], sys.argv[3]
data = load(DATA, WHICH)
d, n = data["d"], len(data["d"])
funds = {L: fund_returns(data["r"], data["rf"], L) for L in (1, 2, 3)}
rules, v20, s = build_rules(data)
vt = vol_target_rules(data, v20, s[200])
dips = dip_rules(data, s[200])

def idx(y, m=1, dd=1):
    return next(i for i in range(n) if d[i] >= dt.date(y, m, dd))

i0 = 300
i1 = n - 1
mid = idx(1989 if WHICH == "spx" else 2005, 1, 1)
crashes = [("73-74", (1973, 1, 1), (1974, 12, 31)), ("1987", (1987, 8, 1), (1987, 12, 31)),
           ("00-02", (2000, 3, 1), (2002, 10, 31)), ("07-09", (2007, 10, 1), (2009, 3, 31)),
           ("2020", (2020, 2, 1), (2020, 4, 30)), ("2022", (2022, 1, 1), (2022, 12, 31))]
if WHICH != "spx":
    crashes = crashes[1:5]

def crash_dd(curve, a, b):
    seg = curve[a - i0:b - i0 + 1]
    pk, m = seg[0], 0
    for x in seg:
        pk = max(pk, x); m = max(m, 1 - x / pk)
    return m

def run(name, L, w, lag=1):
    W = {Lx: ([0.0] * n if Lx != L else w) for Lx in (1, 2, 3)}
    full = simulate(data, funds, W, i0, i1, lag)
    mfull = metrics(full)
    h1 = metrics(simulate(data, funds, W, i0, mid, lag, tax=False))
    h2 = metrics(simulate(data, funds, W, mid, i1, lag, tax=False))
    cr = {}
    for cn, a, b in crashes:
        cr[cn] = crash_dd(full["curve"], idx(*a), idx(*b))
    return dict(name=name, L=L, lag=lag, **mfull, h1=h1["cagr"], h2=h2["cagr"], crashes=cr, yearly=full["yearly"])

results = []
for L in (1, 2, 3):
    for nm, w in rules.items():
        if L == 1 and nm == "B&H":
            pass
        results.append(run(nm, L, w))
for nm, w in vt.items():
    results.append(run(nm, 3, w))
for nm, w in dips.items():
    results.append(run(nm, 3, w))
# lag-0 checks for the main rule
for L in (2, 3):
    results.append(run("SMA200 lag0", L, rules["SMA200"], lag=0))
json.dump(dict(start=str(d[i0]), end=str(d[i1]), mid=str(d[mid]), results=results), open(f"{OUT}/study_{WHICH}.json", "w"))
print(f"{WHICH} {d[i0]}..{d[i1]} split {d[mid]}")
print(f"{'rule':24s} L  CAGR   AT     maxDD  H1     H2    worstY tr/yr  " + " ".join(f"{c[0]:>6s}" for c in crashes))
for r in results:
    print(f"{r['name']:24s} {r['L']}  {r['cagr']:6.1%} {r['at']:6.1%} {r['mdd']:5.0%} {r['h1']:6.1%} {r['h2']:6.1%} {r['worst_year']:6.0%} {r['trades_yr']:5.1f}  "
          + " ".join(f"{r['crashes'][c[0]]:6.0%}" for c in crashes))
