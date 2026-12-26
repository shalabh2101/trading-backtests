# SPMO vs S12 vs SPY (2026-12-25)
Question: does holding SPMO (S&P 500 momentum fund) beat SPY after NJ tax, and does it do S12's job with less work and tax? Rules were committed first (`results/spmo-vs-s12-prereg.md`).

## Verdict
- **SPMO fails the bar: 3 of 6 checks.** Its lead is real for the years it has traded, but it comes from the last few years. There was no lead from 2006 to 2016.
- **S12 fails its test against SPMO.** After this autumn's fall it trails SPMO after tax in all three versions, with about twice the drop. The version in the proposal also trails SPY.
- No proposal. If a momentum sleeve is wanted anyway, SPMO is the better way to hold one.

## Same dates, after tax, to 21 Dec 2026
| | From | S12 | SPMO | SPY | $15,000 became (S12 / SPMO / SPY) |
|---|---|---|---|---|---|
| **S12 as proposed** (1st of month, market filter) | Nov 2015 | **10.3%** | **14.6%** | 11.7% | $45k / $68k / $51k |
| S12 rebalanced on the 15th | Mar 2016 | 14.9% | 15.5% | 12.4% | $67k / $71k / $53k |
| S12 without the market filter | Nov 2015 | 13.7% | 14.6% | 11.7% | $63k / $68k / $51k |

QuantConnect data stop on 25 Sep 2026. To that date after tax: S12 as proposed 13.6%, SPMO 16.6%, SPY 12.4%; on the 15th 18.3% vs 17.6%; no filter 17.3% vs 16.6%. The last three months are an **estimate**: the same code on free prices of today's S&P 500 members (`analysis/spmo/s12_extension.py`; it reproduces 2026 to September as +85% vs QuantConnect's +90%).

**This autumn:** S12 fell about 30-33% from 25 Sep to 24 Dec in all three versions, and about 50% from its June high to 20 Nov. SPMO's worst drop was 27%, SPY's 12%. It held SNDK (-60% since 30 Sep), INTC (-53%), TWLO, MRVL, STX. Drops checked on Robinhood prices.

## SPMO against the six checks (13 Oct 2015 to 21 Dec 2026)
| Check | Result | |
|---|---|---|
| Ahead of SPY after tax | 14.9% vs 12.0% | Pass |
| Ahead in both halves | 13.1% vs 13.2%, then 15.3% vs 9.9% | **Fail** (tie) |
| Ahead without its best 3 years (2020, 2022, 2024) | -0.3 a year before tax | **Fail** |
| Worst drop within 5 points of SPY | -31% vs -34% | Pass |
| Ahead for 70%+ of start months, held 5 years | 87% of 75 (they overlap heavily) | Pass |
| Rebuild ahead of SPY after tax, 2000 to Oct 2015 | 0.5% vs 3.3% | **Fail** |

Lead before tax +2.6 points a year, 95% range -2.0 to +7.3. Beta 1.0. Ahead in 8 of 12 years. MTUM over 13.7 years: 12.5% vs 12.2%, behind since 2020.

| Year | 2015* | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026* |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SPMO | 2.8 | 7.2 | 27.8 | -0.9 | 25.9 | 27.8 | 22.5 | -10.5 | 17.6 | 45.8 | 26.6 | 9.5 |
| SPY | 1.8 | 12.0 | 21.7 | -4.6 | 31.2 | 18.3 | 28.7 | -18.2 | 26.2 | 24.9 | 17.7 | 8.5 |
| S12 as proposed, before tax | | 11.6 | 33.3 | -14.9 | 14.3 | 18.1 | -5.3 | 5.0 | 11.8 | 31.7 | 18.5 | about 29 |

*part years; 2026 to 21 Dec (S12: +90% to 25 Sep, then the estimate).

## Before the fund existed: two sources
The rebuild follows S&P's published method. On the overlap it matches SPMO well: correlation 0.98, 1.0 point a year behind (S&P members); 0.97 and 1.4 to 1.6 behind (500 largest). S&P's own numbers come from [its practitioner's guide](https://www.spglobal.com/spdji/en/documents/education/education-momentum-a-practioners-guide.pdf) (to 30 Jun 2026, back-tested before Nov 2014, no costs), split into separate periods by `sp_backtest_check.py`.

| Before tax, a year | S&P Momentum index | S&P 500 | Rebuild (500 largest) |
|---|---|---|---|
| Mar 1995 - Jun 2001 | 21.0% | 17.4% | |
| Jun 2001 - Jun 2006 | 5.7% | 2.5% | 8.9% |
| **Jun 2006 - Jun 2016** | **7.2%** | **7.4%** | **4.6%** |
| Jun 2016 - Jun 2021 | 19.4% | 17.6% | 19.5% |
| Jun 2021 - Jun 2026 | 23.8% | 13.4% | 20.1% |

- Both agree there was no lead from 2006 to 2016. Most of the lead is from 2021 to June 2026, before the autumn fall.
- The dot-com drop was -59% for the index vs -47% for the S&P 500 (S&P's figures); the rebuild fell 69%. Plan for a deeper drop than SPY's.
- The rebuild's 2000-2001 loss is probably too harsh: the 500 largest companies include bubble stocks S&P never admitted. Before 2010, S&P's own figures are the fairer guide, but S&P built that history after the fact.

## What this changes for S12
- The S12 proposal quotes 16.4% vs 11.0% (2005-26). That used the 500 largest companies. **On its actual universe, S&P 500 members,** the proposed version made 12.1% after tax vs SPY 12.4% from 2010 to 25 Sep 2026, before the autumn fall.
- The rebalance day matters more than thought: 15.4% vs 17.7% a year before tax (members, 2010-26, market filter on), 17.5% vs 23.1% (500 largest, 2005-26). The earlier "passes the calendar test" was for the version without the filter.
- The quoted 41% worst drop is out of date: about 50% this year.

## All QuantConnect accounts, to 25 Sep 2026
See `results/spmo/compare_spy.txt` and `results/spmo/compare_top500.txt`. On the 500 largest companies S12 stays well ahead of SPY after tax (from 2005: 13.8% on the 1st, 17.8% on the 15th, vs 9.6%), again before the autumn fall and with a 44% or 39% worst drop.

## Method and limits
- QC project 41662446, `quantconnect/spmo_vs_s12_qc.py`: several accounts side by side from daily closes, no broker orders. Sells at the first day's close, buys at the next, 10 bps a side, idle cash at the T-bill rate. The no-filter version made 19.0% a year from 2010, against 18.0% in the earlier order-based run (which also paid commissions and filled at different times).
- S12's dividends are taxed as part of the gain. SPMO and SPY: dividends 21.4% yearly, the rest at 21.4% on sale.
- In the last-three-months estimate, tax assumes the fall cancels this year's short-term gains.
