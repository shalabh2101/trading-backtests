# Momentum (queue item 2, Saddam Shaik) — QuantConnect rerun, survivorship-free

Algorithm: `quantconnect/momentum_qc.py` (QC project "Claude - Momentum item 2 rerun", run by Claude through Sam's session). Trades CSV: `qc_momentum_A_trades.csv`.
Rules (run A, "pure"): S&P 500 members on each date (SPY constituents, point-in-time, incl. later-delisted names); monthly, score = average of 1/3/6/12-month returns; hold the top 15 until a holding drops below rank 30; each buy 1/15 of the account; no stops, no regime filter. IB fees + 10 bps slippage; dividends included. Sells day 1, buys day 2, retries — **no rejected orders**.

## Run A — pure momentum, S&P 500 members, 2010–2026

| Weekly closes | Momentum | SPY |
|---|---|---|
| Return/yr, pre-tax | **18.0%** | 14.1% |
| 2010–2016 | 14.2% | 12.9% |
| 2017–2026 | 20.5% | 15.1% |
| 2022–2026 | 31.8% | 12.0% |
| Return/yr, after tax (est.) | **~14.4–15.2%** | ~12.4–13.8% |
| Max drawdown | 38.3% | 31.8% |
| Sharpe (weekly) | 0.77 | 0.94 |
| Correlation with SPY | 0.65 | 1 |

- 801 round trips; 45.9% winners vs 29.4% needed; mean trade **+5.4% ± 2.8%** (a real per-trade edge).
- Median hold 88 days: only 2.7% of trades held over a year, but they made 44% of gross gains. Tax ~$173k on $694k realised; ~$690k of gains still open at the end.
- **Extremely concentrated in a few names:** the top 10 trades = 86% of realised P&L (NVDA 2023–25 +400%, NVDA 2015–18 +764%, DVN 2021–22, PLTR 2024–26, BBWI, HWM, GEV, META).
- Beat SPY in 10 of 16 years; mean yearly excess +5.4 pts (sd 19.3, t 1.1); **without its best three years (2022, 2024, 2026) the excess is −1.5 pts**.
- Bad years: 2018 −21.4% (SPY −5.6%), 2021 +5.7% (SPY +29.8%), 2011 −8.4%.
- Compared with Claude's own engine (pure, 2017–2026: 16.2% pre-tax, missing ~140 delisted names): QC shows **20.5%** for the same years, so the local engine was not inflated by survivorship; if anything it was conservative.

**Status: promising — the first strategy with an edge of its own that also beats SPY after tax (by ~1–2.5 pts), but not yet proven.** The edge leans on 2022–2026 and on a handful of giant winners, and 2008 isn't in the window.

## Next checks
1. `UNIVERSE = "top500"` from 2005, to include 2008 and the 2009 "momentum crash" (running).
2. Run B (regime filter) — expected to cut drawdown and cost return (lesson 6).
3. A different rebalance day (e.g. mid-month), the same test that sank sector rotation.
