"""Rebuild Ravish weekly-3 trades from a QC backtest JSON (ravish_weekly3_qc.py).
P&L per trade = sum of leg fills x100, minus $0.65 per contract per leg. R = max loss at entry (from the tag).
Prints per-leg and combined stats, worst weeks, yearly R, and an after-tax view (short-term 35% for SPY;
60/40 = 26.8% blended for SPX/XSP).
Usage: python ravish_parse.py backtest.json out.csv
"""
import json, re, sys
import numpy as np, pandas as pd

d = json.load(open(sys.argv[1]))
legs = []
for o in d['orders'].values():
    if o['status'] != 3:
        continue
    m = re.match(r'T(\d+) ([ABC]) (open|close)\s*(.*)', o.get('tag') or '')
    if m:
        legs.append(dict(id=int(m.group(1)), leg=m.group(2), kind=m.group(3), rest=m.group(4), qty=o['quantity'],
                         px=o['price'], t=pd.Timestamp(o.get('lastFillTime') or o['time'])))
L = pd.DataFrame(legs)
rows = []
for tid, g in L.groupby('id'):
    op = g[g.kind == 'open']
    cl = g[g.kind == 'close']
    if op.empty or cl.empty:
        continue
    kv = dict(re.findall(r'(\w+)=([-\d.]+)', op.rest.iloc[0]))
    pnl = -(g.qty * g.px).sum() * 100 - 0.65 * g.qty.abs().sum()
    R = float(kv['R'])
    rows.append(dict(id=tid, leg=g.leg.iloc[0], entry=op.t.min(), exit=cl.t.max(), reason=cl.rest.iloc[0].split()[0],
                     R=R, pnl=pnl, pnl_R=pnl / R))
T = pd.DataFrame(rows).sort_values('entry')
T.to_csv(sys.argv[2], index=False)

eq0 = 100000


def summ(x, name):
    n = len(x)
    m, se = x.pnl_R.mean(), x.pnl_R.std(ddof=1) / np.sqrt(n)
    print(f"{name:26s} n={n:4d} win {(x.pnl > 0).mean():.0%}  mean {m:+.3f}R ± {1.96 * se:.3f}  total {x.pnl_R.sum():+.1f}R  "
          f"worst {x.pnl_R.min():+.2f}R  ${x.pnl.sum():,.0f}")


for leg in 'ABC':
    x = T[T.leg == leg]
    if len(x):
        summ(x, f'Leg {leg}')
        print('   exits:', x.reason.value_counts().to_dict())
summ(T, 'All legs')
T['week'] = T.entry.dt.tz_localize(None).dt.to_period('W') if T.entry.dt.tz is not None else T.entry.dt.to_period('W')
w = T.groupby('week').pnl_R.sum()
print('worst weeks (sum of R across legs):', w.nsmallest(6).round(2).to_dict())
T['year'] = T.entry.astype(str).str[:4]
print(T.pivot_table(index='year', columns='leg', values='pnl_R', aggfunc='sum').round(2).to_string())
