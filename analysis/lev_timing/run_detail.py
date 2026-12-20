import sys, datetime as dt, math
sys.path.insert(0, "/home/user/lev")
from lev_timing import *
data = load(sys.argv[1], "spx")
d, n = data["d"], len(data["d"])
funds = {L: fund_returns(data["r"], data["rf"], L) for L in (1, 2, 3)}
rules, v20, s = build_rules(data)
Z = [0.0] * n
def W(L, w): return {Lx: (w if Lx == L else Z) for Lx in (1, 2, 3)}
def idx(y, m=1, dd=1): return next(i for i in range(n) if d[i] >= dt.date(y, m, dd))
i1 = n - 1
sel = [("SPY", 1, [1.0] * n), ("3x SMA200", 3, rules["SMA200"]), ("3x SMA200+Vol<20", 3, rules["SMA200+Vol20<20%"]),
       ("2x SMA200", 2, rules["SMA200"]), ("3x SMA150", 3, rules["SMA150"]), ("3x SMA250", 3, rules["SMA250"])]
for start in (1951, 1971, 2000, 2010):
    a = 300 if start == 1951 else idx(start)
    out = []
    for nm, L, w in sel:
        m = metrics(simulate(data, funds, W(L, w), a, i1, 1))
        out.append(f"{nm} {m['cagr']:.1%}/{m['at']:.1%}/{m['mdd']:.0%}")
    print(f"FROM {start}: " + " | ".join(out))
# QC cross-check window 2000-01-03..2026-09-18 lag0
a, b = idx(2000, 1, 3), idx(2026, 9, 18)
for nm, L, w in sel[:2]:
    m = metrics(simulate(data, funds, W(L, w), a, b, 0, tax=False))
    print(f"QC-window lag0 {nm}: {m['cagr']:.1%} DD {m['mdd']:.0%}   (QC: SPY 8.3%/55%, 3xSPY200 13.8%/56%)")
# yearly, spells, rolling for the two candidates
res = {nm: simulate(data, funds, W(L, w), 300, i1, 1) for nm, L, w in sel[:3]}
ys = sorted(res["SPY"]["yearly"])
print("YEAR SPY 3xSMA200 3xSMA200+Vol")
dec = {}
for y in ys:
    a_ = [res[k]["yearly"][y] for k in ("SPY", "3x SMA200", "3x SMA200+Vol<20")]
    dec.setdefault(y // 10 * 10, []).append(a_)
    print(f"Y {y} " + " ".join(f"{x*100:.0f}" for x in a_))
print("DECADE CAGR: " + "; ".join(f"{k}s " + "/".join(f"{(math.prod(1+r[j] for r in v))**(1/len(v))-1:.0%}" for j in range(3)) for k, v in sorted(dec.items())))
for k in ("3x SMA200", "3x SMA200+Vol<20"):
    sp, st = res["SPY"]["yearly"], res[k]["yearly"]
    ex = sorted((st[y] - sp[y], y) for y in sp)
    keep = [y for _, y in ex[:-3]]
    g = lambda D: math.prod(1 + D[y] for y in keep) ** (1 / len(keep)) - 1
    behind = sum(1 for y in sp if st[y] < sp[y])
    cs, cp = res[k]["curve"], res["SPY"]["curve"]
    rl = []
    for yrs in (5, 10, 20):
        L_ = 252 * yrs; w = cnt = 0; worst = 9
        for j in range(0, len(cs) - L_, 5):
            gs = (cs[j + L_] / cs[j]) ** (1 / yrs) - 1; gp = (cp[j + L_] / cp[j]) ** (1 / yrs) - 1
            w += gs > gp; cnt += 1; worst = min(worst, gs)
        rl.append(f"{yrs}y beats SPY {w/cnt:.0%} (worst {worst:.1%}/yr)")
    print(f"ROBUST {k}: noBest3 {g(st):.1%} vs SPY {g(sp):.1%} (drop {sorted(y for _, y in ex[-3:])}); behind SPY {behind}/{len(sp)} yrs; " + "; ".join(rl))
# spells (in-market periods) for 3x SMA200 (+vol): returns of the fund during each spell, lag1
for k, w in (("3x SMA200", rules["SMA200"]), ("3x SMA200+Vol<20", rules["SMA200+Vol20<20%"])):
    f = funds[3]; spells = []; cur = None
    for i in range(301, n):
        on = w[i - 2] if i >= 2 else 0
        if on:
            cur = (cur or 1.0) * (1 + f[i]) * (1 - COST if cur is None else 1)
        elif cur is not None:
            spells.append(cur * (1 - COST) - 1); cur = None
    if cur is not None: spells.append(cur - 1)
    m = sum(spells) / len(spells); sd = (sum((x - m) ** 2 for x in spells) / (len(spells) - 1)) ** .5
    srt = sorted(spells)
    print(f"SPELLS {k}: n={len(spells)} mean {m:.1%} ± {1.96*sd/len(spells)**.5:.1%} median {srt[len(srt)//2]:.1%} wins {sum(x>0 for x in spells)/len(spells):.0%} worst {srt[0]:.0%} top10 share {sum(srt[-10:])/sum(spells):.0%}")
# today's signal
i = n - 1
print(f"TODAY {d[i]}: SPX {data['px'][i]:.0f}, 200-day {s[200][i]:.0f} ({data['px'][i]/s[200][i]-1:+.1%}), 20-day vol {v20[i]:.1%}; SMA200 rule={'IN' if rules['SMA200'][i] else 'OUT'}, +vol rule={'IN' if rules['SMA200+Vol20<20%'][i] else 'OUT'}")
# 1987
for k in range(idx(1987, 10, 12), idx(1987, 10, 22)):
    print(f"1987 {d[k]} SPX {data['px'][k]:.1f} sma200 {s[200][k]:.1f} vol20 {v20[k]:.0%} in={rules['SMA200'][k]:.0f}/{rules['SMA200+Vol20<20%'][k]:.0f} 3x day {funds[3][k]:+.1%}")
# time in market
for k in ("SMA200", "SMA200+Vol20<20%"):
    print(f"IN-MARKET {k}: {sum(rules[k][300:])/(n-300):.0%} of days")
