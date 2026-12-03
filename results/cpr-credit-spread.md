# Backtest — Weekly CPR + Supertrend + 21-SMA credit spread (queue item 1)

*Run 2026-12-02. Daily-bar proxy, Black-Scholes prices from VIX. Verdict: **Failed**. Full write-up is on the Notion card (YouTube Strategy Library). Raw output, then code, below.*


## UPDATE: QuantConnect real-chain run (real SPY minute data + real weekly option quotes): confirms Failed

Jan 2018 to Sep 3, 2026. Combo orders filled at bid/ask. QuantConnect fees ≈ $0.56 per contract. Filters off. Risk 2% per week. Algorithm: `claude/qc/cpr_credit_spread_qc.py`.

| Slice | Trades | Win % | Break-even % | Avg win $/spread | Avg loss $/spread | Expectancy $/spread (95% CI) | Avg R |
|---|---|---|---|---|---|---|---|
| All | 332 | 56.9 | 63.3 | +52.7 | −90.9 | **−9.16 ± 9.01** | −0.027 |
| Bull puts | 217 | 62.7 | 64.8 | +45.8 | −84.4 | −2.80 ± 9.67 | −0.005 |
| Bear calls | 115 | 46.1 | 58.6 | +70.4 | −99.5 | **−21.18 ± 18.40** | −0.067 |
| 2018–22 | 195 | 59.0 | 63.4 | +39.4 | −68.3 | −4.77 ± 8.49 | −0.019 |
| 2023–26 | 137 | 54.0 | 62.0 | +73.4 | −119.7 | −15.41 ± 18.18 | −0.038 |

- **Account:** −14.1% over 8.7 years (CAGR −1.7%), max drawdown 18.1%. SPY returned about 13%/yr.
- **P&L by year ($):** 2018 +1,053, 2019 −628, 2020 −4,804, 2021 −744, 2022 −1,850, 2023 −746, 2024 −7,073, 2025 +999, 2026 +194.
- **Exits:** 197 closed the day before expiry, 134 stopped out, 1 assigned (a 2019 Wednesday-expiry trade; −$1,224 added back to its P&L).
- **Robinhood-cost estimate:** about −$7 per spread overall, bull puts about −$1 per spread (break-even).
- **The proxy matched:** −$11.8 ± 12.3 per spread, 63% vs 70.5% win rate needed, with calls worst.

