"""Queue items 5 (Shiv Singh 50-EMA pullback after volume spikes) and 6 (Leos Mikulka trend template + tight-base
breakout). Daily OHLCV, point-in-time S&P 500 members (2021-08..2026-11 after warm-up), portfolio simulation."""
import numpy as np, pandas as pd
O, H, L, C, V = (pd.read_pickle(f'd_{k}.pkl') for k in 'ohlcv')
mem = pd.read_csv('../../sp500/S&P 500 Historical Components & Changes (Updated).csv', parse_dates=['date']).set_index('date')
idx = C.index
_mdates = mem.index
def is_member_matrix():
    m = pd.DataFrame(False, index=idx, columns=C.columns)
    for i, t in enumerate(idx):
        row = mem[_mdates <= t].iloc[-1].tickers.split(',') if (_mdates <= t).any() else []
        cols = [c for c in row if c in m.columns]
        m.iloc[i, [m.columns.get_loc(c) for c in cols]] = True
    return m
MEM = is_member_matrix()
EMA50 = C.ewm(span=50, adjust=False).mean()
SMA20, SMA50, SMA150, SMA200 = (C.rolling(n).mean() for n in (20, 50, 150, 200))
HI252 = C.rolling(252, min_periods=200).max(); VAVG50 = V.rolling(50).mean()
SPY = C['SPY']; SPY200 = SPY.rolling(200).mean()

def signals_ema(min_spikes=3, vol_mult=2.0, near_high=0.10, window=10, trig_days=5, use_vol=True):
    spike = (V > vol_mult*VAVG50.shift(1)).rolling(15).sum() >= min_spikes if use_vol else pd.DataFrame(True, index=idx, columns=C.columns)
    setup = spike & (C >= (1-near_high)*HI252) & (C > EMA50)          # volume-shocker stock in an uptrend near highs
    armed = setup.rolling(window, min_periods=1).max().astype(bool)      # within 2 weeks after the setup
    touch = (L <= EMA50) & (L.shift(1) > EMA50.shift(1)) & armed.shift(1, fill_value=False)
    out = []
    T = touch.values; Hh, Ll, Cc = H.values, L.values, C.values
    for j in range(C.shape[1]):
        for i in np.where(T[:, j])[0]:
            lo = Ll[i, j]
            for k in range(i+1, min(i+1+trig_days, len(idx)-1)):
                lo = min(lo, Ll[k, j])
                if Cc[k, j] > Hh[k-1, j]:                                # confirming close above prior day's high
                    out.append((k, j, lo*0.999)); break
    return out, 'ema50'

def signals_vcp(base_range=0.08, near_high=0.25, breakout_vol=None, stop_pct=0.04):
    tt = (C > SMA50) & (SMA50 > SMA150) & (SMA150 > SMA200) & (SMA200 > SMA200.shift(21)) & (C >= (1-near_high)*HI252) & (C > 10)
    rng10 = (H.rolling(10).max() - L.rolling(10).min())/C
    tight = (rng10 < base_range) & (V.rolling(10).mean() < VAVG50)
    brk = C > H.rolling(20).max().shift(1)
    sig = tt & tight.shift(1, fill_value=False) & brk
    if breakout_vol: sig &= V > breakout_vol*VAVG50.shift(1)
    out = [(i, j, None) for i, j in zip(*np.where(sig.values))]
    return out, ('sma20', stop_pct)

