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

## Run A on the 500 largest US companies, 2005–2026 (includes 2008)

QC backtest *Claude momentum A pure (top500 from 2005)*: universe = 500 largest by market cap each month (survivorship-free). 2,053 orders, none rejected. Trades CSV: `qc_momentum_A_top500_trades.csv`.

| Weekly closes | Momentum | SPY |
|---|---|---|
| Return/yr, pre-tax, 2005–2026 | **17.7%** | 10.9% |
| 2005–2012 | 4.1% | 4.0% |
| 2010–2026 | 22.8% | 14.2% |
| Return/yr, after tax (est.) | **~14.7–15.2%** | ~9.4–10.4% |
| Max drawdown | **64.6%** (to Mar 2009) | 54.7% |
| 2008 | −52.4% | −39.5% |
| Oct 2007 peak → 2009 low | −52.4% | −54.2% |
| Mar–Dec 2009 rebound | +38.6% | +47.7% |
| Sharpe (weekly) | 0.72 | 0.73 |

- 1,019 trades; 44.7% winners vs 28.1% needed; mean trade +7.0% ± 3.2%.
- **2008 was survivable but no better than SPY**: it gained 52.6% in 2007 (energy and materials), then gave it back; it lagged the 2009 rebound (the known "momentum crash"), but only modestly.
- **The edge is the right tail.** The top 10 trades made 104% of realised P&L: without them the other 1,009 trades lost $65k. APP 2024–25 (+907%, $605k), PLTR, NVDA ×2, HOOD, SPOT, MRNA, TSLA, SHOP, CVNA.
- Best years: 2020 +107%, 2024 +92%, 2026 +57%. Without the best three years the average yearly excess is +0.5 pts; t ≈ 1.5 over 21 years.
- 2005–2012 was a tie with SPY; the outperformance is a post-2013 phenomenon, and especially 2020 and 2024–26.

**Reading:** the rule genuinely buys the stocks that end up with the biggest gains — that is how momentum is supposed to work, and why it has a documented payer. But the result rests on catching a few extreme winners each decade, and on a period that produced unusually many of them. Expect long stretches of lagging SPY (2006, 2011, 2019, 2021–23 here).

## Robustness: rebalance on the 15th instead of the 1st

QC backtest *Claude momentum A pure (SPY members, rebalance day 15)*. 1,583 orders, none rejected. Trades CSV: `qc_momentum_A_d15_trades.csv`.

| 2010–2026, weekly closes | Day 15 | Day 1 (run A) | SPY |
|---|---|---|---|
| Return/yr, pre-tax | **17.6%** | 18.0% | 14.2% |
| Return/yr, after tax (est.) | ~14.2–15.0% | ~14.4–15.2% | ~12.4–13.8% |
| Max drawdown | 41.8% | 38.3% | 31.8% |
| 2010–2016 | 12.4% | 14.2% | 12.9% |
| 2017–2026 | 21.2% | 20.5% | 15.1% |
| Beat SPY | 8 of 16 years | 10 of 16 | — |
| Mean yearly excess (t) | +4.9 (0.83) | +5.4 (1.1) | — |
| Excess without best 3 years | −3.3 | −1.5 | — |

- **Passes the calendar test**: shifting the rebalance by two weeks moved the result by 0.4 pts/yr (sector rotation moved by ~7). The two versions' weekly returns correlate 0.97 and hold the same big winners (NVDA 2016–18 and 2023–25, PLTR, DVN, HWM).
- But the shape is the same: lumpy, concentrated (top 10 trades = 84% of P&L), weaker than SPY in 2010–2016 in this version, and carried by 2024–2026.

## Verdict (2026-12-13): the first real candidate — promising, not proven

| Test | Result |
|---|---|
| Survivorship-free universe | Passed (QC 20.5% vs local engine 16.2% for 2017–26) |
| Includes 2008 | Passed, but no protection: −52% in 2008, 65% max drawdown |
| Rebalance-day shift | Passed (18.0% vs 17.6%) |
| After tax vs SPY | Ahead by ~1–2.5 pts (2010–26) and ~4–5 pts (2005–26) |
| Statistical strength | Weak: t ≈ 0.8–1.5; without the best three years it trails SPY |
| Concentration | Extreme: a handful of trades per decade make all the profit |

Momentum has a documented payer (investors under-react; the academic effect since 1993), passes every robustness test so far, and beats SPY after tax in every version. What it does not have is proof that the next decade will supply the same few giant winners, and it carries a deeper drawdown than SPY. Treat it as a candidate for a small live trial, not as a proven edge.
