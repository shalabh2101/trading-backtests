import pandas as pd, time
from swing import *
pd.set_option('display.width',260)
rows=[]
t0=time.time()
se,tr5=signals_ema(); sv,tr6=signals_vcp()
print('signals: ema',len(se),' vcp',len(sv), round(time.time()-t0),'s')
V=[('5 EMA-pullback as adapted (1% risk, 10 pos)',se,tr5,{}),
   ('5  + regime (SPY>200d)',se,tr5,dict(regime=True)),
   ('5  no partial, trail 50EMA',se,tr5,dict(partial=False)),
   ('5  cost 10 bps/side',se,tr5,dict(cost=0.001)),
   ('5  2% risk',se,tr5,dict(risk=0.02)),
   ('5  holdout 2024-01..2026-11',se,tr5,dict(start='2024-01-01')),
   ('6 VCP/tight-base breakout as adapted',sv,tr6,{}),
   ('6  + regime (SPY>200d)',sv,tr6,dict(regime=True)),
   ('6  no partial, trail 20DMA',sv,tr6,dict(partial=False)),
   ('6  cost 10 bps/side',sv,tr6,dict(cost=0.001)),
   ('6  2% risk',sv,tr6,dict(risk=0.02)),
   ('6  holdout 2024-01..2026-11',sv,tr6,dict(start='2024-01-01'))]
se_nv,_=signals_ema(use_vol=False); V.insert(6,('5  no volume-spike condition',se_nv,tr5,{}))
sv_bv,_=signals_vcp(breakout_vol=1.4); V.append(('6  breakout volume >= 1.4x avg',sv_bv,tr6,{}))
keep={}
for lab,s,trl,kw in V:
    nav,tr=simulate(s,trl,**kw); keep[lab]=(nav,tr); rows.append(report(nav,tr,lab))
R=pd.DataFrame(rows).set_index('label'); print(R.to_string()); R.to_csv('out_swing_summary.csv')
for lab in ['5 EMA-pullback as adapted (1% risk, 10 pos)','6 VCP/tight-base breakout as adapted']:
    nav,tr=keep[lab]; spy=SPY.loc[nav.index[0]:]
    y=pd.DataFrame({'strat':nav.nav.resample('YE').last().pct_change(),'SPY':spy.resample('YE').last().pct_change()})
    y.iloc[0]=[nav.nav.resample('YE').last().iloc[0]/nav.nav.iloc[0]-1, spy.resample('YE').last().iloc[0]/spy.iloc[0]-1]
    print('\n',lab,'calendar-year %:'); print((100*y).round(1).T.to_string()); print('exits:',tr.why.value_counts().to_dict())
    tr.to_csv(f"out_trades_{lab[0]}.csv",index=False)
