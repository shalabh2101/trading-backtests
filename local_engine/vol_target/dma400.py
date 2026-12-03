import numpy as np, pandas as pd
from vt import P, TB
s=P.SPY; ma=s.rolling(400).mean(); dist=s/ma-1
fwd={h:s.shift(-h)/s-1 for h in (63,126,252)}
df=pd.DataFrame({'dist':dist,**{f'f{h}':fwd[h] for h in fwd}}).dropna(subset=['dist'])
bins=[-1,-0.02,0.02,0.08,0.15,1]; labs=['below -2%','within ±2%','+2..8%','+8..15%','>+15%']
df['bucket']=pd.cut(df.dist,bins,labels=labs)
g=df.groupby('bucket',observed=True)
out=pd.DataFrame({'days':g.size(),'episodes':df.assign(new=(df.bucket!=df.bucket.shift())).groupby('bucket',observed=True).new.sum(),
  **{f'avg fwd {h}d %':(100*g[f'f{h}'].mean()).round(1) for h in (63,126,252)},
  'pct 252d<0':(100*g.f252.apply(lambda x:(x.dropna()<0).mean())).round(0)})
print('SPY forward return by distance from 400-DMA,',df.index[0].date(),'..',df.index[-1].date()); print(out.to_string())
print('unconditional avg fwd 252d %:',round(100*df.f252.mean(),1))
# exposure switch: base b, go to 100% when dist <= +2%; vs constant at same average exposure. pre-tax, daily, T-bills on cash, ~1.6% div approx
r=s.pct_change().fillna(0)+0.016/252; cashr=pd.Series([TB[d.year]/100/252 for d in s.index],index=s.index)
start=dist.first_valid_index()
def sim(w):
    w=w.shift(1).loc[start:]; ret=w*r.loc[start:]+(1-w)*cashr.loc[start:]
    nav=(1+ret).cumprod(); yrs=(nav.index[-1]-nav.index[0]).days/365.25
    return round(100*(nav.iloc[-1]**(1/yrs)-1),2), round(100*(1-nav/nav.cummax()).max(),1), round(100*w.mean(),1), int((w.diff().abs()>0).sum())
for b in (0.5,0.7):
    sw=pd.Series(np.where(dist<=0.02,1.0,b),index=s.index); sw[dist.isna()]=b
    avg=sw.loc[start:].mean()
    print(f'\nbase {b:.0%}: switch-to-100% near/below 400DMA -> CAGR, maxDD, avg exposure, switches:',sim(sw))
    print(f'          constant {avg:.0%} exposure:',sim(pd.Series(avg,index=s.index)))
print('SPY 100%:',sim(pd.Series(1.0,index=s.index)))
