"""Rebuild S3 spread trades from a QC backtest JSON (s3_vix_gate_qc.py) and compare VIX gates post hoc.
Each opening tag carries vix, pct (1-yr VIX percentile), credit, width, qty. P&L per trade = sum of leg fills
(x100) minus $0.65 per contract per leg. R = max loss at entry = (width - credit) x 100 x qty.
Usage: python s3_vix_parse.py backtest.json out.csv
"""
import json, re, sys
import numpy as np, pandas as pd

d = json.load(open(sys.argv[1]))
legs = []
for o in d['orders'].values():
    if o['status'] != 3:
        continue
    m = re.match(r'T(\d+) (open|close)\s*(.*)', o.get('tag') or '')
    if m:
        legs.append(dict(id=int(m.group(1)), kind=m.group(2), rest=m.group(3), qty=o['quantity'], px=o['price'],
                         t=pd.Timestamp(o.get('lastFillTime') or o['time'])))
L = pd.DataFrame(legs)
rows = []
for tid, g in L.groupby('id'):
    op = g[g.kind == 'open']
    if op.empty:
        continue
    kv = dict(re.findall(r'(\w+)=([-\d.]+)', op.rest.iloc[0]))
    cash = -(g.qty * g.px).sum() * 100 - 0.65 * g.qty.abs().sum()
    cl = g[g.kind == 'close']
    r = (float(kv['width']) - float(kv['credit'])) * 100 * float(kv['qty'])
    rows.append(dict(id=tid, entry=op.t.min(), exit=cl.t.max() if len(cl) else pd.NaT,
                     reason=(cl.rest.iloc[0].split()[0] if len(cl) else 'open'), vix=float(kv['vix']), pct=float(kv['pct']),
                     credit=float(kv['credit']), width=float(kv['width']), qty=int(kv['qty']), pnl=cash, R=r, pnl_R=cash / r))
T = pd.DataFrame(rows).sort_values('entry')
T = T[T.reason != 'open']
T.to_csv(sys.argv[2], index=False)


def summ(x, name):
    n = len(x)
    if n == 0:
        print(f"{name:32s} n=0"); return
    m, se = x.pnl_R.mean(), x.pnl_R.std(ddof=1) / np.sqrt(n) if n > 1 else 0
    print(f"{name:32s} n={n:3d} win {(x.pnl > 0).mean():.0%}  mean {m:+.3f}R ± {1.96 * se:.3f}  total {x.pnl_R.sum():+.1f}R  "
          f"worst {x.pnl_R.min():+.2f}R  stops {(x.reason == 'stop').sum()}")


summ(T, 'All trades (no gate)')
summ(T[T.vix <= 35], 'PS-04: VIX <= 35')
summ(T[T.pct <= 0.85], 'VIX <= 85th percentile')
summ(T[T.pct <= 0.75], 'VIX <= 75th percentile')
summ(T[T.pct > 0.85], '  skipped by 85th gate')
summ(T[T.pct > 0.75], '  skipped by 75th gate')
for lo, hi in [(0, .25), (.25, .5), (.5, .75), (.75, .85), (.85, 1.01)]:
    summ(T[(T.pct >= lo) & (T.pct < hi)], f'  VIX percentile {lo:.2f}-{hi:.2f}')
for lo, hi in [(0, 15), (15, 20), (20, 25), (25, 35), (35, 99)]:
    summ(T[(T.vix >= lo) & (T.vix < hi)], f'  VIX level {lo}-{hi}')
T['year'] = T.entry.astype(str).str[:4]
print(T.groupby('year').agg(n=('pnl_R', 'size'), R=('pnl_R', 'sum')).round(2).T.to_string())
