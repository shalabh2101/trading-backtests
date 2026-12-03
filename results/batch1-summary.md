# Backtest queue — batch 1 results (Face2Face handoff, items 1–8)

*Run 2026-12-02. Each card in the YouTube Strategy Library has the full write-up; this file holds the raw output and code. Item 1's own doc: `claude/backtest-cpr-credit-spread-2026-12-02.md`.*

| # | Strategy | Status | Headline |
|---|---|---|---|
| 1 | Weekly CPR + Supertrend + 21-SMA credit spread (SPY) | Failed | −$11.8 ± 12.3 per trade (model proxy); filters don't flip the sign; calls lose |
| 2 | Saddam momentum top 15 / out at 30 + regime | Failed | 5.5% pre-tax / 4.0% after tax vs SPY 13.4%; pure momentum 11.8% after tax, 52% max drawdown |
| 3 | Value + insider buying (Aditya Sood) | Candidate (blocked) | Needs point-in-time fundamentals and Form 4 data |
| 4 | Vol-targeted SPY/GLD(/TLT) trend rotation | Failed | Best 8.35% after tax vs SPY 11.45%; SPY/GLD equal-risk improves return per unit of risk → a Bucket 1 idea |
| 5 | 50-EMA pullback after volume spikes (Shiv Singh) | Failed | +0.003R, −1.2%/yr |
| 6 | Trend template + tight-base breakout (Leoš) | Failed | −0.115R, −4.7%/yr |
| 7 | 400-DMA regime switch (Rohit) | Failed | Works 2009–26, inverts 2001–08; ties constant exposure after tax |
| 8 | 2DTE ATM straddle as SPY iron fly (Kirubakaran) | Failed | −$79 per trade (model proxy); best case break-even |

**Data traps found**
- Robinhood hourly bars only go back about a year; earlier hourly requests return flat fake bars marked `interpolated`.
- Robinhood `adjustment_type='all'` (dividend-adjusted) is unreliable: it implies AAPL +13%/yr and TLT +1.1%/yr in dividends. Use split-adjusted prices plus known yields.
- Robinhood daily SPY history starts Sep 1999. About 140 delisted or renamed S&P members return not_found (survivorship bias).
- Calls are capped at 50k bars, and in practice at about 40k bars per message (larger responses drop the connection).
- Point-in-time S&P 500 membership: github.com/fja05680/sp500 (cloneable from the workspace).

## Output: mom/out_mom_report.txt
```
                                                                    period  trades   win  avg_win  avg_loss  avg_days  pct_ST  cagr  cagr_after_tax  spy_cagr_TR  spy_after_tax  maxdd  spy_dd  mc1_dd  avg_held  worst_trade    kill20
variant                                                                                                                                                                                                                                
A as written (top15/out30, regime, stops, filters)  2017-06-12..2026-11-23     189  41.3     19.5      -8.4        76      99   5.5             4.0         13.7           13.4   14.3    32.2    28.0       4.2        -15.2        ok
B no buffer (exit when rank>15)                     2017-06-12..2026-11-23     199  45.7     14.1      -7.9        56     100   4.7             3.5         13.7           13.4   12.7    32.2    24.1       3.3        -15.2        ok
C no regime filter                                  2017-06-12..2026-11-23     322  43.2     19.6      -9.0        75      99   8.3             5.5         13.7           13.4   22.8    32.2    46.6       7.1        -15.2  breached
D no stops                                          2017-06-12..2026-11-23     175  46.3     31.9      -8.8       112      95  12.5             9.1         13.7           13.4   45.4    32.2    58.0       5.7        -49.2  breached
E no entry filters (RSI/200d/52wk)                  2017-06-12..2026-11-23     444  41.9     17.4      -9.4        76      99   4.4             2.5         13.7           13.4   32.5    32.2    66.5       9.9        -17.8  breached
F 12-1 momentum score, buffer, regime               2017-06-12..2026-11-23     170  47.6     16.2      -9.4        79      99   4.8             3.7         13.7           13.4    9.7    32.2    23.0       3.9        -15.2        ok
F2 12-1, no regime                                  2017-06-12..2026-11-23     266  51.5     18.2      -9.7        85      99   9.5             6.2         13.7           13.4   15.5    32.2    33.1       6.6        -15.2        ok
G cost 25 bps/side                                  2017-06-12..2026-11-23     189  40.2     19.7      -8.6        76      99   5.1             3.8         13.7           13.4   14.8    32.2    29.1       4.2        -15.4        ok
H in-sample 2017-06..2021                           2017-06-12..2021-12-27      84  41.7     13.4      -8.9        70     100   1.4             1.2         17.3           17.0   11.5    32.2    28.5       3.6        -15.2        ok
H holdout 2022..2026-11                             2022-01-03..2026-11-23     102  41.2     24.9      -8.1        80      99   9.8             7.0         11.0           10.7   12.8    23.4    20.3       4.7        -15.2        ok

Calendar-year returns % (A):
            strategy   SPY
2017-12-31       1.5  10.0
2018-12-31      -2.8  -5.4
2019-12-31       5.5  27.7
2020-12-31       8.0  16.0
2021-12-31      -5.2  27.0
2022-12-31       2.0 -19.5
2023-12-31       7.0  24.3
2024-12-31      20.6  24.5
2025-12-31      13.0  15.4
2026-12-31       4.5   6.6

Exit reasons (A): {'rank': 101, 'stop': 88}
```

## Output: mom/out_mom_pure.txt
```
pure: no stops/regime/filters, top15/out30    trades 412 CAGR 16.2% after-tax 11.8% maxDD 52.5% held 14.1 %ST 96
pure 12-1, no stops/regime/filters            trades 289 CAGR 11.3% after-tax 7.5% maxDD 54.8% held 14.7 %ST 92
pure + regime only                            trades 316 CAGR 12.1% after-tax 8.1% maxDD 51.4% held 11.2 %ST 95
```

