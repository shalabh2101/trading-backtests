"""Model-priced estimate of the SPY LEAPs sleeve through 2008 (QuantConnect option data starts in 2010).
Calls are priced with Black-Scholes using VIX x K_IV as the implied vol; 1% half-spread paid on every buy and sell.
Rules mirror quantconnect/leaps_sleeve_qc.py: ~80-delta calls ~540 days out, sized to LEV x sleeve, spare cash in T-bills,
roll after 367 days. Usage: python leaps_2008_model.py spy_vix.csv"""
import sys, math, numpy as np, pandas as pd
df = pd.read_csv(sys.argv[1], index_col=0, parse_dates=True)
RATES = {2006: .048, 2007: .044, 2008: .014, 2009: .0015, 2010: .0014, 2011: .0005}
Q = 0.02; HS = 0.01
N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))
def bs(S, K, T, r, v):
    if T <= 0: return max(S - K, 0), 1.0 if S > K else 0.0
    sq = v * math.sqrt(T); d1 = (math.log(S / K) + (r - Q + v * v / 2) * T) / sq
    return S * math.exp(-Q * T) * N(d1) - K * math.exp(-r * T) * N(d1 - sq), math.exp(-Q * T) * N(d1)
def strike_for_delta(S, T, r, v, target=0.8):
    lo, hi = 0.3 * S, S
    for _ in range(60):
        m = (lo + hi) / 2
        if bs(S, m, T, r, v)[1] > target: lo = m
        else: hi = m
    return round((lo + hi) / 2)
def run(start, lev=2.0, k_iv=0.9, end=None):
    d = df.loc[start:end]; eq = []; cash = 100000.0; qty = 0; K = None; exp = None; entry = None
    for t, row in d.iterrows():
        S, v, r = row.spy, max(row.vix / 100 * k_iv, 0.08), RATES[t.year]
        if eq: cash *= 1 + r / 252
        if qty and (t - entry).days >= 367:       # roll: sell old calls at bid
            cash += qty * bs(S, K, (exp - t).days / 365, r, v)[0] * (1 - HS) * 100; qty = 0
        if qty == 0:
            T = 540 / 365; K = strike_for_delta(S, T, r, v); p, dl = bs(S, K, T, r, v)
            exp = t + pd.Timedelta(days=540); entry = t
            q = lev * cash / (dl * S * 100); cost = q * p * (1 + HS) * 100
            if cost > 0.97 * cash: q = 0.97 * cash / (p * (1 + HS) * 100); cost = q * p * (1 + HS) * 100
            qty = q; cash -= cost
        eq.append((t, cash + qty * bs(S, K, (exp - t).days / 365, r, v)[0] * 100))
    return pd.Series(dict(eq))
def spy_tr(start, end=None):
    d = df.loc[start:end].spy; days = (d.index - d.index[0]).days / 365.25
    return d / d.iloc[0] * np.exp(Q * days) * 100000
def stats(e):
    w = e.resample('W').last(); dd = (w / w.cummax() - 1).min()
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    y08 = e[e.index.year == 2008]
    r08 = y08.iloc[-1] / e[e.index < '2008-01-01'].iloc[-1] - 1 if (e.index < '2008-01-01').any() else float('nan')
    return (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1, dd, r08, e.min() / e.iloc[0] - 1
if __name__ == '__main__':
    rows = []
    for k in (0.8, 0.9, 1.0):
        for start in pd.date_range('2006-07-01', '2008-06-01', freq='MS'):
            s0 = df.index[df.index >= start][0]
            car, dd, r08, low = stats(run(s0, 2.0, k)); scar, sdd, s08, slow = stats(spy_tr(s0))
            b = 0.8 * spy_tr(s0) / 100000 + 0.2 * run(s0, 2.0, k) / 100000      # never rebalanced 80/20
            bcar, bdd, b08, _ = stats(b * 100000)
            rows.append(dict(k_iv=k, start=s0.date(), sleeve_car=car, sleeve_dd=dd, sleeve_2008=r08, sleeve_low=low,
                             spy_car=scar, spy_dd=sdd, spy_2008=s08, blend_dd=bdd, blend_car=bcar))
    R = pd.DataFrame(rows)
    pd.set_option('display.width', 200)
    for k, g in R.groupby('k_iv'):
        print(f"\nIV = VIX x {k}: {len(g)} start months (Jul 2006 - Jun 2008), held to Dec 2011")
        print((g[['sleeve_car', 'sleeve_dd', 'sleeve_2008', 'sleeve_low', 'spy_car', 'spy_dd', 'spy_2008', 'blend_car', 'blend_dd']]
               .describe().loc[['min', '50%', 'max']] * 100).round(1).to_string())
    R.to_csv('/home/claude/trading-backtests/results/leaps_2008_model_runs.csv', index=False)
