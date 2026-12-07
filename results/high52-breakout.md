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

## Possible follow-ups
| Run | Switch | Why |
|---|---|---|
| C | `RUN_STOP_30 = True` | Looser stop = longer holds = more long-term gains. The only variant with a plausible path to closing a 4-point gap. |
| B | `RUN_STOP_15 = True` | Tighter stop; expected to be worse (more short-term churn). Low priority. |
| D | `RUN_SPY_FILTER = True` | Regime filters cut drawdown, not add return (lesson 6). Only useful as a risk check. |
