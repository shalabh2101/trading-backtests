import json, numpy as np, pandas as pd
from vt import P
r=json.loads(open('/tmp/claude-tool-results/aa9181fa-d149-5bca-830a-47fafd029b16/mcp-Robinhood-get_equity_historicals-1796240558826-4arsr0-d0e227c7.txt').read())['data']['results'][0]['bars']
old=pd.Series({pd.Timestamp(b['begins_at']).tz_localize(None):float(b['close_price']) for b in r if not b.get('interpolated')})
old=old[old.index<P.index[0]]; s=pd.concat([old,P.SPY]).sort_index()
print('SPY',s.index[0].date(),s.index[-1].date(),len(s),'| join check',old.iloc[-1],P.SPY.iloc[0])
TB={**dict(zip(range(1993,2007),[3.0,4.3,5.5,5.0,5.1,4.8,4.7,5.9,3.4,1.6,1.0,1.4,3.2,4.7])),**dict(zip(range(2007,2027),[4.4,1.4,.15,.14,.05,.09,.06,.03,.05,.32,.93,1.94,2.06,.37,.05,2.0,5.0,5.0,4.2,3.7]))}
ma=s.rolling(400).mean(); dist=s/ma-1
fwd={h:s.shift(-h)/s-1 for h in (63,126,252)}
df=pd.DataFrame({'dist':dist,**{f'f{h}':fwd[h] for h in fwd}}).dropna(subset=['dist'])
labs=['below -2%','within ±2%','+2..8%','+8..15%','>+15%']; df['bucket']=pd.cut(df.dist,[-1,-0.02,0.02,0.08,0.15,1],labels=labs)
def table(d):
    g=d.groupby('bucket',observed=True)
    return pd.DataFrame({'days':g.size(),**{f'fwd{h}d%':(100*g[f'f{h}'].mean()).round(1) for h in (63,126,252)},
                         'P(252d<0)%':(100*g.f252.apply(lambda x:(x.dropna()<0).mean())).round(0)})
for a,b in [(df.index[0],'2026-12-31'),(df.index[0],'2008-12-31'),('2009-01-01','2026-12-31')]:
    print(f'\nForward SPY return by 400-DMA distance {pd.Timestamp(a).date()}..{b[:4]}:'); print(table(df.loc[a:b]).to_string())
rr=s.pct_change().fillna(0)+0.018/252; cashr=pd.Series([TB[d.year]/100/252 for d in s.index],index=s.index)
start=dist.first_valid_index()
def sim(w,a=start,b=None,tax=True):
    w=w.shift(1).loc[a:b]; R=rr.loc[a:b]; C=cashr.loc[a:b]
    ret=w*R+(1-w)*C; nav=(1+ret).cumprod(); yrs=(nav.index[-1]-nav.index[0]).days/365.25
    pre=nav.iloc[-1]**(1/yrs)-1
    # after-tax approx: cash interest at 35%, dividends 21.4%; swing slice gains taxed ST 35% when the switch turns off
    drag=(1-w).mean()*C.mean()*252*0.35 + w.mean()*0.018*0.214
    swing=(w-w.min()); on=swing>0; g=[]; entry=None
    px=s.loc[a:b]
    for t,v in on.items():
        if v and entry is None: entry=(t,px[t])
        if not v and entry is not None: g.append((px[t]/entry[1]-1)*swing.max()); entry=None
    swing_tax=0.35*sum(x for x in g)/yrs if g else 0
    return dict(cagr=round(100*pre,2),after_tax=round(100*(pre-drag-swing_tax),2),maxdd=round(100*(1-nav/nav.cummax()).max(),1),avg_exp=round(100*w.mean()),switches=int((w.diff().abs()>0).sum()))
rows=[]
for a,b,per in [(start,None,'full 1994..2026'),(start,'2008-12-31','1994..2008'),('2009-01-01',None,'2009..2026')]:
    for base in (0.5,0.7):
        sw=pd.Series(np.where(dist<=0.02,1.0,base),index=s.index)
        # hysteresis: go 100% at <= +2%, back to base only once > +8%
        hy=[]; st=base
        for d_ in dist.values:
            if np.isnan(d_): hy.append(base); continue
            if d_<=0.02: st=1.0
            elif d_>0.08: st=base
            hy.append(st)
        hy=pd.Series(hy,index=s.index)
        for lab,w in [(f'switch base {base:.0%}',sw),(f'switch+hysteresis base {base:.0%}',hy)]:
            avg=w.shift(1).loc[a:b].mean()
            rows.append(dict(period=per,variant=lab,**sim(w,a,b)))
            rows.append(dict(period=per,variant=f'  constant {avg:.0%} (same avg exposure)',**sim(pd.Series(avg,index=s.index),a,b)))
    rows.append(dict(period=per,variant='SPY 100%',**sim(pd.Series(1.0,index=s.index),a,b)))
print(); print(pd.DataFrame(rows).set_index(['period','variant']).to_string())
