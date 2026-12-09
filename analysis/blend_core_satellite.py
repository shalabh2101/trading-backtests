"""Blend a QC strategy equity curve with its SPY benchmark curve (core-satellite test).
Usage: python blend_core_satellite.py backtest.json
Uses the backtest's own daily equity and benchmark series; rebalances to target weights (none / yearly / quarterly)."""
import json, sys, numpy as np, pandas as pd
d = json.load(open(sys.argv[1])); ch = d['charts']
f = lambda v: (v[0], v[1] if len(v) == 2 else v[4])
def ser(vals):
    s = pd.Series(dict(f(v) for v in vals)); s.index = pd.to_datetime(s.index, unit='s'); return s.resample('D').last().dropna()
strat = ser(ch['Strategy Equity']['series']['Equity']['values'])
spy = ser(ch['Benchmark']['series']['Benchmark']['values'])
df = pd.concat([strat, spy], axis=1, keys=['brk', 'spy']).dropna()
df = df[df.index.dayofweek < 5]
r = df.pct_change().dropna()
wk = df.resample('W').last().pct_change().dropna()
print(f"period {r.index[0].date()} to {r.index[-1].date()}; correlation with SPY: daily {r.brk.corr(r.spy):.2f}, weekly {wk.brk.corr(wk.spy):.2f}")
def run(w, freq):
    vb, vs = w, 1 - w; out = []; last = None
    for t, row in r.iterrows():
        vb *= 1 + row.brk; vs *= 1 + row.spy
        key = {'none': None, 'Y': t.year, 'Q': (t.year, t.quarter)}[freq]
        if freq != 'none' and last is not None and key != last:
            tot = vb + vs; vb, vs = w * tot, (1 - w) * tot
        last = key; out.append(vb + vs)
    e = pd.Series(out, index=r.index); yrs = (e.index[-1] - e.index[0]).days / 365.25
    dr = e.pct_change().dropna()
    return (e.iloc[-1]) ** (1 / yrs) - 1, (e / e.cummax() - 1).min(), dr.mean() / dr.std() * np.sqrt(252), e
rows = []
for w in (0, 0.1, 0.2, 0.3, 0.5, 1.0):  # weight in the strategy; rest in SPY
    for freq in ('Y',):
        car, dd, sh, e = run(w, freq)
        yr = e.resample('YE').last().pct_change()
        rows.append(dict(breakout_weight=f"{int(w*100)}%", rebalance=freq, CAR=f"{100*car:.2f}%", maxDD=f"{100*dd:.1f}%", sharpe=round(sh, 2),
                         worst_year=f"{100*yr.min():.1f}% ({yr.idxmin().year})"))
print(pd.DataFrame(rows).to_string(index=False))
car0 = run(0.2, 'none'); carQ = run(0.2, 'Q')
print(f"20% sleeve, never rebalanced: CAR {100*car0[0]:.2f}% DD {100*car0[1]:.1f}%; quarterly: CAR {100*carQ[0]:.2f}% DD {100*carQ[1]:.1f}%")
e0 = run(0, 'Y')[3]; e2 = run(0.2, 'Y')[3]
rel = (e2 / e0); print("80/20 vs SPY, rolling 5-year return gap (pts/yr): min %.2f median %.2f max %.2f" % tuple(
    100 * np.percentile(((rel / rel.shift(252 * 5)) ** (1 / 5) - 1).dropna(), [0, 50, 100])))
