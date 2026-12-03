import json,re,sys,pandas as pd,numpy as np
d=json.load(open(sys.argv[1])); net=float(d['statistics']['Net Profit'].strip('%'))/100*100000
fees_tot=float(d['statistics']['Total Fees'].strip('$').replace(',',''))
O=pd.DataFrame([dict(tag=o.get('tag',''),sym=o['symbol']['value'].strip(),qty=o['quantity'],price=o['price'],status=o['status'],typ=o['type'],sec=o.get('securityType'),
   time=pd.Timestamp(o['time']).tz_convert('America/New_York')) for o in d['orders'].values()])
O=O[O.status==3].copy()
m=O.tag.str.extract(r'^T(\d+) (open|close) (\w+) ?(.*)'); O['id']=m[0].astype(float); O['kind']=m[1]; O['side']=m[2]; O['why']=m[3]
O['mult']=np.where(O.sec==2,100,1)
O['cash']=-(O.qty*O.price*O.mult)
# Exercise/assignment rows carry the STRIKE as price. For puts, -(qty*K*100) is the stock cash flow;
# for calls the stock moves the other way (short call assigned -> sell stock at K), so flip the sign.
is_call_ex=(O.typ==6)&(O.price>0)&O.sym.str.contains(r'\d{6}C\d{8}$')
O.loc[is_call_ex,'cash']=O.loc[is_call_ex,'qty']*O.loc[is_call_ex,'price']*100
# exercise rows and stock clean-ups -> attach to the trade whose expiry is nearest before/at them
opens=O[O.kind=='open'].groupby('id').time.min()
def owner(t):
    prior=opens[opens<=t]; return prior.index[-1] if len(prior) else np.nan
mask=O.id.isna()
if mask.any(): O.loc[mask,'id']=O.loc[mask,'time'].map(owner).astype(float)
fee_c=fees_tot/O[O.sec==2].qty.abs().sum()
O['fee']=np.where((O.sec==2)&(O.typ!=6),O.qty.abs()*fee_c,0)
print('reconcile: sum cash-fees = %.0f vs account net %.0f (diff = open-position mark/rounding)'%(O.cash.sum()-O.fee.sum(), net))
T=[]
for tid,g in O.groupby('id'):
    op=g[g.kind=='open']
    if op.empty: continue
    q=op.qty.abs().max(); credit=-(op.qty*op.price).sum()/q
    k=sorted(int(x[-8:])/1000 for x in op.sym); wing=max(k[1]-k[0],k[-1]-k[-2])
    opts=g[g.sec==2]; complete=abs(opts.groupby('sym').qty.sum()).max()<1e-9
    pnl=g.cash.sum()-g.fee.sum()
    T.append(dict(id=int(tid),entry=op.time.min(),q=q,credit=credit,wing=wing,complete=complete,
       stops=g[g.why.fillna('').str.contains('stop')].side.nunique(),pnl=pnl,per_fly=pnl/q,
       R_exp=pnl/((wing-credit)*100*q), R_worst=pnl/((2*wing-credit)*100*q)))
T=pd.DataFrame(T); print('incomplete (excluded):',(~T.complete).sum()); T=T[T.complete]
def s(x,lab):
    w=x[x.per_fly>0]; l=x[x.per_fly<=0]; n=len(x); be=-l.per_fly.mean()/(w.per_fly.mean()-l.per_fly.mean())
    return dict(slice=lab,n=n,win=round(100*len(w)/n,1),be=round(100*be,1),avg_win=round(w.per_fly.mean()),avg_loss=round(l.per_fly.mean()),
      exp=round(x.per_fly.mean(),2),ci=round(1.96*x.per_fly.std()/np.sqrt(n),2),R_exp=round(x.R_exp.mean(),3),R_worst=round(x.R_worst.mean(),3),total=round(x.pnl.sum()))
print(pd.DataFrame([s(T,'ALL'),s(T[T.entry.dt.year<=2021],'2018-21'),s(T[T.entry.dt.year>=2022],'2022-26')]).set_index('slice').to_string())
print('stops per trade:',T.stops.value_counts().sort_index().to_dict(),' avg $/fly by stops:',T.groupby('stops').per_fly.mean().round(0).to_dict())
print('P&L $ by year:',T.groupby(T.entry.dt.year).pnl.sum().round().to_dict())
print('avg credit/fly $%.0f, wing $%.1f, credit/wing %.2f, fees per fly RT ~$%.2f'%(100*T.credit.mean(),T.wing.mean(),(T.credit/T.wing).mean(),8*fee_c))
print('worst 3:',T.nsmallest(3,'per_fly')[['entry','per_fly','R_exp','R_worst']].to_string())
asg=O[O.tag.str.contains('Simulated option assignment',na=False)].id.dropna().astype(int).unique()
T['early_assigned']=T.id.isin(asg)
print('trades hit by simulated early assignment:',int(T.early_assigned.sum()),' their total $:',round(T[T.early_assigned].pnl.sum()))
x=T[~T.early_assigned]; print('excluding them (biased, for reference only): n=%d exp/fly %.2f'%(len(x),x.per_fly.mean()))
T.to_csv(sys.argv[2],index=False)
