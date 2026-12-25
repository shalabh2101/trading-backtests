# Tax-light ideas: funds that trade inside the wrapper (2026-12-25)
Question: past winners like momentum lose 1-3 points a year to tax. Does an edge survive if the trading happens inside a fund that is simply held? Rules were committed first (`results/tax-light-prereg.md`). Daily prices of real funds, plus long monthly models. Scripts in `analysis/tax_light/`, outputs in `results/tax-light/`.

## Verdict: nothing passes. One lead (SPMO), one good idea that real funds don't deliver (trend stacking)

## Real funds, bought once and held, after NJ tax, vs SPY over the same dates
| Fund | Years | Fund | SPY | Lead | Lead a year before tax, without best 3 years | Drawdown (SPY) |
|---|---|---|---|---|---|---|
| **SPMO** S&P 500 momentum | 11.2 | 14.95% | 12.07% | **+2.88** | -0.30 | -31% (-34%) |
| MTUM momentum | 13.7 | 12.53% | 12.23% | +0.30 | -2.36 | -34% (-34%) |
| JMOM momentum | 9.1 | 12.48% | 11.75% | +0.74 | -1.74 | -34% (-34%) |
| FDMO momentum | 10.2 | 11.74% | 12.21% | -0.48 | -2.18 | -34% (-34%) |
| QMOM concentrated momentum | 11.0 | 8.51% | 11.87% | -3.36 | -9.62 | -39% (-34%) |
| XMMO mid-cap momentum | 21.8 | 10.08% | 9.26% | +0.82 | -1.63 | -55% (-55%) |
| PDP momentum | 19.8 | 8.19% | 9.29% | -1.10 | -3.32 | -59% (-55%) |
| QUAL / SPHQ quality | 13.4 / 21.0 | 11.43 / 8.54% | 11.71 / 9.39% | -0.28 / -0.85 | -1.32 / -2.02 | -34 / -58% |
| USMV / SPLV low volatility | 15.1 / 15.6 | 10.17 / 8.50% | 12.84 / 11.84% | -2.67 / -3.35 | -4.50 / -6.23 | -33 / -36% |
| VLUE value, COWZ cash flow | 13.7 / 10.0 | 10.94 / 10.78% | 12.23 / 12.14% | -1.29 / -1.36 | -4.97 / -6.08 | -40 / -39% |
| AVUV small value | 7.2 | 11.26% | 12.46% | -1.20 | -7.23 | -49% (-34%) |
| MOAT / RSP equal weight | 14.6 / 23.6 | 12.00 / 9.97% | 12.15 / 9.92% | -0.14 / +0.05 | -1.85 / -1.46 | -33 / -60% |
| GDE stocks + gold | 4.7 | 15.79% | 10.44% | +5.35 | too short | -35% (-22%) |
| NTSX stocks + bonds | 8.4 | 9.70% | 11.70% | -2.00 | -3.99 | -31% (-34%) |
| RSST stocks + trend | 3.3 | 13.72% | 14.32% | -0.61 | too short | -31% (-19%) |

- **The wrapper does solve the tax problem:** SPMO keeps almost all of its lead after tax (3.0 points before, 2.9 after).
- **But the lead is one fund's.** Seven momentum funds average about zero. SPMO's lead over its market exposure has a t-statistic of 1.0, and picking it now is hindsight.

## Long models, after tax, lead over SPY in points a year
| | Whole history | 1993-2009 | 2010-Sep 2026 | Without best 3 years (1993 on, pre-tax) |
|---|---|---|---|---|
| Momentum, top 30% of stocks | +3.05 (from 1927) | +2.08 | -0.95 | -0.47 |
| Momentum, top 20% | +3.82 | +1.64 | -0.05 | -0.50 |
| Momentum, top 10% | +3.85 | +1.78 | +0.61 | -1.16 |
| SPY + gold 90/90 | -2.62 (from 1975) | +0.78 | +2.16 | -0.05 |
| SPY + bonds 90/60 | -0.34 (from 1962) | +1.04 | -1.17 | -0.79 |
| SPY + trend 100/100 | +4.17 (from 1975) | +6.62 | +2.93 | +3.80 |

- **Momentum:** strong until 1992, shrinking since. The top 30% and 20% versions trail SPY since 2010, and the top 10% version falls behind SPY geared to the same risk. Models use average deciles, not S&P's index, and miss SPMO by 0-5 points a year.
- **Gold:** the drawdown was -61% and 1975-92 was lost by 6 points a year. It is a bet on gold.
- **Trend** was the only model to pass its long-history tests, so it got extra checks (chosen after seeing the result).

## Trend stacking: why it is not a proposal
- Part of the model is flattered: old gold prices are monthly averages (month-to-month correlation +0.21 before 2004, -0.04 after). With a one-month delay the whole-history lead falls from 4.2 to 2.9 points. From April 2006, on fund prices, the 12-month version still leads by 3.1, but the 3- to 18-month versions range from 1.2 to 4.5.
- The real 100/100 fund, RSST, trails SPY by 0.6 after tax with a -31% drawdown against -19%. That fails rule 1.
- Built from real funds in a cash account (50% SSO, 50% average of the trend funds alive that day, yearly rebalance), after tax: **11.4% vs SPY 12.3%** since 2010, 11.6% vs 11.9% since July 2018, drawdown -31% vs -34%. Six of eight later start dates also trail; the other two lead by 0.1 or less.
- Best single fund: DBMF, 14.1% vs 13.0% since June 2019, but -1.2 a year before tax without its best 3 years. WTMF lost by 2.0, FMF by 1.3.
- Reasons: holding 2x SSO cost about 1.2 points a year before tax compared with SPY, fund payouts are taxed at 35%, and the average real trend fund earns much less than the model.

## Assumptions
Fund payouts taxed yearly (21.4% stock funds, 35% funds with futures), the rest at 21.4% on sale. Actual tax labels of each payout were not checked. Model dividends equal SPY's (3% a year before 1994). Only funds still in the data are included, which flatters the fund averages. Changes to the plan: large-company winner portfolios were not available, so all-stock deciles were used; trend checks and the real-fund stack were added afterwards.
Sources: Kenneth French momentum deciles (public copy, to Sep 2026), alm0421/alm0421 prices, [S&P factor dashboard, Sep 2026](https://www.spglobal.com/spdji/en/documents/performance-reports/dashboard-sp-500-factor-2026-09.pdf), [Alpha Architect on gold overlays](https://alphaarchitect.com/a-golden-opportunity-to-upgrade-a-60-40/).
