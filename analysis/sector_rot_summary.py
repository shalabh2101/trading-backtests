"""Summarise a sector-rotation QC run: picks, CAR vs SPY, drawdown, yearly excess, t-stat, rough after-tax.
Usage: python sector_rot_summary.py backtest.json"""
import json, sys, numpy as np, pandas as pd
d = json.load(open(sys.argv[1]))
s = d['statistics']; print({k: s[k] for k in ['Compounding Annual Return', 'Drawdown', 'Total Orders', 'Total Fees']})
O = pd.DataFrame([dict(sym=o['symbol']['value'], qty=o['quantity'], t=pd.Timestamp(o['time']).date()) for o in d['orders'].values() if o['status'] == 3])
buys = O[O.qty > 0].groupby('t').sym.apply(lambda x: '+'.join(sorted(x)))
print('picks:', ' | '.join(f"{t.year}-{t.month:02d} {p}" for t, p in buys.items()))
ch = d['charts']; f = lambda v: (v[0], v[1] if len(v) == 2 else v[4])
def ser(v):
    x = pd.Series(dict(f(i) for i in v)); x.index = pd.to_datetime(x.index, unit='s'); return x
x = pd.concat([ser(ch['Strategy Equity']['series']['Equity']['values']), ser(ch['Benchmark']['series']['Benchmark']['values'])],
              axis=1, keys=['s', 'spy']).ffill().dropna().resample('W').last()
x = x[x.index >= pd.Timestamp(buys.index[0])]            # measure from the first pick
yrs = (x.index[-1] - x.index[0]).days / 365.25
car = {c: (x[c].iloc[-1] / x[c].iloc[0]) ** (1 / yrs) - 1 for c in x}
dd = {c: (x[c] / x[c].cummax() - 1).min() for c in x}
print(f"from {x.index[0].date()}: strategy {100*car['s']:.2f}%/yr (DD {100*dd['s']:.1f}%) vs SPY {100*car['spy']:.2f}%/yr (DD {100*dd['spy']:.1f}%)")
for a, b in [('2000', '2009'), ('2010', '2026')]:
    z = x[a:b]; yy = (z.index[-1] - z.index[0]).days / 365.25
    print(f"  {a}-{b}: " + ", ".join(f"{c} {100*((z[c].iloc[-1]/z[c].iloc[0])**(1/yy)-1):.1f}%" for c in z))
y = x.resample('YE').last().pct_change().dropna() * 100
dx = (y.s - y.spy)
print(f"beat SPY {int((dx>0).sum())}/{len(dx)} yrs; mean excess {dx.mean():.1f} pts, sd {dx.std():.1f}, t {dx.mean()/(dx.std()/np.sqrt(len(dx))):.2f}; "
      f"excess without top 3 yrs {np.sort(dx.values)[:-3].mean():.1f}")
r = x.pct_change().dropna(); print(f"corr {r.s.corr(r.spy):.2f}, sharpe {r.s.mean()/r.s.std()*np.sqrt(52):.2f} vs {r.spy.mean()/r.spy.std()*np.sqrt(52):.2f}")
print('years:', {k.year: (round(a, 1), round(b, 1)) for k, a, b in zip(y.index, y.s, y.spy)})