def simulate(sigs, trail, risk=0.01, max_pos=10, max_new=3, cost=0.0005, regime=False, partial=True,
             start='2021-08-20', end='2026-11-27', st_tax=0.35, lt_tax=0.214):
    trail_kind = trail if isinstance(trail, str) else trail[0]; stop_pct = None if isinstance(trail, str) else trail[1]
    TR = EMA50 if trail_kind == 'ema50' else SMA20
    by_day = {}
    for i, j, stop in sigs:
        if MEM.iat[i, j]: by_day.setdefault(i, []).append((j, stop))
    s0, s1 = idx.searchsorted(pd.Timestamp(start)), idx.searchsorted(pd.Timestamp(end), side='right') - 1
    cash, eq_hist, pos, trades = 1.0, [], {}, []
    Ov, Hv, Lv, Cv, TRv = O.values, H.values, L.values, C.values, TR.values
    pending = []
    for d in range(s0, s1+1):
        # 1) execute pending entries at today's open
        newc = 0
        equity = cash + sum(p['sh']*(Cv[d-1, j] if not np.isnan(Cv[d-1, j]) else p['entry']) for j, p in pos.items())
        for j, stop in pending:
            if len(pos) >= max_pos or newc >= max_new or j in pos: continue
            px = Ov[d, j]
            if np.isnan(px): continue
            st = stop if stop is not None else px*(1-stop_pct)
            if st >= px: continue
            r_ps = px - st; sh = min(risk*equity/r_ps, 0.20*equity/px, cash/(px*(1+cost)))
            if sh <= 0: continue
            cash -= sh*px*(1+cost); pos[j] = dict(sh=sh, sh0=sh, entry=px, stop=st, R=r_ps, d0=d, half=False, realized=0.0, exitflag=False)
            newc += 1
        pending = []
        # 2) manage open positions through today's bar
        for j in list(pos):
            p = pos[j]; o, h, l, c = Ov[d, j], Hv[d, j], Lv[d, j], Cv[d, j]
            if np.isnan(c):
                c_last = Cv[:d, j][~np.isnan(Cv[:d, j])][-1]; cash += p['sh']*c_last*(1-cost)
                p['realized'] += p['sh']*(c_last*(1-cost) - p['entry']); trades.append((j, p, d, 'nodata')); del pos[j]; continue
            if p['exitflag'] and d > p['d0']:                         # trail exit signalled at prior close
                cash += p['sh']*o*(1-cost); p['realized'] += p['sh']*(o*(1-cost) - p['entry']*(1+cost)); trades.append((j, p, d, 'trail')); del pos[j]; continue
            if l <= p['stop']:
                fill = min(o, p['stop']); cash += p['sh']*fill*(1-cost); p['realized'] += p['sh']*(fill*(1-cost) - p['entry']*(1+cost))
                trades.append((j, p, d, 'stop' if not p['half'] else 'be')); del pos[j]; continue
            tgt = p['entry'] + 2*p['R']
            if partial and not p['half'] and h >= tgt:
                fill = max(o, tgt); q = p['sh']/2; cash += q*fill*(1-cost); p['realized'] += q*(fill*(1-cost) - p['entry']*(1+cost))
                p['sh'] -= q; p['half'] = True; p['stop'] = max(p['stop'], p['entry'])
            if c < TRv[d, j] and (p['half'] or not partial):
                p['exitflag'] = True
        # 3) new signals at today's close -> enter tomorrow
        if d in by_day and (not regime or SPY.iat[d] > SPY200.iat[d]):
            cand = by_day[d]
            cand.sort(key=lambda x: -(Cv[d, x[0]]/Cv[d-63, x[0]] if d >= 63 else 0))   # rank by 3-month strength
            pending = cand
        eq_hist.append((idx[d], cash + sum(p['sh']*Cv[d, j] for j, p in pos.items() if not np.isnan(Cv[d, j])), len(pos)))
    nav = pd.DataFrame(eq_hist, columns=['date', 'nav', 'n']).set_index('date')
    tr = pd.DataFrame([dict(tkr=C.columns[j], entry_date=idx[p['d0']], exit_date=idx[d], R=p['realized']/(p['sh0']*p['R']),
                            ret=p['realized']/(p['sh0']*p['entry']), pnl=p['realized'], why=w) for j, p, d, w in trades])
    return nav, tr

def report(nav, tr, label, st_tax=0.35, lt_tax=0.214):
    yrs = (nav.index[-1]-nav.index[0]).days/365.25
    cagr = (nav.nav.iloc[-1]/nav.nav.iloc[0])**(1/yrs) - 1
    # after-tax: tax each calendar year's realised P&L (all short-term unless held > 365d)
    eq = 1.0; carry = 0.0
    tr = tr.assign(y=tr.exit_date.dt.year, lt=(tr.exit_date - tr.entry_date).dt.days > 365)
    years = sorted(set(nav.index.year))
    for y in years:
        g = nav.nav[nav.index.year == y]; prev = nav.nav[nav.index.year < y]
        ry = g.iloc[-1]/(prev.iloc[-1] if len(prev) else g.iloc[0])
        start_nav = prev.iloc[-1] if len(prev) else g.iloc[0]
        gain = tr[tr.y == y].pnl.sum()/start_nav*nav.nav.iloc[0] if len(tr) else 0   # realised P&L as fraction of year-start NAV
        gain = tr[tr.y == y].pnl.sum()/start_nav + carry
        tax = max(gain, 0)*st_tax; carry = min(gain, 0)
        eq *= ry*(1 - tax)
    aft = eq**(1/yrs) - 1
    dd = (1 - nav.nav/nav.nav.cummax()).max()
    spy = SPY.loc[nav.index[0]:nav.index[-1]]; spy_c = (spy.iloc[-1]/spy.iloc[0])**(1/yrs) - 1 + 0.013
    m = nav.nav.resample('ME').last().pct_change().dropna().values; rng = np.random.default_rng(0); mc = []
    for _ in range(4000):
        x = np.cumprod(1 + rng.choice(m, len(m))); mc.append((1 - x/np.maximum.accumulate(x)).max())
    w = tr[tr.R > 0]; l = tr[tr.R <= 0]
    return dict(label=label, trades=len(tr), win=round(100*len(w)/max(len(tr), 1), 1), avgR_win=round(w.R.mean(), 2), avgR_loss=round(l.R.mean(), 2),
                expR=round(tr.R.mean(), 3), ciR=round(1.96*tr.R.std()/np.sqrt(len(tr)), 3), avg_days=round((tr.exit_date-tr.entry_date).dt.days.mean(), 1),
                cagr=round(100*cagr, 1), cagr_after_tax=round(100*aft, 1), spy_TR=round(100*spy_c, 1), spy_after_tax=round(100*(spy_c-0.003), 1),
                maxdd=round(100*dd, 1), mc1_dd=round(100*np.percentile(mc, 99), 1), avg_pos=round(nav.n.mean(), 1), kill20='breached' if dd > 0.2 else 'ok')
