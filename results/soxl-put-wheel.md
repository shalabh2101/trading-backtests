# SOXL puts 50% below the price, with tiers and the wheel (UP Vibe) — FAILED

*2026-12-23. Video: "How to Make Money With SOXL Selling Options", https://www.youtube.com/watch?v=ijQPtyUyGPM. Code: `quantconnect/soxl_put_wheel_qc.py` (QC project 41480682), `analysis/soxl_put_extension.py`.*

## Verdict
No version beats SPY, and most don't beat T-bills by much. $74k from Jan 2012 to 21 Dec 2026: the full system ends at about $84k (0.9%/yr, 37% drawdown), T-bills alone $93.5k (1.6%/yr), SPY about $550k (14.3%/yr, 34% drawdown). The best version (hold to expiry) makes 4.1%/yr.

## Rules tested
Stated: red days only, ~1 month, strike 50% below the price, tiers lower down, cash-secured, close at 50% of the premium, no stop, at-the-money one-month calls after assignment, no calls in a new uptrend, sometimes a protective put.
Assumed: decide and trade at 15:00 ET (hourly bars; the posted rules said 15:45); expiry nearest 30 days (21-45); strike at or up to 20% under the target; skip if bid < $0.05; three tiers of 1/3 of equity, tiers 2/3 at -20%/-40% from the tier-1 entry; calls at the first strike >= price held to expiry; uptrend = SOXX above its 50-day average; cash earns BIL's return; sell at bid, buy at ask; $0.05 per contract fees.
Not testable: his support/resistance reading and closing a losing put with a winning one.

## Data
- QC real quotes 3 Jan 2012 to **24 Sep 2026**. SOXL bars stop there on QC, just before SOXL fell about 73% from end-September to end-November.
- 25 Sep to 21 Dec 2026 is an **estimate**: real daily closes, option prices modelled from implied vols of four real contracts (Robinhood) and 10% off mid each side. The put losses are set by the real closing price at expiry; the premiums are modelled.
- Options closed the day before the 2015 and 2021 splits. No early assignment.
- Early years are thin: on 26-70 red days a year no usable strike was listed, and the average bid/ask spread was 90-175% of mid until 2021 (20-50% since).

## Results
| Version | QC to 24 Sep 2026 | Max DD | Estimated 25 Sep-21 Dec | Full period | After tax (est.) | Halves (2012-18 / 2019-26) | Without best 3 years |
|---|---|---|---|---|---|---|---|
| 1 Full system | 2.9%/yr | 15% | -25% | 0.9%/yr | 0.1% | 1.0 / 0.7 | -1.0 |
| 2 Puts only | 2.5% | 15% | -7% | 2.0% | 1.3% | 1.0 / 2.9 | 0.4 |
| 3 All cash in tier one | 3.5% | 46% | -40% | -0.1% | -0.9% | 2.4 / -2.2 | -3.1 |
| 4 Any day | 3.6% | 15% | -2% | 3.5% | 2.3% | 1.2 / 5.6 | 1.7 |
| 5 Hold to expiry | 3.1% | 15% | +16% | 4.1% | 2.7% | 1.1 / 6.8 | 1.5 |
| 6a 30% below | 4.1% | 39% | -39% | 0.7% | -0.5% | 2.0 / -0.4 | -2.3 |
| 6b 40% below | 5.0% | 23% | -34% | 2.2% | 0.8% | 1.7 / 2.6 | -0.3 |
| 7 Full + hedge | -0.9% | 27% | -13% | -1.9% | -2.0% | 0.4 / -3.8 | -3.3 |
| SPY | 13.5% | 31% | | 14.3% | 12.4-13.9% | 11.8 / 14.9 (to Sep) | 10.0 (to Sep) |
| T-bills (BIL) | 1.3% | 0% | | 1.6% | | | |

Extra runs: mid-price fills instead of bid/ask 6.9%/yr to Sep 2026 (not achievable at these spreads); puts only in one tier 2.1%/yr, 48% drawdown; start delayed 10 days: identical (no early strikes), so it is not a real start-date test.

**Collateral earning nothing:** full system 0.9% -> 0.6%/yr; one tier -0.1% -> -1.1%/yr; puts only 2.0% -> 1.6%; any day 3.5% -> 3.0%; hold 4.1% -> 3.6%. The tiers keep only about a quarter of the cash locked on average, one tier locks 72%.

**Where the money came from (full system, to 24 Sep 2026):** +$38.7k = interest $18.0k, puts $17.1k, calls and assigned shares $3.7k. The estimated autumn 2026 loss (about -$29k) wipes out all of the option profit.

**Per trade (full system, QC):** 180 puts, 99% wins, +0.32% of collateral +/- 0.54%, worst -48% (March 2020).

**Every red day, one put held to expiry (removes the luck of which day a slot was free):** 50% below: 823 entries, +0.16% +/- 0.73% (month-clustered), 98.8% wins, worst -59%. Adding 23 estimated entries from autumn 2026 (10 losers, worst -42%): about -0.05%. 40% below: +0.60% +/- 0.76. 30% below: +0.89% +/- 0.86, all before the autumn 2026 crash.

