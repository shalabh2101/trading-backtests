import numpy as np, pandas as pd, math
from cpr import run, stats, load
pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
rows, keep = [], {}
def add(label, **kw):
    t, n = run(**kw); keep[label] = (t, n); rows.append(stats(t, n, label))

add('A base (SPY, rules as written)')
for f in ['narrow', 'r1gap', 'fomc', 'stretch']:
    add(f'B +{f} filter', filters=(f,))
add('C all 4 filters', filters=('narrow', 'r1gap', 'fomc', 'stretch'))
add('D base, intraday stop (pessimistic)', intraday_stop=True)
add('E base, slip 0', slip=0.0)
add('E base, slip 0.05/leg', slip=0.05)
add('F base, vol x0.75 of VIX', volmult=0.75)
add('F base, vol x1.00 of VIX', volmult=1.00)
add('G no stop (hold to Thu)', stop_mult=99)
add('G no half-close', half=False)
t0 = keep['A base (SPY, rules as written)'][0]
med = t0[t0.side == 'put'].otm.median()
add(f'H benchmark: bull put every week @ {100*med:.2f}% OTM', mode='bench', bench_otm=med)
add('I in-sample 2018-2022', end='2022-12-31')
add('I holdout 2023-2026', start='2023-01-01')
add('J QQQ base (VIX x1.2 proxy)', sym='QQQ', volmult=0.85*1.2)
add('J QQQ all 4 filters', sym='QQQ', volmult=0.85*1.2, filters=('narrow', 'r1gap', 'fomc', 'stretch'))
S = pd.DataFrame(rows).set_index('label')
print(S[['weeks', 'trades', 'puts', 'win', 'be_win', 'avg_win', 'avg_loss', 'exp', 'ci', 'avgR', 'ciR', 'total', 'worst', 'maxdd', 'avg_credit', 'avg_risk', 'med_otm', 'stops']].to_string())
S.to_csv('out_cpr_summary.csv')

# side split + yearly
t = t0.copy(); t['yr'] = t.date.dt.year
print('\nBy side (base):'); print(t.groupby('side').agg(n=('pnl', 'size'), win=('pnl', lambda x: round(100*(x > 0).mean(), 1)), exp=('pnl', 'mean'), total=('pnl', 'sum')).round(1))
print('\nBy year $ (base / all-filters / benchmark):')
yr = pd.DataFrame({k: keep[k][0].assign(yr=lambda x: x.date.dt.year).groupby('yr').pnl.sum().round() for k in
                   ['A base (SPY, rules as written)', 'C all 4 filters', [k for k in keep if k.startswith('H')][0]]})
print(yr.to_string())

# sizing simulation: risk fraction f of equity per traded week, ST tax 35% applied yearly (losses carried forward)
spy = load('SPY', 1)[['date', 'c']]
s0, s1 = spy[spy.date >= '2018-01-02'].iloc[0], spy.iloc[-1]
yrs = (s1.date - s0.date).days/365.25
spy_cagr = (s1.c/s0.c)**(1/yrs) - 1 + 0.014          # + ~1.4% dividends (price data not div-adjusted)
spy_at = spy_cagr - 0.014*0.214                       # dividend tax drag (15% fed + ~6.4% NJ); LTCG deferred
def sim(tr, f, tax=0.35, haircut=False):
    eq, peak, mdd, carry = 1.0, 1.0, 0.0, 0.0
    tr = tr.assign(yr=tr.date.dt.year)
    R = tr.R.values * (0.5 if haircut else 1)
    ystart = {}; out = []
    for y, g in tr.assign(Rh=R).groupby('yr'):
        start = eq
        for r in g.Rh:
            eq *= (1 + f*r); peak = max(peak, eq); mdd = max(mdd, 1 - eq/peak)
        gain = eq - start + carry
        if gain > 0: eq -= tax*gain; carry = 0
        else: carry = gain
    years = (tr.date.max() - tr.date.min()).days/365.25
    return eq**(1/years) - 1, mdd
def mc(tr, nweeks, f, n=10000, seed=1):
    rng = np.random.default_rng(seed)
    R = np.concatenate([tr.R.values, np.zeros(nweeks - len(tr))])
    dds = []
    for _ in range(n):
        eq = np.cumprod(1 + f*rng.choice(R, nweeks)); dds.append((1 - eq/np.maximum.accumulate(eq)).max())
    return np.percentile(dds, 99)
print(f'\nSPY buy-and-hold {s0.date.date()}..{s1.date.date()}: ~{100*spy_cagr:.1f}%/yr incl. divs, ~{100*spy_at:.1f}% after div tax (LTCG deferred)')
print('Sizing (risk f of equity per trade; after-tax = 35% ST rate yearly):')
for lab in ['A base (SPY, rules as written)', 'C all 4 filters', 'D base, intraday stop (pessimistic)', 'J QQQ all 4 filters']:
    tr, nw = keep[lab]
    for f in [0.02, 0.10, 0.25]:
        pre, dd = sim(tr, f, tax=0); aft, _ = sim(tr, f); hc, _ = sim(tr, f, tax=0, haircut=True)
        print(f'  {lab:38s} f={f:4.2f}  pre-tax CAGR {100*pre:6.2f}%  after-tax {100*aft:6.2f}%  maxDD {100*dd:5.1f}% (x2 haircut {200*dd:5.1f}%)  '
              f'halved-return CAGR {100*hc:6.2f}%  MC 1% worst DD {100*mc(tr, nw, f, 4000):5.1f}%')
t0.to_csv('out_cpr_trades_base.csv', index=False); keep['C all 4 filters'][0].to_csv('out_cpr_trades_filtered.csv', index=False)
