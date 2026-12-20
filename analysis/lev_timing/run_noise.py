import sys, datetime as dt
sys.path.insert(0, "/home/user/lev")
from lev_timing import *
data = load(sys.argv[1], "spx"); d=data["d"]; n=len(d)
f = {L: fund_returns(data["r"], data["rf"], L) for L in (1,2,3)}
Z=[0.0]*n
tr=[1.0]
for i in range(1,n): tr.append(tr[-1]*(1+data["r"][i]))
v20 = rvol(data["px"], 20)
def idx(y): return next(i for i in range(n) if d[i]>=dt.date(y,1,1))
for start in (1951, 2000):
    a = 300 if start==1951 else idx(2000)
    rows=[]
    for src,P in (("price",data["px"]),("TR",tr)):
        m200=sma(P,200)
        for band in (0,0.01,0.02,0.03):
            sg=above(P,m200,band)
            for vol in (False, True):
                w = [sg[i] if not vol else (sg[i] if v20[i] is not None and v20[i]<0.20 else 0.0) for i in range(n)]
                for lag in (0,1):
                    m=metrics(simulate(data,f,{1:Z,2:Z,3:w},a,n-1,lag))
                    rows.append((src,band,vol,lag,m['cagr'],m['at'],m['mdd']))
    for vol in (False,True):
        R=[r for r in rows if r[2]==vol]
        ats=sorted(r[5] for r in R); cg=sorted(r[4] for r in R); dd=sorted(r[6] for r in R)
        print(f"FROM {start} 3x SMA200{'+vol<20' if vol else ''}: {len(R)} versions; CAGR {cg[0]:.1%}..{cg[-1]:.1%} (median {cg[len(cg)//2]:.1%}); after tax {ats[0]:.1%}..{ats[-1]:.1%} (median {ats[len(ats)//2]:.1%}); maxDD {dd[0]:.0%}..{dd[-1]:.0%}")
    spy=metrics(simulate(data,f,{1:[1.0]*n,2:Z,3:Z},a,n-1,1)); print(f"FROM {start} SPY {spy['cagr']:.1%} AT {spy['at']:.1%} DD {spy['mdd']:.0%}")
