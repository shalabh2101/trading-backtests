"""Rebuild stock round trips from a QuantConnect backtest JSON (orders tagged 'T{id} open' / 'T{id} close ...').
Untagged sells (delisting liquidations, end-of-backtest) are matched to the open position in that symbol.
Usage: python qc_parse_stock_trades.py backtest.json out.csv
Prints trade stats, holding periods, and an after-tax estimate (35% short-term, 21.4% long-term, NJ incl.).
"""
import json, sys
import numpy as np, pandas as pd

d = json.load(open(sys.argv[1]))
rows = []
for o in d['orders'].values():
    if o['status'] != 3 or o.get('securityType') != 1:
        continue
    rows.append(dict(sym=o['symbol']['value'], sid=o['symbol']['id'], qty=o['quantity'], price=o['price'],
                     time=pd.Timestamp(o.get('lastFillTime') or o['time']), tag=o.get('tag', '') or ''))
O = pd.DataFrame(rows).sort_values('time')
open_lots, trades = {}, []
for r in O.itertuples():
    if r.qty > 0:
        open_lots.setdefault(r.sid, []).append(dict(sym=r.sym, qty=r.qty, px=r.price, t=r.time, tag=r.tag))
    else:
        q = -r.qty
        lots = open_lots.get(r.sid, [])
        while q > 1e-9 and lots:
            lot = lots[0]; take = min(q, lot['qty'])
            why = r.tag.split('close ')[-1] if 'close' in r.tag else ('delisted/other' if r.tag == '' else r.tag)
            trades.append(dict(sym=lot['sym'], entry=lot['t'], exit=r.time, qty=take, entry_px=lot['px'], exit_px=r.price,
                               pnl=take * (r.price - lot['px']), why=why))
            lot['qty'] -= take; q -= take
            if lot['qty'] <= 1e-9:
                lots.pop(0)
T = pd.DataFrame(trades)
T['ret'] = T.exit_px / T.entry_px - 1
T['days'] = (T.exit - T.entry).dt.days
T['is_lt'] = T.days >= 366
still_open = sum(len(v) for v in open_lots.values())

fees = float(d['statistics']['Total Fees'].strip('$').replace(',', ''))
net = float(d['statistics']['End Equity']) - float(d['statistics']['Start Equity'])
print(f"round trips {len(T)}, still open at end {still_open}; sum P&L {T.pnl.sum():,.0f} - fees {fees:,.0f} "
      f"= {T.pnl.sum()-fees:,.0f} vs account net {net:,.0f} (diff = open positions)")
w, l = T[T.ret > 0], T[T.ret <= 0]
be = -l.ret.mean() / (w.ret.mean() - l.ret.mean())
print(f"win rate {100*len(w)/len(T):.1f}% vs break-even {100*be:.1f}%; avg win {100*w.ret.mean():.1f}% avg loss {100*l.ret.mean():.1f}%; "
      f"mean trade {100*T.ret.mean():.2f}% +/- {196*T.ret.std()/np.sqrt(len(T)):.2f}%")
print(f"median hold {T.days.median():.0f} days; held > 1 year: {100*T.is_lt.mean():.1f}% of trades, "
      f"{100*T[T.is_lt].pnl.clip(lower=0).sum()/T.pnl.clip(lower=0).sum():.1f}% of gross gains")
print("exits:", T.why.value_counts().to_dict())
print("top 10 trades = %.0f%% of total P&L" % (100 * T.nlargest(10, 'pnl').pnl.sum() / T.pnl.sum()))
# yearly realized gains split ST/LT; tax each year on positive net (losses carried forward per bucket, simplified)
T['year'] = T.exit.dt.year
g = T.groupby(['year', 'is_lt']).pnl.sum().unstack(fill_value=0).rename(columns={False: 'st', True: 'lt'})
for c in ('st', 'lt'):
    if c not in g: g[c] = 0.0
carry_st = carry_lt = 0.0; tax = {}
for y, r in g.iterrows():
    st = r['st'] + carry_st; lt = r['lt'] + carry_lt
    if st < 0 and lt > 0: lt += st; st = 0
    if lt < 0 and st > 0: st += lt; lt = 0
    carry_st, carry_lt = min(st, 0), min(lt, 0)
    tax[y] = 0.35 * max(st, 0) + 0.214 * max(lt, 0)
g['tax'] = pd.Series(tax)
print("realized P&L and tax by year ($):")
print(g.round(0).astype(int).to_string())
print(f"total tax ~${g.tax.sum():,.0f} on net realized ${T.pnl.sum():,.0f}")
T.drop(columns='year').to_csv(sys.argv[2], index=False)