## Output: vt/out_vt_report.txt
```
                                                                  cagr_pre_tax  cagr_after_tax   vol  ret_per_vol  maxdd  mc1_dd  avg_invested  turnover/yr    kill20
period                label                                                                                                                                          
full 2008-08..2026-11 SPY buy-and-hold                                   11.84           11.45  19.8         0.58   46.5    56.5            99         0.07  breached
                      SPY vol-target 17% only (no trend)                 10.78            9.13  16.0         0.57   34.0    51.0            90         0.55  breached
                      SPY vol-target 12% only (no trend)                  9.62            7.75  13.3         0.58   28.2    45.0            80         0.88  breached
                      SPY 200d trend only (no vol target)                 9.95            7.69  12.8         0.60   27.6    45.0            79         1.54  breached
                      SPY/GLD risk-budget 17%, trend                      9.37            7.17  10.1         0.71   16.2    36.3            76         2.67        ok
                      SPY/GLD risk-budget 12%, trend                      7.53            5.74   8.1         0.71   11.7    31.4            62         2.13        ok
                      SPY/GLD risk-budget 17%, no trend                  10.40            8.35  11.6         0.72   19.7    42.4            94         1.08        ok
                      SPY/GLD rotate best trending, vol 17%              11.42            8.13  14.7         0.56   24.7    53.6            87         5.07  breached
                      SPY/GLD/TLT risk-budget 17%, trend                  7.56            5.56   8.2         0.68   12.5    32.4            71         3.02        ok
                      SPY/QQQ/GLD/TLT risk-budget 17%, trend              8.81            6.63   9.0         0.74   13.4    31.8            74         2.95        ok
                      SPY/GLD risk-budget 17%, 20d vol                    9.84            6.89  10.5         0.66   16.4    38.9            78         3.80        ok
                      SPY/GLD risk-budget 17%, trend, cost 20bps          8.93            6.85  10.1         0.68   16.5    37.1            76         2.67        ok
holdout 2018..2026    SPY buy-and-hold                                   12.89           12.56  19.1         0.66   34.0    50.3            99         0.12  breached
                      SPY vol-target 17% only (no trend)                  9.93            8.66  17.3         0.50   34.0    50.9            90         0.69  breached
                      SPY vol-target 12% only (no trend)                  8.82            7.13  14.2         0.50   28.2    47.0            79         1.09  breached
                      SPY 200d trend only (no vol target)                 7.47            5.71  13.2         0.43   27.1    47.8            79         2.26  breached
                      SPY/GLD risk-budget 17%, trend                      8.86            6.75  10.9         0.62   16.2    35.3            78         3.35        ok
                      SPY/GLD risk-budget 12%, trend                      7.39            5.61   8.8         0.64   11.5    30.2            64         2.66        ok
                      SPY/GLD risk-budget 17%, no trend                  11.27            9.05  12.6         0.72   19.7    36.2            95         1.25        ok
                      SPY/GLD rotate best trending, vol 17%              10.45            7.41  15.8         0.47   21.7    48.7            87         5.71  breached
                      SPY/GLD/TLT risk-budget 17%, trend                  6.66            4.79   8.9         0.54   12.4    33.7            69         3.53        ok
                      SPY/QQQ/GLD/TLT risk-budget 17%, trend              7.74            5.77   9.7         0.60   13.4    33.0            70         3.28        ok
                      SPY/GLD risk-budget 17%, 20d vol                    9.22            6.45  11.1         0.58   16.4    35.9            80         4.42        ok
                      SPY/GLD risk-budget 17%, trend, cost 20bps          8.32            6.35  10.9         0.58   16.5    36.4            78         3.35        ok
```