## Yearly returns, % (QC; 2026 to 24 Sep, then with the estimate)
| Version | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 to Sep | 26 est. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Full | 0.7 | 0.6 | 0.3 | 0.9 | 0.9 | 0.7 | 3.1 | 2.5 | -7.3 | 0.6 | 9.5 | 6.2 | 6.9 | 9.5 | 9.0 | -19 |
| One tier | 2.2 | 2.0 | 1.0 | 3.2 | 2.7 | 1.4 | 4.5 | 3.3 | -29.0 | -0.2 | 16.7 | 9.5 | 9.8 | 12.2 | 22.0 | -27 |
| Hold | 0.7 | 0.6 | 0.3 | 0.9 | 0.9 | 0.7 | 3.8 | 2.5 | -6.3 | 1.2 | 8.7 | 6.2 | 7.4 | 8.6 | 10.9 | 29 |
| SPY | 14.2 | 31.2 | 12.9 | 1.2 | 11.1 | 19.8 | -4.1 | 27.8 | 16.2 | 25.8 | -16.5 | 22.9 | 22.1 | 15.8 | 12.0 | |

## Why it fails
- The premium is about 0.1-0.8% of the cash held in calm years and 1-3% in 2022-26. One halving costs 40-60%, which takes years to earn back.
- The autumn 2026 spread between versions (-40% to +16%) comes from one entry date: the 50% exit closed a safe $70 put early and replaced it on 6 October with an $80 put that expired with SOXL at $45.97. That is luck, not a better rule.
- His hedge costs more than the puts earn. His count of three months down more than 50% uses calendar months; November 2026 was -48.6% in this data.

# Follow-up: only sell in a "good market" — FAILED (2026-12-23)

Filters fixed before the run, applied to new puts only (`MODE = "filters"`). All known at entry. "SOXX" is the unleveraged semiconductor ETF.

| Filter | Red-day entries to 24 Sep 2026 | Mean % of cash used, held to expiry (95% CI) | 2012-18 / 2019-26 | SPY over the same days | With autumn 2026 est. | Full system %/yr to Sep | Full period, est. |
|---|---|---|---|---|---|---|---|
| None | 823 | +0.16 +/- 0.73 | 0.32 / 0.05 | 1.05 | -0.05 | 2.9 | 0.9 |
| SOXX > 200-day | 695 | -0.06 +/- 0.87 | 0.28 / -0.32 | 1.05 | -0.37 | 1.9 | -0.1 |
| SPY > 200-day | 721 | -0.05 +/- 0.82 | 0.31 / -0.35 | 0.81 | -0.30 | 2.0 | -0.2 |
| SOXX > 50-day | 558 | -0.12 +/- 1.01 | 0.27 / -0.42 | 0.88 | -0.37 | 2.3 | 0.2 |
| VIX < 20 | 637 | -0.02 +/- 0.93 | 0.30 / -0.37 | 0.61 | -0.33 | 1.8 | -0.4 |
| SOXX > 200-day and VIX < 20 | 585 | -0.08 +/- 1.04 | 0.27 / -0.43 | 0.80 | -0.45 | 1.6 | -0.4 |
| All four | 451 | -0.27 +/- 1.21 | 0.26 / -0.83 | 0.52 | -0.58 | 2.1 | 0.1 |
| Control: SOXX below 200-day | 128 | +1.34 +/- 0.42 | 0.60 / 1.72 | 1.02 | +1.59 | 2.4 | 3.3 |

CIs are clustered by entry month. Strikes 40% below give the same ranking (none +0.60, filters +0.07 to +0.38, control +1.36).

**Return on the cash actually used (full system, to Sep 2026, annualised):** none 5.8%, SOXX>200 1.6%, SPY>200 1.7%, SOXX>50 5.4%, VIX<20 0.8%, SOXX>200+VIX<20 0.0%, all four 5.1%, control 19.0% (only 45 trades, 6% of the cash in use). Idle-cash interest is extra.

**Did a filter avoid the crashes?** No.
- February 2020: on every red day from 14 to 21 February all four lights were green (VIX 14-17). Puts sold then lost up to 59%.
- 6 October 2026: all four green (VIX 15). The $80 put sold that day expired with SOXL at $45.97, about -41% on its cash. Every filter took it.
- The 50-day filter skipped the 24 February 2020 entry that hurt the tiered book, because SOXX had just fallen below its average. That was luck of timing: the same filter was green on the red days from 14 to 21 February, and its red-day average includes 6 losing entries from that month.

**The bad-market control** is the only positive row, because premiums are far richer after a fall. It is not a rule to adopt: it was a control, it rests on 31 entry months, there is no 2008 in the data, and after 35% tax (+0.87%) it is below SPY over the same days (+1.02%, mostly untaxed until sold).
