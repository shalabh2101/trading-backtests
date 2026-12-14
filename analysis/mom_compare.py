"""Compare momentum QC runs on weekly closes: CAR, max DD, Sharpe, calendar years, 2008 window, SPY benchmark.
Usage: python mom_compare.py label=run.json [label=run.json ...]"""
import json, sys
import numpy as np, pandas as pd


def series(d, chart, s):
    v = d['charts'][chart]['series'][s]['values']
    t = pd.to_datetime([x[0] for x in v], unit='s')
    y = [x[-1] if not isinstance(x[1], list) else x[1][-1] for x in v]  # equity may be OHLC [t,o,h,l,c]
    return pd.Series(y, index=t).groupby(level=0).last().resample('W-FRI').last().dropna()


def stats(w):
    yrs = (w.index[-1] - w.index[0]).days / 365.25
    r = w.pct_change().dropna()
    return dict(car=(w.iloc[-1] / w.iloc[0]) ** (1 / yrs) - 1, dd=(1 - w / w.cummax()).max(),
                sharpe=r.mean() / r.std() * np.sqrt(52))


runs = {a.split('=')[0]: json.load(open(a.split('=')[1])) for a in sys.argv[1:]}
eq = {k: series(d, 'Strategy Equity', 'Equity') for k, d in runs.items()}
eq['SPY'] = series(next(iter(runs.values())), 'Benchmark', 'Benchmark')
start = max(s.index[0] for s in eq.values()); end = min(s.index[-1] for s in eq.values())
eq = {k: s[start:end] for k, s in eq.items()}
print(f"{start.date()} to {end.date()}")
for k, w in eq.items():
    s = stats(w); print(f"{k:8s} CAR {s['car']:.1%}  maxDD {s['dd']:.1%}  Sharpe {s['sharpe']:.2f}")
for lo, hi in [('2005', '2012'), ('2010', '2026'), ('2017', '2026')]:
    print(f"{lo}-{hi}: " + "  ".join(f"{k} {stats(w[lo:hi])['car']:.1%}" for k, w in eq.items() if len(w[lo:hi]) > 52))
print("Oct 2007 peak -> Mar 2009 low:", "  ".join(f"{k} {w['2009-03'].min() / w['2007-06':'2007-12'].max() - 1:.1%}" for k, w in eq.items() if len(w['2007']) > 0))
print("Mar-Dec 2009 rebound:", "  ".join(f"{k} {w['2009-12'].iloc[-1] / w['2009-03'].min() - 1:.1%}" for k, w in eq.items() if len(w['2009']) > 0))
yr = pd.DataFrame({k: w.resample('YE').last().pct_change() for k, w in eq.items()})
first = pd.DataFrame({k: [w.resample('YE').last().iloc[0] / w.iloc[0] - 1] for k, w in eq.items()}, index=[yr.index[0]])
yr.iloc[0] = first.iloc[0]
print((yr * 100).round(1).to_string())
for k in runs:
    o = [x for x in runs[k]['orders'].values()]
    print(k, 'orders', len(o), 'non-filled', sum(1 for x in o if x['status'] != 3))