## Output: vt/out_dma400.txt
```
SPY 1999-09-15 2026-11-27 6842 | join check 155.85 155.02

Forward SPY return by 400-DMA distance 2001-04-16..2026:
            days  fwd63d%  fwd126d%  fwd252d%  P(252d<0)%
bucket                                                   
below -2%   1305      0.3       1.3       6.0        36.0
within ±2%   404      5.1       7.5      15.3         7.0
+2..8%      1456      3.3       5.9      10.7        14.0
+8..15%     2136      2.1       5.0       9.2        19.0
>+15%       1142      1.5       3.8       8.2        20.0

Forward SPY return by 400-DMA distance 2001-04-16..2008:
            days  fwd63d%  fwd126d%  fwd252d%  P(252d<0)%
bucket                                                   
below -2%    769     -5.1      -7.8      -6.5        62.0
within ±2%    85      3.8       4.9       5.2        21.0
+2..8%       552      2.3       4.3       5.2        16.0
+8..15%      458      1.1       2.1       0.3        35.0
>+15%         76     -1.4      -2.2       4.7         0.0

Forward SPY return by 400-DMA distance 2009-01-01..2026:
            days  fwd63d%  fwd126d%  fwd252d%  P(252d<0)%
bucket                                                   
below -2%    536      8.1      14.3      23.8         0.0
within ±2%   319      5.4       8.2      18.0         3.0
+2..8%       904      3.9       6.9      14.2        12.0
+8..15%     1678      2.4       5.8      11.8        14.0
>+15%       1066      1.7       4.2       8.5        22.0

                                                     cagr  after_tax  maxdd  avg_exp  switches
period          variant                                                                       
full 1994..2026 switch base 50%                      7.22       6.45   53.0       63       136
                  constant 63% (same avg exposure)   6.92       6.45   37.9       63         0
                switch+hysteresis base 50%           7.34       6.30   54.2       69        31
                  constant 69% (same avg exposure)   7.33       6.87   41.0       69         0
                switch base 70%                      8.09       7.47   53.5       78       136
                  constant 78% (same avg exposure)   7.92       7.48   45.4       78         0
                switch+hysteresis base 70%           8.15       7.37   54.2       81        31
                  constant 81% (same avg exposure)   8.15       7.72   47.1       81         0
                SPY 100%                             9.28       8.89   55.4      100         0
1994..2008      switch base 50%                     -1.76      -2.16   48.0       72        45
                  constant 72% (same avg exposure)  -0.08      -0.62   38.4       72         0
                switch+hysteresis base 50%          -2.06      -2.73   49.3       79         7
                  constant 79% (same avg exposure)  -0.47      -0.96   41.6       79         0
                switch base 70%                     -1.73      -2.13   48.5       83        45
                  constant 83% (same avg exposure)  -0.71      -1.19   43.5       83         0
                switch+hysteresis base 70%          -1.92      -2.48   49.3       87         7
                  constant 87% (same avg exposure)  -0.96      -1.41   45.3       87         0
                SPY 100%                            -1.76      -2.14   50.5      100         0
2009..2026      switch base 50%                     11.34       9.99   26.9       60        91
                  constant 60% (same avg exposure)   9.39       8.96   21.3       60         0
                switch+hysteresis base 50%          11.67      10.03   29.4       65        24
                  constant 65% (same avg exposure)  10.09       9.66   23.1       65         0
                switch base 70%                     12.61      11.65   28.7       76        91
                  constant 76% (same avg exposure)  11.44      11.03   26.6       76         0
                switch+hysteresis base 70%          12.80      11.66   31.3       79        24
                  constant 79% (same avg exposure)  11.85      11.44   27.6       79         0
                SPY 100%                            14.41      14.03   34.0      100         0
```

## Output: out_fly.txt
```
                                                         trades   win  be_win  avg_win  avg_loss    exp    ci   avgR  total  worst  maxdd  avg_credit  avg_risk
label                                                                                                                                                          
base: 2% wings, vol .85xVIX, slip .02, close-only stops     427  34.9    54.1      190      -224  -79.4  25.7 -0.191 -33908  -1280  33961         404       485
pessimistic intraday stops                                  427  16.2    57.6      193      -262 -188.2  28.2 -0.439 -80341  -1833  80341         404       485
no stop (hold to expiry)                                    427  46.6    57.7      211      -288  -55.6  28.6 -0.147 -23743   -890  24064         404       485
1% wings                                                    427  30.7    46.5      130      -113  -38.5  14.7 -0.309 -16447   -745  16976         298       148
3% wings                                                    427  34.9    56.3      212      -274 -104.2  31.4 -0.133 -44508  -1833  44508         433       895
vol 0.75xVIX                                                427  28.3    56.9      169      -223 -112.0  24.7 -0.239 -47834  -1358  47834         367       522
vol 1.0xVIX                                                 427  41.9    46.2      239      -205  -19.0  26.8 -0.078  -8094  -1177   9716         453       436
slip 0                                                      427  37.2    54.3      187      -221  -69.5  25.7 -0.171 -29669  -1264  29742         412       477
slip .05/leg                                                427  33.0    55.4      188      -234  -94.3  25.9 -0.220 -40257  -1304  40280         392       497
skip FOMC weeks                                             357  37.5    53.4      188      -216  -64.1  27.5 -0.151 -22901  -1280  22954         405       488
best case: vol 1.0, slip 0, no stop                         427  49.6    49.4      255      -249    1.1  28.7 -0.030    488   -796   5969         461       428

Base P&L by year: {2018: -3252.0, 2019: -1840.0, 2020: -874.0, 2021: -471.0, 2022: -8107.0, 2023: -5603.0, 2024: -5549.0, 2025: -2983.0, 2026: -5228.0}
2018-22: -60.1  2023-26: -104.7
```

