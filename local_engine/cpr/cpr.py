"""Queue item 1 - Weekly CPR + Supertrend(10,3) + SMA(21) directional credit spread (Vineet Mehra).
DAILY-BAR PROXY with Black-Scholes prices from VIX (no hourly history / no historical chains available).
Signal + entry on the first trading day's CLOSE (stand-in for the first-hour candle close).
"""
import numpy as np, pandas as pd, math, sys
from scipy.stats import norm

FOMC = """2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19
2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11
2020-01-29 2020-03-03 2020-03-16 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09""".split()
FOMC = set(pd.to_datetime(FOMC).date)

def load(sym, volmult):
    d = pd.read_csv(f'data/{sym}_daily.csv', parse_dates=['date'])
    v = pd.read_csv('data/VIX_daily.csv', parse_dates=['date'])
    for bad in ['2023-01-09', '2023-11-02', '2025-05-07']:          # known bad prints -> neighbour average
        i = v.index[v.date == bad][0]; v.loc[i, 'vix'] = (v.vix[i-1] + v.vix[i+1]) / 2
    d = d.merge(v, on='date', how='left'); d['vix'] = d.vix.ffill()
    d['iv'] = d.vix / 100 * volmult
    # Supertrend(10,3), Wilder ATR
    tr = np.maximum(d.h - d.l, np.maximum((d.h - d.c.shift()).abs(), (d.l - d.c.shift()).abs())).fillna(d.h - d.l)
    atr = tr.ewm(alpha=1/10, adjust=False).mean()
    hl2 = (d.h + d.l) / 2; ub = hl2 + 3*atr; lb = hl2 - 3*atr
    fu, fl, st, up = ub.copy(), lb.copy(), np.zeros(len(d)), np.ones(len(d), bool)
    for i in range(1, len(d)):
        fu[i] = ub[i] if (ub[i] < fu[i-1] or d.c[i-1] > fu[i-1]) else fu[i-1]
        fl[i] = lb[i] if (lb[i] > fl[i-1] or d.c[i-1] < fl[i-1]) else fl[i-1]
        if up[i-1]: up[i] = not (d.c[i] < fl[i])
        else:       up[i] = d.c[i] > fu[i]
        st[i] = fl[i] if up[i] else fu[i]
    d['st'], d['st_up'] = st, up
    d['sma21'] = d.c.rolling(21).mean()
    d['wk'] = d.date.dt.to_period('W-SUN')
    return d

def bs(S, K, T, s, r, q, call):
    T = max(T, 0.5/365); s = max(s, 0.03)
    d1 = (math.log(S/K) + (r - q + s*s/2)*T) / (s*math.sqrt(T)); d2 = d1 - s*math.sqrt(T)
    if call: return S*math.exp(-q*T)*norm.cdf(d1) - K*math.exp(-r*T)*norm.cdf(d2)
    return K*math.exp(-r*T)*norm.cdf(-d2) - S*math.exp(-q*T)*norm.cdf(-d1)

def ivK(atm, S, K, slope):            # sticky-moneyness skew: OTM puts richer, OTM calls cheaper
    return atm * min(2.5, max(0.6, 1 - slope*math.log(K/S)))

def rate(dt):                          # rough T-bill path
    y = dt.year
    return {2018: .02, 2019: .021, 2020: .005, 2021: .0005, 2022: .02, 2023: .05, 2024: .05, 2025: .042, 2026: .037}[y]

def spread_val(S, Ks, Kl, T, atm, call, r, q, slope):
    return bs(S, Ks, T, ivK(atm, S, Ks, slope), r, q, call) - bs(S, Kl, T, ivK(atm, S, Kl, slope), r, q, call)

