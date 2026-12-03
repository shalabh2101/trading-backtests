import numpy as np, pandas as pd
from mom import run, after_tax_cagr, dd, C
pd.set_option('display.width',250)
V=[('A as written (top15/out30, regime, stops, filters)',{}),
   ('B no buffer (exit when rank>15)',dict(out_rank=15)),
   ('C no regime filter',dict(regime=False)),
   ('D no stops',dict(stops=False)),
   ('E no entry filters (RSI/200d/52wk)',dict(entry_filters=False)),
   ('F 12-1 momentum score, buffer, regime',dict(score='121')),
   ('F2 12-1, no regime',dict(score='121',regime=False)),
   ('G cost 25 bps/side',dict(cost=0.0025)),
   ('H in-sample 2017-06..2021',dict(end='2021-12-31')),
   ('H holdout 2022..2026-11',dict(start='2022-01-01'))]
rows=[]; keep={}
for lab,kw in V:
    n,t=run(**kw); keep[lab]=(n,t)
    s,e=n.index[0],n.index[-1]; spy=C['SPY'].loc[s:e]; yrs=(e-s).days/365.25
    spy_c=(spy.iloc[-1]/spy.iloc[0])**(1/yrs)-1
    pre,aft=after_tax_cagr(n,t)
    m=n.nav.resample('ME').last().pct_change().dropna()
    rng=np.random.default_rng(0); mc=[]
    for _ in range(5000):
        x=np.cumprod(1+rng.choice(m.values,len(m))); mc.append((1-x/np.maximum.accumulate(x)).max())
    rows.append(dict(variant=lab,period=f'{s.date()}..{e.date()}',trades=len(t),win=round(100*(t.ret>0).mean(),1),
      avg_win=round(100*t[t.ret>0].ret.mean(),1),avg_loss=round(100*t[t.ret<=0].ret.mean(),1),
      avg_days=int(t.days.mean()),pct_ST=round(100*(t.days<365).mean()),cagr=round(100*pre,1),cagr_after_tax=round(100*aft,1),
      spy_cagr_TR=round(100*(spy_c+0.014),1),spy_after_tax=round(100*(spy_c+0.014*0.786),1),maxdd=round(100*dd(n.nav),1),spy_dd=round(100*dd(spy),1),
      mc1_dd=round(100*np.percentile(mc,99),1),avg_held=round(n.n.mean(),1),worst_trade=round(100*t.ret.min(),1),
      kill20=('breached' if dd(n.nav)>0.20 else 'ok')))
R=pd.DataFrame(rows).set_index('variant'); print(R.to_string()); R.to_csv('out_mom_summary.csv')
n,t=keep[V[0][0]]; spy=C['SPY'].loc[n.index[0]:]
yr=pd.DataFrame({'strategy':n.nav.resample('YE').last().pct_change(),'SPY':spy.resample('YE').last().pct_change()})
yr.iloc[0]=[n.nav.resample('YE').last().iloc[0]/n.nav.iloc[0]-1, spy.resample('YE').last().iloc[0]/spy.iloc[0]-1]
print('\nCalendar-year returns % (A):'); print((100*yr).round(1).to_string())
print('\nExit reasons (A):',t.why.value_counts().to_dict())
t.to_csv('out_mom_trades_A.csv',index=False)
