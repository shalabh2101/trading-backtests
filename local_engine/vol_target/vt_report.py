import pandas as pd
from vt import run, stats
pd.set_option('display.width',250)
V=[('SPY buy-and-hold',dict(assets=('SPY',),mode='buyhold')),
   ('SPY vol-target 17% only (no trend)',dict(assets=('SPY',),trend=False,tvol=0.17)),
   ('SPY vol-target 12% only (no trend)',dict(assets=('SPY',),trend=False,tvol=0.12)),
   ('SPY 200d trend only (no vol target)',dict(assets=('SPY',),tvol=None)),
   ('SPY/GLD risk-budget 17%, trend',dict()),
   ('SPY/GLD risk-budget 12%, trend',dict(tvol=0.12)),
   ('SPY/GLD risk-budget 17%, no trend',dict(trend=False)),
   ('SPY/GLD rotate best trending, vol 17%',dict(mode='rotate')),
   ('SPY/GLD/TLT risk-budget 17%, trend',dict(assets=('SPY','GLD','TLT'))),
   ('SPY/QQQ/GLD/TLT risk-budget 17%, trend',dict(assets=('SPY','QQQ','GLD','TLT'))),
   ('SPY/GLD risk-budget 17%, 20d vol',dict(lb=20)),
   ('SPY/GLD risk-budget 17%, trend, cost 20bps',dict(cost=0.002))]
rows=[]
for per,(s,e) in {'full 2008-08..2026-11':('2008-08-01','2026-11-30'),'holdout 2018..2026':('2018-01-01','2026-11-30')}.items():
  for lab,kw in V:
    n,to=run(start=s,end=e,**kw); npt,_=run(start=s,end=e,taxmult=0,**kw)
    d=stats(n,lab); d['period']=per; d['cagr_pre_tax']=stats(npt,lab)['cagr_after_tax']; d['turnover/yr']=round(to,2)
    d['maxdd_pre']=stats(npt,lab)['maxdd']; rows.append(d)
R=pd.DataFrame(rows).set_index(['period','label'])[['cagr_pre_tax','cagr_after_tax','vol','ret_per_vol','maxdd','mc1_dd','avg_invested','turnover/yr','kill20']]
print(R.to_string()); R.to_csv('out_vt_summary.csv')