def run(sym='SPY', volmult=0.85, slope=8.0, slip=0.02, filters=(), intraday_stop=False,
        mode='signal', bench_otm=None, start='2018-01-01', end='2026-11-28', stop_mult=1.7, half=True):
    q = 0.013 if sym == 'SPY' else 0.006
    d = load(sym, volmult)
    weeks = [g for _, g in d.groupby('wk')]
    cprw_hist, trades, nweeks = [], [], 0
    for wi in range(2, len(weeks)):
        g, pw, ppw = weeks[wi], weeks[wi-1], weeks[wi-2]
        H, L, C = pw.h.max(), pw.l.min(), pw.c.iloc[-1]
        P = (H+L+C)/3; BC = (H+L)/2; TC = 2*P - BC; top, bot = max(TC, BC), min(TC, BC)
        R1, S1 = 2*P - L, 2*P - H
        cprw = (top-bot)/P; cprw_hist.append(cprw)
        if g.date.iloc[0] < pd.Timestamp(start) or g.date.iloc[0] > pd.Timestamp(end): continue
        if len(g) < 3: continue
        nweeks += 1
        e = g.iloc[0]; S = e.c
        # previous week's own R1/S1 (for overstretch filter)
        pH, pL, pC = ppw.h.max(), ppw.l.min(), ppw.c.iloc[-1]; pP = (pH+pL+pC)/3
        pR1, pS1 = 2*pP - pL, 2*pP - pH
        if mode == 'bench':                       # unfiltered: bull put every week at a fixed OTM %
            side = 'put'
        else:
            bull = S > top and e.st_up and S > e.sma21
            bear = S < bot and (not e.st_up) and S < e.sma21
            if not (bull or bear): continue       # inside CPR or conflicting signals -> no trade
            side = 'put' if bull else 'call'
            if 'narrow' in filters:
                hist = cprw_hist[-53:-1]
                if len(hist) >= 20 and cprw < np.percentile(hist, 20): continue
            if 'r1gap' in filters and (R1 - L)/S < 0.02: continue
            if 'fomc' in filters and any(x.date() in FOMC for x in g.date): continue
            if 'stretch' in filters:
                if side == 'put' and C > pR1: continue
                if side == 'call' and C < pS1: continue
        w = max(1, round(0.01*S))
        if side == 'put':
            Ks = math.floor(S*(1-bench_otm)) if mode == 'bench' else math.floor(max(e.st, P))
            Kl = Ks - w; call = False
        else:
            Ks = math.ceil(min(e.st, P)); Kl = Ks + w; call = True
        exp_day = g.date.iloc[-1]                 # weekly expiry = last trading day of the week
        r = rate(e.date)
        T0 = ((exp_day - e.date).days + 0.25)/365
        credit = spread_val(S, Ks, Kl, T0, e.iv, call, r, q, slope) - 2*slip
        if credit <= 0.05: continue
        qty_open, pnl, exit_reason, half_done = 1.0, 0.0, 'thu', False
        mgmt_days = g.iloc[1:-1]                  # manage on closes through the day before expiry
        for k, (_, x) in enumerate(mgmt_days.iterrows()):
            T = ((exp_day - x.date).days + 0.25)/365
            last = (k == len(mgmt_days)-1)
            if intraday_stop:                     # pessimistic: mark at the adverse extreme of the day
                Sx = x.l if not call else x.h
                vx = spread_val(Sx, Ks, Kl, T, x.iv, call, r, q, slope) + 2*slip
                if vx >= stop_mult*credit:
                    vx = min(vx, w); pnl += qty_open*(credit - vx); qty_open = 0; exit_reason = 'stop'; break
            v = min(spread_val(x.c, Ks, Kl, T, x.iv, call, r, q, slope) + 2*slip, w)
            if v >= stop_mult*credit:
                pnl += qty_open*(credit - v); qty_open = 0; exit_reason = 'stop'; break
            if half and not half_done and v <= 0.5*credit:
                pnl += 0.5*(credit - v); qty_open -= 0.5; half_done = True
            if last:
                pnl += qty_open*(credit - v); qty_open = 0
        if qty_open > 0:                          # 3-day week edge case: settle at expiry intrinsic
            Sx = g.c.iloc[-1]
            intr = max(0, (Ks - Sx) if not call else (Sx - Ks)) - max(0, (Kl - Sx) if not call else (Sx - Kl))
            pnl += qty_open*(credit - min(intr, w)); exit_reason = 'expiry'
        risk = w - credit
        trades.append(dict(date=e.date, side=side, S=S, Ks=Ks, Kl=Kl, w=w, otm=abs(Ks/S-1), credit=credit,
                           pnl=pnl*100, risk=risk*100, R=pnl/risk, half=half_done, exit=exit_reason))
    return pd.DataFrame(trades), nweeks

def stats(t, nweeks, label=''):
    if len(t) == 0: return dict(label=label, trades=0)
    w = t[t.pnl > 0]; l = t[t.pnl <= 0]
    eq = t.pnl.cumsum(); dd = (eq.cummax().clip(lower=0) - eq).max()
    years = (t.date.max() - t.date.min()).days/365.25
    return dict(label=label, weeks=nweeks, trades=len(t), trade_pct=round(100*len(t)/nweeks), puts=(t.side == 'put').sum(),
                win=round(100*len(w)/len(t), 1), be_win=round(100*(-l.pnl.mean())/(w.pnl.mean()-l.pnl.mean()), 1) if len(l) and len(w) else None,
                avg_win=round(w.pnl.mean(), 1), avg_loss=round(l.pnl.mean(), 1) if len(l) else 0,
                exp=round(t.pnl.mean(), 1), ci=round(1.96*t.pnl.std()/math.sqrt(len(t)), 1),
                avgR=round(t.R.mean(), 3), ciR=round(1.96*t.R.std()/math.sqrt(len(t)), 3),
                total=round(t.pnl.sum()), worst=round(t.pnl.min()), worstR=round(t.R.min(), 2), maxdd=round(dd),
                avg_credit=round(100*t.credit.mean(), 1), avg_risk=round(t.risk.mean()), med_otm=round(100*t.otm.median(), 2),
                stops=(t.exit == 'stop').sum())

if __name__ == '__main__':
    t, n = run()
    print(pd.Series(stats(t, n, 'base')))
    print(t.tail(10))