## Output: swing/out_swing_report.txt
```
signals: ema 538  vcp 8177 0 s
                                             trades   win  avgR_win  avgR_loss   expR    ciR  avg_days  cagr  cagr_after_tax  spy_TR  spy_after_tax  maxdd  mc1_dd  avg_pos    kill20
label                                                                                                                                                                                
5 EMA-pullback as adapted (1% risk, 10 pos)     256  34.0      2.09      -1.07  0.003  0.233      34.0  -1.2            -1.4    11.2           10.9   23.2    54.8      4.5  breached
5  + regime (SPY>200d)                          219  36.5      1.87      -1.07  0.002  0.219      29.9  -1.9            -1.9    11.2           10.9   23.4    52.5      3.4  breached
5  no partial, trail 50EMA                      273  28.9      2.12      -0.73  0.095  0.307      19.2   1.4             0.5    11.2           10.9   29.6    48.3      2.7  breached
5  cost 10 bps/side                             256  34.4      2.08      -1.12 -0.016  0.238      34.1  -2.0            -2.0    11.2           10.9   24.5    56.8      4.5  breached
5  2% risk                                      237  34.2      1.96      -1.08 -0.040  0.218      32.9  -4.2            -4.2    11.2           10.9   29.7    64.2      4.1  breached
5  holdout 2024-01..2026-11                     161  32.9      1.98      -1.09 -0.078  0.288      34.3  -2.1            -2.4    17.4           17.1   23.2    48.7      5.2  breached
5  no volume-spike condition                    453  34.9      1.98      -1.10 -0.021  0.154      36.7  -3.1            -3.1    11.2           10.9   34.3    66.6      9.2  breached
6 VCP/tight-base breakout as adapted            495  31.7      1.95      -1.07 -0.115  0.132      26.5  -4.7            -5.2    11.2           10.9   33.7    66.1      6.9  breached
6  + regime (SPY>200d)                          437  33.0      1.87      -1.07 -0.100  0.136      26.7  -2.8            -3.1    11.2           10.9   26.4    57.9      6.1  breached
6  no partial, trail 20DMA                      570  31.6      1.40      -0.84 -0.133  0.108      17.9 -10.2           -10.2    11.2           10.9   48.1    73.9      5.3  breached
6  cost 10 bps/side                             504  30.8      1.88      -1.10 -0.186  0.126      26.4  -6.0            -6.2    11.2           10.9   36.8    67.2      7.0  breached
6  2% risk                                      495  31.7      1.95      -1.07 -0.115  0.132      26.5  -4.7            -5.2    11.2           10.9   33.7    66.1      6.9  breached
6  holdout 2024-01..2026-11                     304  31.6      1.92      -1.08 -0.135  0.164      26.0  -7.3            -7.9    17.4           17.1   32.1    57.1      7.6  breached
6  breakout volume >= 1.4x avg                  336  34.8      1.89      -1.06 -0.034  0.159      29.9  -2.5            -2.5    11.2           10.9   20.9    51.8      5.2  breached

 5 EMA-pullback as adapted (1% risk, 10 pos) calendar-year %:
       2021-12-31  2022-12-31  2023-12-31  2024-12-31  2025-12-31  2026-12-31
strat         3.7        -6.1        -0.6        13.0       -15.1         0.9
SPY           7.1       -19.5        24.3        23.3        16.4         6.8
exits: {'stop': 169, 'trail': 65, 'be': 22}

 6 VCP/tight-base breakout as adapted calendar-year %:
       2021-12-31  2022-12-31  2023-12-31  2024-12-31  2025-12-31  2026-12-31
strat         4.4       -13.8         5.2        12.7       -10.3       -18.8
SPY           7.1       -19.5        24.3        23.3        16.4         6.8
exits: {'stop': 338, 'trail': 144, 'be': 13}
```

## Code: mom/mom.py
```python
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
```

## Code: mom/mom_report.py
```python
import numpy as np, pandas as pd
from mom import run, after_tax_cagr, dd, C
pd.set_option('display.width',250)
V=[('A as written (top15/out30, regime, stops, filters)',{}),
   ('B no buffer (exit when rank>15)',dict(out_rank=15)),
   ('C no regime filter',dict(regime=False)),
   ('D no stops',dict(stops=False)),
   ('E no entry filters (RSI/200d/52wk)',dict(entry_filters=False)),
   ('F 12-1 momentum score, buffer, regime',dict(score='121')),
   ('F2 12-1, no regime',dict(score='121',regime=False)),
   ('G cost 25 bps/side',dict(cost=0.0025)),
   ('H in-sample 2017-06..2021',dict(end='2021-12-31')),
   ('H holdout 2022..2026-11',dict(start='2022-01-01'))]
rows=[]; keep={}
for lab,kw in V:
    n,t=run(**kw); keep[lab]=(n,t)
    s,e=n.index[0],n.index[-1]; spy=C['SPY'].loc[s:e]; yrs=(e-s).days/365.25
    spy_c=(spy.iloc[-1]/spy.iloc[0])**(1/yrs)-1
    pre,aft=after_tax_cagr(n,t)
    m=n.nav.resample('ME').last().pct_change().dropna()
    rng=np.random.default_rng(0); mc=[]
    for _ in range(5000):
        x=np.cumprod(1+rng.choice(m.values,len(m))); mc.append((1-x/np.maximum.accumulate(x)).max())
    rows.append(dict(variant=lab,period=f'{s.date()}..{e.date()}',trades=len(t),win=round(100*(t.ret>0).mean(),1),
      avg_win=round(100*t[t.ret>0].ret.mean(),1),avg_loss=round(100*t[t.ret<=0].ret.mean(),1),
      avg_days=int(t.days.mean()),pct_ST=round(100*(t.days<365).mean()),cagr=round(100*pre,1),cagr_after_tax=round(100*aft,1),
      spy_cagr_TR=round(100*(spy_c+0.014),1),spy_after_tax=round(100*(spy_c+0.014*0.786),1),maxdd=round(100*dd(n.nav),1),spy_dd=round(100*dd(spy),1),
      mc1_dd=round(100*np.percentile(mc,99),1),avg_held=round(n.n.mean(),1),worst_trade=round(100*t.ret.min(),1),
      kill20=('breached' if dd(n.nav)>0.20 else 'ok')))
R=pd.DataFrame(rows).set_index('variant'); print(R.to_string()); R.to_csv('out_mom_summary.csv')
n,t=keep[V[0][0]]; spy=C['SPY'].loc[n.index[0]:]
yr=pd.DataFrame({'strategy':n.nav.resample('YE').last().pct_change(),'SPY':spy.resample('YE').last().pct_change()})
yr.iloc[0]=[n.nav.resample('YE').last().iloc[0]/n.nav.iloc[0]-1, spy.resample('YE').last().iloc[0]/spy.iloc[0]-1]
print('\nCalendar-year returns % (A):'); print((100*yr).round(1).to_string())
print('\nExit reasons (A):',t.why.value_counts().to_dict())
t.to_csv('out_mom_trades_A.csv',index=False)
```

