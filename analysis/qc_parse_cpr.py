import json, re, pandas as pd, numpy as np
d=json.load(open('/mnt/user-data/uploads/e9763ccf-Sleepy_Magenta_Fly.json'))
rows=[]
for o in d['orders'].values():
    m=re.match(r'T(\d+) (open|close) (\w+) ?(.*)',o.get('tag',''))
    sym=o['symbol']['value']
    rows.append(dict(id=int(m.group(1)) if m else None, kind=m.group(2) if m else None, what=(m.group(4) if m else o.get('tag')),
        sym=sym, qty=o['quantity'], price=o['price'], status=o['status'], time=pd.Timestamp(o['time']), typ=o['type'],
        right=sym.strip()[12] if len(sym.strip())>12 else '', strike=int(sym.strip()[-8:])/1000 if len(sym.strip())>12 else None,
        bid=o['orderSubmissionData']['bidPrice'], ask=o['orderSubmissionData']['askPrice']))
O=pd.DataFrame(rows)
print(O.status.value_counts().to_dict(), O.typ.value_counts().to_dict())
print('untagged:',O[O.id.isna()][['time','sym','qty','price','what']].head(20).to_string())
F=O[O.status==3]
contracts=F.qty.abs().sum(); fee_per=4076.55/contracts; print('contracts',contracts,'fee/contract',round(fee_per,3))
T=[]
for tid,g in F[F.id.notna()].groupby('id'):
    op=g[g.kind=='open']; 
    if op.empty: continue
    side='put' if op.right.iloc[0]=='P' else 'call'
    sh=op[op.qty<0].iloc[0]; lg=op[op.qty>0].iloc[0]; q=lg.qty
    credit=sh.price-lg.price
    cash=-(g.qty*g.price*100).sum(); fees=g.qty.abs().sum()*fee_per
    closes=g[g.kind=='close']
    reasons=[w.split()[-1] for w in closes.what]
    reason='stop' if 'stop' in reasons else ('day_before_expiry' if 'day_before_expiry' in reasons else ('half_only' if reasons else 'none'))
    width=abs(sh.strike-lg.strike)
    T.append(dict(id=int(tid),entry=op.time.iloc[0],side=side,q=q,ks=sh.strike,kl=lg.strike,width=width,credit=credit,
        half=('half' in reasons),reason=reason,pnl=cash-fees,pnl_gross=cash,per_spread=(cash-fees)/q,risk=(width-credit)*100*q,
        open_q=g[g.qty!=0].qty.sum()))
T=pd.DataFrame(T); T['R']=T.pnl/T.risk; T['yr']=T.entry.dt.year
T.to_csv('trades.csv',index=False)
print('trades',len(T),'unbalanced legs (should be 0):',(T.open_q.abs()>1e-9).sum())
print(T.head(3).to_string())
