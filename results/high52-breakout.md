# 52-week-high breakout with trailing stop (Navy Ramavat) — QuantConnect results

Algorithm: `quantconnect/high52_breakout_qc.py`. Parser: `analysis/qc_parse_stock_trades.py`.
Universe: top 1,000 US stocks by dollar volume (price > $5, no ETFs), survivorship-free, refreshed weekly. Daily data 2007-01 to 2026-09.
Buy on a close above the prior 252-day high at the next open, 1/50 of equity each, max 50; sell when the close is 20% below the highest close since entry. IB fees + 5 bps slippage; dividends included.

## Run A — source rules (20% trailing stop, no market filter)

QC backtest: *Logical Brown Cat*. Trades CSV: `qc_high52_A_trades.csv`.

| Metric | Run A | SPY buy-and-hold |
|---|---|---|
| Annual return, pre-tax | **6.9%** | 11.0% |
| Annual return, after tax (est.) | **~5.8%** | ~9.6–10.6% |
| Max drawdown | 42.3% (2009) | 55.2% (2009) |
| −20% kill switch | Would have fired in 2008 | — |
| Sharpe | 0.27 | — |
| Time invested | 96% | 100% |

Trade level (1,521 round trips, 50 still open at the end):
- Win rate 41.4% vs 29.5% break-even; avg win +34.8%, avg loss −14.6%; mean trade **+5.9% ± 2.1%**. The signal makes money; it just makes less than holding SPY.
- Median hold 98 days; 14% of trades are held over a year, but they produce 42% of gross gains. Short-term trades net to losses, so most taxable gains are long-term — unusually tax-efficient for an active strategy (~$58k total tax on $227k realized).
- Exits: 1,413 trailing stops, 108 delisting liquidations (mostly takeovers, avg +15%). The top 10 trades produced 41% of all P&L.
- Lags SPY most in mega-cap-led years (2019–21, 2023–25): equal-weighting 50 mid/large caps is a size bet as well as a breakout bet.

Equity by year: 2008 −31.5% (SPY −38.3%), 2009 +10.0% (SPY +29.5%), 2013 +30.1% (+34.1%), 2019 +23.7% (+32.1%), 2021 +7.0% (+29.7%), 2022 −10.0% (−18.4%), 2024 +29.9% (+25.3%).

**Verdict for the source rules: Failed.** About 4 points a year behind SPY before tax and after; it cuts the worst drawdown from 55% to 42%, still far past the −20% kill switch.

## Run C — looser 30% trailing stop

QC backtest: *Determined Violet Eagle* (`RUN_STOP_30 = True`). Trades CSV: `qc_high52_C_trades.csv`.

| Metric | Run C (30% stop) | Run A (20% stop) | SPY |
|---|---|---|---|
| Annual return, pre-tax | **8.2%** | 6.9% | 11.0% |
| Annual return, after tax (est.) | **~7.1–7.6%** | ~5.8% | ~9.6–10.6% |
| Max drawdown | 47.6% (2009) | 42.3% | 55.2% |
| Sharpe | 0.33 | 0.27 | — |
| Round trips | 764 | 1,521 | — |

- Win rate 42.7% vs 23.8% break-even; avg win +66.4%, avg loss −20.8%; mean trade **+16.5% ± 7.0%**.
- Median hold 188 days; 32% of trades held over a year produce 72% of gross gains. Tax paid along the way ~$49k; ~$157k of gains still unrealized at the end (after-tax range = holding on vs selling everything at the end).
- Top 10 trades = 61% of P&L: results depend on a handful of big winners.
- Equity by year: 2008 −37.8%, 2009 +11.5%, 2013 +25.1%, 2019 +22.6%, 2021 +16.7%, 2022 −10.6%, 2024 +33.3%.

**Verdict: Failed, but the best of the queue.** The looser stop adds ~1.3 points a year and is more tax-efficient, yet it still trails SPY by ~3 points a year after tax, with a drawdown that would trip the −20% kill switch in 2008.

## Final verdict: Failed

The breakout signal has a real, statistically clear positive edge per trade — the first strategy in the queue that does — but an equal-weighted 50-stock book with trailing stops earns less than cap-weighted SPY. Looser stops help (letting winners run is where the edge is). Runs B (15% stop) and D (SPY filter) dropped: tighter stops move the wrong way, and regime filters reduce risk rather than add return (lesson 6). See lesson 14 in `LEARNINGS.md`.

## Follow-up — breakout as a slice next to SPY (core + satellite), tested 2026-12-09

Script: `analysis/blend_core_satellite.py` (blends run C's daily equity curve with QC's SPY benchmark, rebalanced yearly; no new QC run needed).

| Breakout share | Return/yr (pre-tax) | Max drawdown | Sharpe |
|---|---|---|---|
| 0% (SPY only) | 10.96% | 55.2% | 0.62 |
| 10% | 10.71% | 54.3% | 0.63 |
| **20%** | **10.45%** | **53.5%** | **0.63** |
| 30% | 10.19% | 52.7% | 0.63 |
| 50% | 9.65% | 51.0% | 0.62 |
| 100% | 8.21% | 47.6% | 0.55 |

- Daily correlation with SPY is 0.78, so the sleeve diversifies very little: each 10% moved into breakouts costs ~0.25 pt/yr and trims the worst drawdown by under 1 point. Sharpe is flat.
- No rebalancing or quarterly rebalancing gives the same answer (10.50% / 10.46%).
- Over rolling 5-year windows, 80/20 trailed SPY by 0.34 pt/yr at the median and beat it by at most 0.31 pt/yr.
- After tax the gap widens: the SPY core is untaxed until sold, while the sleeve realizes gains every year.

**Verdict: no.** As a slice, the strategy just dilutes SPY. Closes the 52-week-high card for good.