## Code: vt/vt.py
```python
"""Queue item 4 - Souvik Das vol-targeted index/gold trend rotation, US unlevered version.
Daily split-adjusted Robinhood closes 2007-10..2026-11 + approximate yearly distribution yields (Robinhood 'all'
adjustment found unreliable). Monthly rebalance, FIFO lot tax accounting."""
import numpy as np, pandas as pd
P = pd.read_pickle('d_close.pkl')
YLD = {  # approx trailing distribution yield by year
 'SPY': dict(zip(range(2007, 2027), [1.8, 2.3, 2.4, 1.9, 1.9, 2.1, 2.0, 1.9, 2.0, 2.1, 1.9, 2.0, 1.8, 1.6, 1.3, 1.6, 1.5, 1.3, 1.2, 1.1])),
 'QQQ': dict(zip(range(2007, 2027), [0.2, 0.4, 0.6, 0.6, 0.8, 1.0, 1.0, 1.1, 1.0, 0.9, 0.8, 0.8, 0.7, 0.6, 0.5, 0.8, 0.6, 0.6, 0.5, 0.5])),
 'GLD': {y: 0.0 for y in range(2007, 2027)},
 'TLT': dict(zip(range(2007, 2027), [4.6, 4.2, 3.9, 3.9, 3.5, 2.7, 3.0, 3.0, 2.7, 2.6, 2.6, 2.9, 2.4, 1.6, 1.8, 2.6, 3.8, 4.2, 4.4, 4.4]))}
TB = dict(zip(range(2007, 2027), [4.4, 1.4, .15, .14, .05, .09, .06, .03, .05, .32, .93, 1.94, 2.06, .37, .05, 2.0, 5.0, 5.0, 4.2, 3.7]))
DIVTAX = {'SPY': .214, 'QQQ': .214, 'GLD': 0, 'TLT': .24}

def weights(i, assets, mode, tvol, lb, trend):
    px = P.iloc[:i+1]
    vol = px[assets].pct_change().iloc[-lb:].std()*np.sqrt(252)
    ok = {a: (px[a].iloc[-1] > px[a].iloc[-200:].mean()) if trend else True for a in assets}
    w = {}
    if mode == 'buyhold':
        return {assets[0]: 1.0}
    if mode == 'rotate':          # hold the single trending asset with the best 6-month return, vol-scaled
        cands = [a for a in assets if ok[a]]
        if cands:
            best = max(cands, key=lambda a: px[a].iloc[-1]/px[a].iloc[-126] - 1)
            w[best] = min(1.0, tvol/vol[best]) if tvol else 1.0
        return w
    # 'riskbudget': each asset gets an equal vol budget tvol/N; trend-failing assets go to cash
    for a in assets:
        if ok[a]:
            w[a] = (tvol/len(assets))/vol[a] if tvol else 1/len(assets)
    s = sum(w.values())
    if s > 1: w = {k: v/s for k, v in w.items()}
    return w

def run(assets=('SPY', 'GLD'), mode='riskbudget', tvol=0.17, lb=60, trend=True, cost=0.0005,
        start='2008-08-01', end='2026-11-30', st=0.35, lt=0.214, cash_tax=0.35, taxmult=1.0):
    st, lt, cash_tax = st*taxmult, lt*taxmult, cash_tax*taxmult
    assets = list(assets); idx = P.index
    days = [i for i, t in enumerate(idx) if pd.Timestamp(start) <= t <= pd.Timestamp(end)]
    reb = {i for k, i in enumerate(days) if k == len(days)-1 or idx[days[k+1]].month != idx[i].month}
    cash = 1.0; lots = {a: [] for a in assets}  # (shares, cost/share, date)
    realized = {}; income = {}; nav = []; carry_st = carry_lt = 0.0; tax_paid = 0.0; turnover = 0.0
    def book(y, kind, amt): realized.setdefault(y, {'st': 0, 'lt': 0}); realized[y][kind] += amt
    for k, i in enumerate(days):
        t = idx[i]; y = t.year
        # daily accruals: cash interest, ETF distributions (paid into cash), taxed at year end
        ci = cash*TB[y]/100/252; cash += ci; income[y] = income.get(y, 0) + ci*cash_tax
        for a in assets:
            sh = sum(l[0] for l in lots[a])
            if sh:
                dv = sh*P[a].iloc[i]*YLD[a][y]/100/252; cash += dv; income[y] = income.get(y, 0) + dv*DIVTAX[a]*taxmult
        val = {a: sum(l[0] for l in lots[a])*P[a].iloc[i] for a in assets}
        tot = cash + sum(val.values())
        if i in reb:
            w = weights(i, assets, mode, tvol, lb, trend)
            for a in assets:
                target = w.get(a, 0)*tot; diff = target - val[a]
                if abs(diff) < 0.005*tot: continue
                px = P[a].iloc[i]; turnover += abs(diff)/tot
                if diff < 0:                        # sell FIFO
                    sell = -diff/px
                    while sell > 1e-12 and lots[a]:
                        s0, c0, d0 = lots[a][0]; q = min(s0, sell)
                        g = q*(px*(1-cost) - c0); book(y, 'st' if (t - d0).days < 365 else 'lt', g)
                        cash += q*px*(1-cost); sell -= q
                        if q >= s0 - 1e-12: lots[a].pop(0)
                        else: lots[a][0] = (s0 - q, c0, d0)
                else:
                    q = diff/(px*(1+cost)); lots[a].append((q, px*(1+cost), t)); cash -= diff
        last_of_year = (k == len(days)-1) or idx[days[k+1]].year != y
        if last_of_year:                            # pay the year's tax from cash
            r = realized.get(y, {'st': 0, 'lt': 0}); gst = r['st'] + carry_st; glt = r['lt'] + carry_lt
            if gst < 0 and glt > 0: glt += gst; gst = 0
            if glt < 0 and gst > 0: gst += glt; glt = 0
            tax = max(gst, 0)*st + max(glt, 0)*lt + income.get(y, 0)
            carry_st, carry_lt = min(gst, 0), min(glt, 0)
            cash -= tax; tax_paid += tax
        tot = cash + sum(sum(l[0] for l in lots[a])*P[a].iloc[i] for a in assets)
        nav.append((t, tot, 1 - cash/tot if tot else 0))
    n = pd.DataFrame(nav, columns=['date', 'nav', 'invested']).set_index('date')
    return n, turnover/((n.index[-1]-n.index[0]).days/365.25)

def stats(n, label, liq_lt=None):
    yrs = (n.index[-1]-n.index[0]).days/365.25
    cagr = (n.nav.iloc[-1]/n.nav.iloc[0])**(1/yrs) - 1
    r = n.nav.pct_change().dropna(); vol = r.std()*np.sqrt(252)
    dd = (1 - n.nav/n.nav.cummax()).max()
    m = n.nav.resample('ME').last().pct_change().dropna().values
    rng = np.random.default_rng(0); mc = []
    for _ in range(4000):
        x = np.cumprod(1 + rng.choice(m, len(m))); mc.append((1 - x/np.maximum.accumulate(x)).max())
    return dict(label=label, cagr_after_tax=round(100*cagr, 2), vol=round(100*vol, 1), ret_per_vol=round(cagr/vol, 2),
                maxdd=round(100*dd, 1), mc1_dd=round(100*np.percentile(mc, 99), 1), avg_invested=round(100*n.invested.mean()),
                kill20='breached' if dd > 0.2 else 'ok')
```

