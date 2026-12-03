"""Queue item 2 - Saddam Shaik momentum: top 15 by avg 1/3/6/12-month return, hold until rank > 30,
regime + breadth filter on new entries, 15% hard / 20% trailing stop. US: point-in-time S&P 500, weekly bars,
dividend-adjusted. Survivorship: delisted names Robinhood doesn't carry are missing (bias favours the strategy)."""
import numpy as np, pandas as pd, math
C = pd.read_pickle('w_close.pkl'); H = pd.read_pickle('w_high.pkl'); L = pd.read_pickle('w_low.pkl')
C = C[C.index <= '2026-11-23']
mem = pd.read_csv('../../sp500/S&P 500 Historical Components & Changes (Updated).csv', parse_dates=['date']).set_index('date')
def members(dt):
    return set(mem[mem.index <= dt].iloc[-1].tickers.split(','))
stocks = [c for c in C.columns if c not in ('SPY', 'QQQ', 'GLD', 'TLT', 'IEF')]
ma40, ma10 = C.rolling(40, min_periods=40).mean(), C.rolling(10, min_periods=10).mean()
hi52 = C.rolling(52, min_periods=40).max()
def score_avg(i):
    r = [C.iloc[i]/C.iloc[i-k] - 1 for k in (4, 13, 26, 52)]
    return sum(r)/4
def score_121(i):
    return C.iloc[i-4]/C.iloc[i-52] - 1
# monthly RSI(14) on month-end closes (as of each week, using the last completed month)
mclose = C.resample('ME').last()
d = mclose.diff(); up = d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
mrsi = 100 - 100/(1 + up/dn)
RATE = {2016: .003, 2017: .009, 2018: .019, 2019: .021, 2020: .004, 2021: .0005, 2022: .02, 2023: .05, 2024: .05, 2025: .042, 2026: .037}

def run(top=15, out_rank=30, regime=True, stops=True, entry_filters=True, score='avg', cost=0.0010,
        start='2017-06-01', end='2026-11-30', st_tax=0.35, lt_tax=0.214):
    idx = C.index; weeks = [i for i, t in enumerate(idx) if t >= pd.Timestamp(start) and t <= pd.Timestamp(end) and i >= 53]
    cash, pos = 1.0, {}          # pos: tkr -> dict(sh, entry, peak, edate)
    nav, trades, rebal_weeks = [], [], set()
    for i in weeks:            # first week of each month = rebalance
        if i == weeks[0] or idx[i].month != idx[i-1].month: rebal_weeks.add(i)
    for i in weeks:
        t = idx[i]
        cash *= (1 + RATE[t.year]/52)
        # mid-month stops on weekly lows
        for k in list(pos):
            p = pos[k]; px = C[k].iloc[i]
            if np.isnan(px):                               # delisted / data ends -> exit at last close
                last = C[k].iloc[:i].dropna().iloc[-1]; cash += p['sh']*last*(1-cost)
                trades.append((k, p['edate'], t, p['entry'], last, 'nodata')); del pos[k]; continue
            if stops:
                stop = max(p['entry']*0.85, p['peak']*0.80)
                if L[k].iloc[i] <= stop:
                    fill = min(stop, H[k].iloc[i]) if not np.isnan(H[k].iloc[i]) else stop
                    cash += p['sh']*fill*(1-cost); trades.append((k, p['edate'], t, p['entry'], fill, 'stop')); del pos[k]; continue
            p['peak'] = max(p['peak'], H[k].iloc[i] if not np.isnan(H[k].iloc[i]) else px)
        if i in rebal_weeks:
            m = [s for s in members(t) if s in C.columns and not np.isnan(C[s].iloc[i]) and not np.isnan(C[s].iloc[i-52])]
            sc = (score_avg(i) if score == 'avg' else score_121(i))[m].dropna().sort_values(ascending=False)
            rank = {s: r+1 for r, s in enumerate(sc.index)}
            for k in list(pos):                            # rank-buffer exits
                if rank.get(k, 10**6) > out_rank:
                    px = C[k].iloc[i]; cash += pos[k]['sh']*px*(1-cost)
                    trades.append((k, pos[k]['edate'], t, pos[k]['entry'], px, 'rank')); del pos[k]
            spy = C['SPY'].iloc[i]
            breadth_bad = (C[m].iloc[i] < ma10[m].iloc[i]).mean() > 0.5
            allow = not regime or (spy > ma40['SPY'].iloc[i] and not breadth_bad)
            if allow and len(pos) < top:
                navnow = cash + sum(p['sh']*C[k].iloc[i] for k, p in pos.items())
                last_m = mrsi.index[mrsi.index < t]
                for s in sc.index:
                    if len(pos) >= top: break
                    if s in pos or rank[s] > top: continue
                    px = C[s].iloc[i]
                    if entry_filters:
                        rs = mrsi[s].loc[last_m[-1]] if len(last_m) else np.nan
                        if not (px > ma40[s].iloc[i] and 50 <= rs <= 70 and px >= 0.8*hi52[s].iloc[i]): continue
                    alloc = min(navnow/top, cash)
                    if alloc <= 0: break
                    sh = alloc*(1-cost)/px; cash -= alloc
                    pos[s] = dict(sh=sh, entry=px, peak=px, edate=t)
        nav.append((t, cash + sum(p['sh']*C[k].iloc[i] for k, p in pos.items()), len(pos)))
    navs = pd.DataFrame(nav, columns=['date', 'nav', 'n']).set_index('date')
    tr = pd.DataFrame(trades, columns=['tkr', 'entry_date', 'exit_date', 'entry', 'exit', 'why'])
    tr['ret'] = tr.exit/tr.entry*(1-cost)/(1+cost) - 1; tr['days'] = (tr.exit_date - tr.entry_date).dt.days
    # after-tax NAV: tax realised gains yearly (ST < 365d, LT otherwise), losses offset, carry forward
    return navs, tr

def after_tax_cagr(navs, tr, st=0.35, lt=0.214):
    """Approximate: tax each year's net realised gains on the weight traded (equal-weight 1/15 slots)."""
    yrs = (navs.index[-1] - navs.index[0]).days/365.25
    pre = (navs.nav.iloc[-1]/navs.nav.iloc[0])**(1/yrs) - 1
    tr = tr.assign(y=tr.exit_date.dt.year, st=tr.days < 365)
    nav_y = navs.nav.resample('YE').last(); nav_y0 = navs.nav.resample('YE').first()
    eq, carry_st, carry_lt = 1.0, 0, 0
    for y in sorted(set(navs.index.year)):
        gy = navs.nav[navs.index.year == y]; ry = gy.iloc[-1]/gy.iloc[0] if y == navs.index[0].year else gy.iloc[-1]/navs.nav[navs.index.year == y-1].iloc[-1]
        g = tr[tr.y == y]; w = 1/15
        gst = (g[g.st].ret*w).sum() + carry_st; glt = (g[~g.st].ret*w).sum() + carry_lt
        tax = max(gst, 0)*st + max(glt, 0)*lt
        carry_st, carry_lt = min(gst, 0), min(glt, 0)
        eq *= ry; eq *= (1 - tax)
    return pre, eq**(1/yrs) - 1

def dd(series):
    return (1 - series/series.cummax()).max()