## Output
```
                                              weeks  trades  puts   win  be_win  avg_win  avg_loss   exp    ci   avgR    ciR  total  worst  maxdd  avg_credit  avg_risk  med_otm  stops
label                                                                                                                                                                                  
A base (SPY, rules as written)                  465     234   182  62.8    70.5     45.3    -108.3 -11.8  12.3 -0.033  0.031  -2769   -437   3480        69.2       382     1.05     80
B +narrow filter                                465     187   143  62.0    70.3     42.1     -99.6 -11.7  12.6 -0.035  0.033  -2195   -354   2571        65.7       379     1.09     65
B +r1gap filter                                 465     171   127  63.2    70.2     43.6    -102.9 -10.4  13.5 -0.036  0.035  -1774   -354   2309        65.3       386     1.16     58
B +fomc filter                                  465     195   152  64.6    70.0     43.4    -101.4  -7.8  12.8 -0.019  0.031  -1529   -359   2015        66.5       383     1.07     62
B +stretch filter                               465     105    80  65.7    70.4     50.7    -120.5  -8.0  20.2 -0.018  0.049   -838   -437   1754        77.1       377     0.87     35
C all 4 filters                                 465      46    31  63.0    73.1     38.8    -105.6 -14.6  26.6 -0.030  0.063   -670   -354    801        65.0       370     1.09     17
D base, intraday stop (pessimistic)             465     234   182  44.9    70.1     47.7    -111.7 -40.2  13.4 -0.105  0.034  -9400   -549   9492        69.2       382     1.05    129
E base, slip 0                                  465     236   182  66.5    68.8     50.1    -110.5  -3.7  12.4 -0.011  0.032   -866   -429   1997        72.6       377     1.06     69
E base, slip 0.05/leg                           465     229   179  46.3    68.2     43.6     -93.7 -30.1  12.9 -0.080  0.031  -6895   -449   6991        64.5       388     1.05    111
F base, vol x0.75 of VIX                        465     229   179  60.3    73.5     39.7    -110.3 -19.9  12.9 -0.051  0.031  -4563   -464   4714        60.1       391     1.05     86
F base, vol x1.00 of VIX                        465     238   182  65.5    68.1     50.1    -107.1  -4.0  11.9 -0.012  0.032   -963   -399   2072        81.3       368     1.06     70
G no stop (hold to Thu)                         465     234   182  72.2    77.8     45.7    -159.9 -11.4  15.0 -0.032  0.040  -2671   -472   3897        69.2       382     1.05      0
G no half-close                                 465     234   182  61.5    70.3     47.0    -111.4 -14.0  12.9 -0.038  0.032  -3264   -437   3917        69.2       382     1.05     80
H benchmark: bull put every week @ 0.94% OTM    465     465   465  62.8    68.5     47.7    -103.7  -8.6   8.3 -0.023  0.022  -4014   -445   4049        69.3       379     1.04    153
I in-sample 2018-2022                           261     127    98  62.2    71.5     32.2     -80.5 -10.4  11.9 -0.032  0.039  -1323   -261   1429        51.2       301     1.16     43
I holdout 2023-2026                             204     107    84  63.6    70.2     60.5    -142.6 -13.5  23.1 -0.033  0.049  -1446   -437   2090        90.5       478     0.91     37
J QQQ base (VIX x1.2 proxy)                     465     234   183  53.8    72.1     34.9     -90.3 -22.9  10.9 -0.077  0.033  -5350   -339   5409        56.4       325     1.42     99
J QQQ all 4 filters                             465      47    36  51.1    84.2     24.2    -129.3 -50.9  30.3 -0.135  0.078  -2394   -290   2398        65.2       348     1.48     20

By side (base):
        n   win   exp   total
side                         
call   52  46.2 -40.7 -2113.9
put   182  67.6  -3.6  -655.1

By year $ (base / all-filters / benchmark):
      A base (SPY, rules as written)  C all 4 filters  H benchmark: bull put every week @ 0.94% OTM
yr                                                                                                 
2018                          -178.0             95.0                                        -858.0
2019                          -199.0            -76.0                                         221.0
2020                            82.0            -33.0                                        -341.0
2021                          -166.0           -191.0                                         659.0
2022                          -863.0           -146.0                                       -1120.0
2023                          -154.0            118.0                                        -559.0
2024                         -1177.0            -11.0                                        -625.0
2025                          -120.0             80.0                                        -482.0
2026                             4.0           -508.0                                        -910.0

SPY buy-and-hold 2018-01-02..2026-12-01: ~13.4%/yr incl. divs, ~13.1% after div tax (LTCG deferred)
Sizing (risk f of equity per trade; after-tax = 35% ST rate yearly):
  A base (SPY, rules as written)         f=0.02  pre-tax CAGR  -1.74%  after-tax  -1.74%  maxDD  17.2% (x2 haircut  34.4%)  halved-return CAGR  -0.87%  MC 1% worst DD  29.3%
  A base (SPY, rules as written)         f=0.10  pre-tax CAGR  -9.02%  after-tax  -9.02%  maxDD  63.1% (x2 haircut 126.2%)  halved-return CAGR  -4.42%  MC 1% worst DD  83.6%
  A base (SPY, rules as written)         f=0.25  pre-tax CAGR -23.57%  after-tax -23.57%  maxDD  93.6% (x2 haircut 187.3%)  halved-return CAGR -11.37%  MC 1% worst DD  99.2%
  C all 4 filters                        f=0.02  pre-tax CAGR  -0.33%  after-tax  -0.36%  maxDD   3.8% (x2 haircut   7.7%)  halved-return CAGR  -0.16%  MC 1% worst DD  10.2%
  C all 4 filters                        f=0.10  pre-tax CAGR  -1.72%  after-tax  -1.88%  maxDD  18.4% (x2 haircut  36.9%)  halved-return CAGR  -0.83%  MC 1% worst DD  42.2%
  C all 4 filters                        f=0.25  pre-tax CAGR  -4.73%  after-tax  -5.08%  maxDD  42.3% (x2 haircut  84.5%)  halved-return CAGR  -2.19%  MC 1% worst DD  76.2%
  D base, intraday stop (pessimistic)    f=0.02  pre-tax CAGR  -5.41%  after-tax  -5.41%  maxDD  39.2% (x2 haircut  78.3%)  halved-return CAGR  -2.73%  MC 1% worst DD  50.0%
  D base, intraday stop (pessimistic)    f=0.10  pre-tax CAGR -24.93%  after-tax -24.93%  maxDD  92.3% (x2 haircut 184.6%)  halved-return CAGR -13.12%  MC 1% worst DD  97.1%
  D base, intraday stop (pessimistic)    f=0.25  pre-tax CAGR -53.30%  after-tax -53.30%  maxDD  99.9% (x2 haircut 199.8%)  halved-return CAGR -30.38%  MC 1% worst DD 100.0%
  J QQQ all 4 filters                    f=0.02  pre-tax CAGR  -1.48%  after-tax  -1.48%  maxDD  12.0% (x2 haircut  24.1%)  halved-return CAGR  -0.74%  MC 1% worst DD  20.7%
  J QQQ all 4 filters                    f=0.10  pre-tax CAGR  -7.37%  after-tax  -7.37%  maxDD  48.3% (x2 haircut  96.5%)  halved-return CAGR  -3.69%  MC 1% worst DD  69.5%
  J QQQ all 4 filters                    f=0.25  pre-tax CAGR -18.29%  after-tax -18.29%  maxDD  82.5% (x2 haircut 164.9%)  halved-return CAGR  -9.20%  MC 1% worst DD  95.6%
                             trades   win  be_win   exp    ci   avgR  total  maxdd
label                                                                             
best case: vol x1.0, slip 0     240  67.1    65.8   2.2  12.3  0.007    521   1345
best + all filters               47  72.3    68.3   6.3  24.4  0.038    298    410
flat skew (slope 0)             236  62.3    69.0 -10.5  12.6 -0.030  -2487   3151
steep skew (slope 12)           232  62.5    72.8 -16.3  13.0 -0.043  -3786   4474
vol x1.15, slip 0.01            240  68.3    64.9   5.6  11.9  0.015   1351   1117
puts only base, best case       182  72.0    66.0   9.3  12.7  0.027   1689    638
```

## cpr.py
```python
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
```

## cpr_report.py
```python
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
```
