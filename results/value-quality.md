# Value + quality basket (queue item 3, Aditya Sood) — QuantConnect, 2003–2026 (2026-12-15)

Algorithm: `quantconnect/value_quality_qc.py` (QC project "Claude - Value quality basket", run by Claude). Trades: `qc_value_quality_smallmid_trades.csv`.

**What was tested:** the mechanical screen only. The insider-buying (Form 4) part could not be tested: QuantConnect's free data has no point-in-time insider history. The "fair value 1:3" and "cycle peak" calls are judgment and were not modelled.

**Rules:** point-in-time Morningstar fundamentals, monthly. US small/mid caps ($300M–$20B), price > $5, > $2M a day traded, no financials. Screen: 0 < P/E ≤ 15, ROIC ≥ 15%, EPS growth (3-year) ≥ 10%; score = average rank on cheapness, ROIC and growth. Hold the best 20 equally weighted. A holding is sold only after 367+ days (all gains long-term) and only if it drops out of the top 60. IB fees + 10 bps slippage; dividends included. 796 orders, none rejected; on average 78 stocks passed the screen each month.

| Weekly closes | Value + quality | SPY |
|---|---|---|
| Return/yr, 2003–2026, pre-tax | **12.4%** | 11.5% |
| After tax (est.; ~97% of trades long-term, taxed each year) | **≈ 10%** | ≈ 10–10.5% |
| 2003–2012 | 20.4% | 7.3% |
| **2013–2026** | **6.7%** | **15.0%** |
| 2008 | −21% | −36% |
| 2022 | −36% | −19% |
| Max drawdown | 55% | 54% |
| Sharpe (weekly) | 0.80 | 0.96 |

- 388 trades, 57% winners, median hold 395 days, mean trade +17% ± 6%; top 10 trades = 65% of P&L (much less concentrated than momentum).
- **It is a decade-by-decade bet on the value factor.** It crushed SPY in 2003–2012 (value's good decade) and has lagged it badly since 2013, the mega-cap growth era: it trailed SPY in 9 of the last 12 years, including 2019 (+8% vs +36%), 2020, 2021 and 2024 (−8% vs +26%).
- It held up better in 2008 (−21% vs −36%) but worse in 2022 (−36% vs −19%), so it is not a reliable cushion either.
- The long holding period worked as intended for tax: almost every gain was long-term. After tax it roughly ties SPY over 24 years, with a lower Sharpe.

**Verdict: Failed** as a strategy for Bucket 2 (no after-tax edge over SPY; a 13-year drought is too long to sit through on purpose). The insider-buying filter remains untested. For Bucket 1, a value tilt is a diversification question for the advisor, not a trading edge.