## Code: vt/vt_report.py
```python
import pandas as pd
from vt import run, stats
pd.set_option('display.width',250)
V=[('SPY buy-and-hold',dict(assets=('SPY',),mode='buyhold')),
   ('SPY vol-target 17% only (no trend)',dict(assets=('SPY',),trend=False,tvol=0.17)),
   ('SPY vol-target 12% only (no trend)',dict(assets=('SPY',),trend=False,tvol=0.12)),
   ('SPY 200d trend only (no vol target)',dict(assets=('SPY',),tvol=None)),
   ('SPY/GLD risk-budget 17%, trend',dict()),
   ('SPY/GLD risk-budget 12%, trend',dict(tvol=0.12)),
   ('SPY/GLD risk-budget 17%, no trend',dict(trend=False)),
   ('SPY/GLD rotate best trending, vol 17%',dict(mode='rotate')),
   ('SPY/GLD/TLT risk-budget 17%, trend',dict(assets=('SPY','GLD','TLT'))),
   ('SPY/QQQ/GLD/TLT risk-budget 17%, trend',dict(assets=('SPY','QQQ','GLD','TLT'))),
   ('SPY/GLD risk-budget 17%, 20d vol',dict(lb=20)),
   ('SPY/GLD risk-budget 17%, trend, cost 20bps',dict(cost=0.002))]
rows=[]
for per,(s,e) in {'full 2008-08..2026-11':('2008-08-01','2026-11-30'),'holdout 2018..2026':('2018-01-01','2026-11-30')}.items():
  for lab,kw in V:
    n,to=run(start=s,end=e,**kw); npt,_=run(start=s,end=e,taxmult=0,**kw)
    d=stats(n,lab); d['period']=per; d['cagr_pre_tax']=stats(npt,lab)['cagr_after_tax']; d['turnover/yr']=round(to,2)
    d['maxdd_pre']=stats(npt,lab)['maxdd']; rows.append(d)
R=pd.DataFrame(rows).set_index(['period','label'])[['cagr_pre_tax','cagr_after_tax','vol','ret_per_vol','maxdd','mc1_dd','avg_invested','turnover/yr','kill20']]
print(R.to_string()); R.to_csv('out_vt_summary.csv')
```

