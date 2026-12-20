import sys, datetime as dt
sys.path.insert(0, "/home/user/lev")
import lev_timing as M
from lev_timing import *
data = load(sys.argv[1], "spx"); d=data["d"]; n=len(d)
f = {L: fund_returns(data["r"], data["rf"], L) for L in (1,2,3)}
rules, v20, s = build_rules(data)
Z=[0.0]*n; one=[1.0]*n
def idx(y): return next(i for i in range(n) if d[i]>=dt.date(y,1,1))
sig = rules["SMA200+Vol20<20%"]; sig2 = rules["SMA200"]
cfg = [("SPY", {1:one,2:Z,3:Z}),
       ("3x 200+vol 100%", {1:Z,2:Z,3:sig}),
       ("3x 200 100%", {1:Z,2:Z,3:sig2}),
       ("SPY 80 + 3x200vol 20", {1:[0.8]*n,2:Z,3:[0.2*x for x in sig]}),
       ("SPY 70 + 3x200vol 30", {1:[0.7]*n,2:Z,3:[0.3*x for x in sig]}),
       ("SPY 50 + 3x200vol 50", {1:[0.5]*n,2:Z,3:[0.5*x for x in sig]})]
for start in (1971, 2000, 2010):
    a = idx(start)
    for nm, w in cfg:
        out=[]
        for st in (0.35, 0.214, 0.0):
            M.ST = st; M.LT = min(0.214, st) if st>0 else 0.0
            m = metrics(simulate(data, f, w, a, n-1, 1, min_trade=0.1))
            out.append(f"{m['at']:.1%}")
        print(f"{start} {nm:22s} pre-tax {m['cagr']:.1%} DD {m['mdd']:.0%} worstY {m['worst_year']:.0%} | after tax at ST 35% / all 21.4% / zero: {' / '.join(out)}")
