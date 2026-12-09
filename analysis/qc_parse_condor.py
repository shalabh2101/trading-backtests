"""Per-trade P&L for multi-leg option trades tagged 'T{id} open/close side ...' (iron condors etc.).
Usage: python qc_parse_condor.py backtest.json out.csv"""
import json, sys, re, numpy as np, pandas as pd
d = json.load(open(sys.argv[1]))
rows = []
for o in d['orders'].values():
    if o['status'] != 3: continue
    m = re.match(r'^T(\d+) (open|close) (\w+) ?(.*)', o.get('tag', '') or '')
    rows.append(dict(id=int(m.group(1)) if m else None, kind=m.group(2) if m else None, why=m.group(4) if m else '',
                     sym=o['symbol']['value'], qty=o['quantity'], price=o['price'], t=pd.Timestamp(o['time']), typ=o['type']))
O = pd.DataFrame(rows)
O['cash'] = -O.qty * O.price * 100
untagged = O[O.id.isna()]
if len(untagged): print("untagged orders (exercise/cleanup):", len(untagged), "cash", round(untagged.cash.sum()))
fees = float(d['statistics']['Total Fees'].strip('$').replace(',', ''))
g = O.dropna(subset=['id']).groupby('id')
T = pd.DataFrame({'entry': g.t.min(), 'exit': g.t.max(), 'gross': g.cash.sum(),
                  'credit': g.apply(lambda x: x[x.kind == 'open'].cash.sum()),
                  'why': g.apply(lambda x: (x[x.kind == 'close'].why.iloc[0].split()[0] if (x.kind == 'close').any() else 'open')),
                  'n_orders': g.size()})
T['pnl'] = T.gross - fees * T.n_orders / O.dropna(subset=['id']).shape[0]
net = float(d['statistics']['End Equity']) - float(d['statistics']['Start Equity'])
print(f"trades {len(T)}; sum pnl {T.pnl.sum():,.0f} (+untagged {untagged.cash.sum():,.0f}) vs account {net:,.0f}")
w, l = T[T.pnl > 0], T[T.pnl <= 0]
be = -l.pnl.mean() / (w.pnl.mean() - l.pnl.mean()) if len(l) and len(w) else float('nan')
print(f"win {100*len(w)/len(T):.1f}% vs break-even {100*be:.1f}%; avg win ${w.pnl.mean():,.0f} avg loss ${l.pnl.mean():,.0f}; "
      f"mean ${T.pnl.mean():,.0f} +/- {1.96*T.pnl.std()/np.sqrt(len(T)):,.0f}; mean as % of credit {100*(T.pnl/T.credit).mean():.0f}%")
print("exits:", T.why.value_counts().to_dict())
print("P&L by exit year:", T.groupby(T.exit.dt.year).pnl.sum().round(0).astype(int).to_dict())
print("trades by year:", T.groupby(T.entry.dt.year).size().to_dict())
T.to_csv(sys.argv[2])