## Code: vt/dma400_long.py
```python
import json, numpy as np, pandas as pd
from vt import P
r=json.loads(open('/tmp/claude-tool-results/aa9181fa-d149-5bca-830a-47fafd029b16/mcp-Robinhood-get_equity_historicals-1796240558826-4arsr0-d0e227c7.txt').read())['data']['results'][0]['bars']
old=pd.Series({pd.Timestamp(b['begins_at']).tz_localize(None):float(b['close_price']) for b in r if not b.get('interpolated')})
old=old[old.index<P.index[0]]; s=pd.concat([old,P.SPY]).sort_index()
print('SPY',s.index[0].date(),s.index[-1].date(),len(s),'| join check',old.iloc[-1],P.SPY.iloc[0])
TB={**dict(zip(range(1993,2007),[3.0,4.3,5.5,5.0,5.1,4.8,4.7,5.9,3.4,1.6,1.0,1.4,3.2,4.7])),**dict(zip(range(2007,2027),[4.4,1.4,.15,.14,.05,.09,.06,.03,.05,.32,.93,1.94,2.06,.37,.05,2.0,5.0,5.0,4.2,3.7]))}
ma=s.rolling(400).mean(); dist=s/ma-1
fwd={h:s.shift(-h)/s-1 for h in (63,126,252)}
df=pd.DataFrame({'dist':dist,**{f'f{h}':fwd[h] for h in fwd}}).dropna(subset=['dist'])
labs=['below -2%','within ±2%','+2..8%','+8..15%','>+15%']; df['bucket']=pd.cut(df.dist,[-1,-0.02,0.02,0.08,0.15,1],labels=labs)
def table(d):
    g=d.groupby('bucket',observed=True)
    return pd.DataFrame({'days':g.size(),**{f'fwd{h}d%':(100*g[f'f{h}'].mean()).round(1) for h in (63,126,252)},
                         'P(252d<0)%':(100*g.f252.apply(lambda x:(x.dropna()<0).mean())).round(0)})
for a,b in [(df.index[0],'2026-12-31'),(df.index[0],'2008-12-31'),('2009-01-01','2026-12-31')]:
    print(f'\nForward SPY return by 400-DMA distance {pd.Timestamp(a).date()}..{b[:4]}:'); print(table(df.loc[a:b]).to_string())
rr=s.pct_change().fillna(0)+0.018/252; cashr=pd.Series([TB[d.year]/100/252 for d in s.index],index=s.index)
start=dist.first_valid_index()
def sim(w,a=start,b=None,tax=True):
    w=w.shift(1).loc[a:b]; R=rr.loc[a:b]; C=cashr.loc[a:b]
    ret=w*R+(1-w)*C; nav=(1+ret).cumprod(); yrs=(nav.index[-1]-nav.index[0]).days/365.25
    pre=nav.iloc[-1]**(1/yrs)-1
    # after-tax approx: cash interest at 35%, dividends 21.4%; swing slice gains taxed ST 35% when the switch turns off
    drag=(1-w).mean()*C.mean()*252*0.35 + w.mean()*0.018*0.214
    swing=(w-w.min()); on=swing>0; g=[]; entry=None
    px=s.loc[a:b]
    for t,v in on.items():
        if v and entry is None: entry=(t,px[t])
        if not v and entry is not None: g.append((px[t]/entry[1]-1)*swing.max()); entry=None
    swing_tax=0.35*sum(x for x in g)/yrs if g else 0
    return dict(cagr=round(100*pre,2),after_tax=round(100*(pre-drag-swing_tax),2),maxdd=round(100*(1-nav/nav.cummax()).max(),1),avg_exp=round(100*w.mean()),switches=int((w.diff().abs()>0).sum()))
rows=[]
for a,b,per in [(start,None,'full 1994..2026'),(start,'2008-12-31','1994..2008'),('2009-01-01',None,'2009..2026')]:
    for base in (0.5,0.7):
        sw=pd.Series(np.where(dist<=0.02,1.0,base),index=s.index)
        # hysteresis: go 100% at <= +2%, back to base only once > +8%
        hy=[]; st=base
        for d_ in dist.values:
            if np.isnan(d_): hy.append(base); continue
            if d_<=0.02: st=1.0
            elif d_>0.08: st=base
            hy.append(st)
        hy=pd.Series(hy,index=s.index)
        for lab,w in [(f'switch base {base:.0%}',sw),(f'switch+hysteresis base {base:.0%}',hy)]:
            avg=w.shift(1).loc[a:b].mean()
            rows.append(dict(period=per,variant=lab,**sim(w,a,b)))
            rows.append(dict(period=per,variant=f'  constant {avg:.0%} (same avg exposure)',**sim(pd.Series(avg,index=s.index),a,b)))
    rows.append(dict(period=per,variant='SPY 100%',**sim(pd.Series(1.0,index=s.index),a,b)))
print(); print(pd.DataFrame(rows).set_index(['period','variant']).to_string())
```

