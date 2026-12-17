"""When did each Ravish leg work? Join trades with market conditions at entry (previous close):
VIX, VIX / SPY 20-day realized vol (implied vs actual), SPY vs its 200-day, VIX change over the trade week."""
import json, glob, numpy as np, pandas as pd
vix, spy = {}, None
for f in glob.glob('/home/claude/env/*.txt'):
    d = json.load(open(f))
    for r in d['data']['results']:
        if r.get('symbol') == 'VIX':
            for b in r['bars']:
                if not b.get('interpolated'):
                    vix[b['begins_at'][:10]] = float(b['close_value'])
        elif r.get('symbol') == 'SPY':
            spy = pd.Series({b['begins_at'][:10]: float(b['close_price']) for b in r['bars'] if not b.get('interpolated')})
V = pd.Series(vix); V.index = pd.to_datetime(V.index); V = V.sort_index()
S = spy; S.index = pd.to_datetime(S.index); S = S.sort_index()
rv20 = np.log(S).diff().rolling(20).std() * np.sqrt(252) * 100
ma200 = S.rolling(200).mean()
M = pd.DataFrame({'vix': V, 'spy': S, 'rv20': rv20, 'ma200': ma200}).ffill().dropna()
T = pd.read_csv('results/qc_ravish_weekly3_trades.csv')
T['d'] = pd.to_datetime(T.entry.str[:10])
T['capR'] = T.pnl_R.clip(lower=-1)
prev = M.shift(1)
X = prev.reindex(T.d, method='ffill').reset_index(drop=True)
T = pd.concat([T, X], axis=1)
T['ivrv'] = T.vix / T.rv20
T['up'] = T.spy > T.ma200
nxt = M.reindex(T.d + pd.Timedelta(days=7), method='ffill').reset_index(drop=True)
T['vix_chg'] = nxt.vix.values - T.vix
T['spy_wk'] = nxt.spy.values / T.spy - 1

def tab(col, bins, labels):
    T['b'] = pd.cut(T[col], bins, labels=labels)
    out = T.pivot_table(index='b', columns='leg', values='capR', aggfunc=['mean', 'count'], observed=True)
    print(f'\n--- by {col} (mean R per trade, losses capped at -1R) ---'); print(out.round(3).to_string())

tab('vix', [0, 15, 20, 25, 99], ['VIX <15', '15-20', '20-25', '25+'])
tab('ivrv', [0, 1.0, 1.25, 1.5, 9], ['IV<=RV', '1.0-1.25', '1.25-1.5', 'IV>1.5xRV'])
print('\n--- SPY vs 200-day at entry ---'); print(T.pivot_table(index='up', columns='leg', values='capR', aggfunc=['mean', 'count']).round(3).to_string())
tab('spy_wk', [-1, -0.02, -0.005, 0.005, 0.02, 1], ['SPY wk < -2%', '-2..-0.5%', 'flat ±0.5%', '+0.5..2%', '> +2%'])
tab('vix_chg', [-99, -2, 0, 2, 99], ['VIX fell >2', 'fell 0-2', 'rose 0-2', 'rose >2'])
best = T[(T.up) & (T.ivrv > 1.25)]
print('\nA when SPY>200d and VIX > 1.25x realized:', len(best[best.leg == 'A']), 'trades, mean', round(best[best.leg == 'A'].capR.mean(), 3), '±', round(1.96 * best[best.leg == 'A'].capR.std() / np.sqrt(len(best[best.leg == 'A'])), 3))