## Code: fly2dte.py
```python
"""Queue item 8 - Kirubakaran 2DTE ATM straddle, wrapped as SPY iron butterfly. Wed open -> Fri close expiry.
100% stop per leg (side closed when short leg value >= 2x entry). Daily bars + BS from VIX (proxy)."""
import math, numpy as np, pandas as pd
from cpr import load, bs, ivK, rate, FOMC
d = load('SPY', 1.0)
def leg(S, K, Kw, T, atm, call, r, q, slope):   # short K, long wing Kw
    return bs(S, K, T, ivK(atm, S, K, slope), r, q, call) - bs(S, Kw, T, ivK(atm, S, Kw, slope), r, q, call)
def run(volmult=0.85, slope=8.0, wing=0.02, slip=0.02, stop=2.0, intraday=False, fomc=False, start='2018-01-01'):
    q = 0.013; out = []
    for wk, g in d.groupby('wk'):
        g = g.set_index(g.date.dt.dayofweek)
        if not all(k in g.index for k in (2, 3, 4)) or g.date.iloc[0] < pd.Timestamp(start): continue
        if fomc and any(x.date() in FOMC for x in g.date): continue
        W, Th, F = g.loc[2], g.loc[3], g.loc[4]; S0 = W.o; r = rate(W.date)
        K = round(S0); w = max(1, round(wing*S0)); atm0 = W.iv*volmult   # entry IV from prior close VIX approx
        atm0 = d.iv.shift(1)[d.date == W.date].iloc[0]*volmult
        sides = {}
        for call in (False, True):
            Kw = K + w if call else K - w
            T0 = (2 + 6.5/24)/365
            sh = bs(S0, K, T0, ivK(atm0, S0, K, slope), r, q, call)
            sides[call] = dict(Kw=Kw, short0=sh, credit=leg(S0, K, Kw, T0, atm0, call, r, q, slope) - 2*slip, open=True, pnl=0.0)
        checks = [(W, 2/365), (Th, 1/365)]
        for bar, T in checks:
            for call, sd in sides.items():
                if not sd['open']: continue
                pts = ([bar.h] if call else [bar.l]) if intraday else []
                pts.append(bar.c)
                for Sx in pts:
                    shv = bs(Sx, K, T, ivK(bar.iv*volmult, Sx, K, slope), r, q, call)
                    if shv >= stop*sd['short0']:
                        v = min(leg(Sx, K, sd['Kw'], T, bar.iv*volmult, call, r, q, slope) + 2*slip, w)
                        sd['pnl'] = sd['credit'] - v; sd['open'] = False; break
        for call, sd in sides.items():          # Friday: pessimistic intraday stop, else settle at close
            if not sd['open']: continue
            if intraday:
                Sx = F.h if call else F.l; intr = max(0, (Sx-K) if call else (K-Sx)); shv = intr + 0.0
                if shv >= stop*sd['short0'] and shv > 0:
                    v = min(min(intr, w) + 2*slip, w); sd['pnl'] = sd['credit'] - v; sd['open'] = False; continue
            Sx = F.c; v = min(max(0, (Sx-K) if call else (K-Sx)), w); sd['pnl'] = sd['credit'] - v
        cr = sum(s['credit'] for s in sides.values()); risk = w - cr
        pnl = sum(s['pnl'] for s in sides.values())
        out.append(dict(date=W.date, S=S0, w=w, credit=cr*100, risk=risk*100, pnl=pnl*100, R=pnl/risk,
                        stops=sum(not s['open'] and s['pnl'] < s['credit'] - 1e-9 for s in sides.values())))
    return pd.DataFrame(out)
def st(t, lab):
    w = t[t.pnl > 0]; l = t[t.pnl <= 0]; eq = t.pnl.cumsum()
    return dict(label=lab, trades=len(t), win=round(100*len(w)/len(t), 1), be_win=round(100*-l.pnl.mean()/(w.pnl.mean()-l.pnl.mean()), 1),
                avg_win=round(w.pnl.mean()), avg_loss=round(l.pnl.mean()), exp=round(t.pnl.mean(), 1), ci=round(1.96*t.pnl.std()/math.sqrt(len(t)), 1),
                avgR=round(t.R.mean(), 3), total=round(t.pnl.sum()), worst=round(t.pnl.min()), maxdd=round((eq.cummax().clip(lower=0)-eq).max()),
                avg_credit=round(t.credit.mean()), avg_risk=round(t.risk.mean()))
if __name__ == '__main__':
    rows = []
    for lab, kw in [('base: 2% wings, vol .85xVIX, slip .02, close-only stops', {}),
                    ('pessimistic intraday stops', dict(intraday=True)), ('no stop (hold to expiry)', dict(stop=99)),
                    ('1% wings', dict(wing=0.01)), ('3% wings', dict(wing=0.03)),
                    ('vol 0.75xVIX', dict(volmult=0.75)), ('vol 1.0xVIX', dict(volmult=1.0)),
                    ('slip 0', dict(slip=0)), ('slip .05 (Saddam haircut)', dict(slip=0.05)), ('skip FOMC weeks', dict(fomc=True)),
                    ('2018-2022 only', dict()), ('best case: vol 1.0, slip 0, no stop', dict(volmult=1.0, slip=0, stop=99))]:
        t = run(**kw)
        if lab.startswith('2018-2022'): t = t[t.date < '2023-01-01']
        rows.append(st(t, lab))
        if lab.startswith('base'):
            base = t
    print(pd.DataFrame(rows).set_index('label').to_string())
    base['yr'] = base.date.dt.year; print('\nBase P&L by year $:', base.groupby('yr').pnl.sum().round().to_dict())
    from cpr_report import sim  # noqa (not used)
```

## Code: swing/swing.py
```python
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
```

## Code: swing/swing_report.py
```python
import pandas as pd, time
from swing import *
pd.set_option('display.width',260)
rows=[]
t0=time.time()
se,tr5=signals_ema(); sv,tr6=signals_vcp()
print('signals: ema',len(se),' vcp',len(sv), round(time.time()-t0),'s')
V=[('5 EMA-pullback as adapted (1% risk, 10 pos)',se,tr5,{}),
   ('5  + regime (SPY>200d)',se,tr5,dict(regime=True)),
   ('5  no partial, trail 50EMA',se,tr5,dict(partial=False)),
   ('5  cost 10 bps/side',se,tr5,dict(cost=0.001)),
   ('5  2% risk',se,tr5,dict(risk=0.02)),
   ('5  holdout 2024-01..2026-11',se,tr5,dict(start='2024-01-01')),
   ('6 VCP/tight-base breakout as adapted',sv,tr6,{}),
   ('6  + regime (SPY>200d)',sv,tr6,dict(regime=True)),
   ('6  no partial, trail 20DMA',sv,tr6,dict(partial=False)),
   ('6  cost 10 bps/side',sv,tr6,dict(cost=0.001)),
   ('6  2% risk',sv,tr6,dict(risk=0.02)),
   ('6  holdout 2024-01..2026-11',sv,tr6,dict(start='2024-01-01'))]
se_nv,_=signals_ema(use_vol=False); V.insert(6,('5  no volume-spike condition',se_nv,tr5,{}))
sv_bv,_=signals_vcp(breakout_vol=1.4); V.append(('6  breakout volume >= 1.4x avg',sv_bv,tr6,{}))
keep={}
for lab,s,trl,kw in V:
    nav,tr=simulate(s,trl,**kw); keep[lab]=(nav,tr); rows.append(report(nav,tr,lab))
R=pd.DataFrame(rows).set_index('label'); print(R.to_string()); R.to_csv('out_swing_summary.csv')
for lab in ['5 EMA-pullback as adapted (1% risk, 10 pos)','6 VCP/tight-base breakout as adapted']:
    nav,tr=keep[lab]; spy=SPY.loc[nav.index[0]:]
    y=pd.DataFrame({'strat':nav.nav.resample('YE').last().pct_change(),'SPY':spy.resample('YE').last().pct_change()})
    y.iloc[0]=[nav.nav.resample('YE').last().iloc[0]/nav.nav.iloc[0]-1, spy.resample('YE').last().iloc[0]/spy.iloc[0]-1]
    print('\n',lab,'calendar-year %:'); print((100*y).round(1).T.to_string()); print('exits:',tr.why.value_counts().to_dict())
    tr.to_csv(f"out_trades_{lab[0]}.csv",index=False)
```

