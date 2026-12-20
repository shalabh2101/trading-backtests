# ETF Rotation Runbook v2 (monthly dual momentum) — independent test, 2026-12-20

**Question (Sam's handoff):** does the 40% sector sleeve (top 3 of 11 SPDR sectors by the 3/6/12-month average return, 12-month return must beat T-bills, buffer at rank 4) beat simple alternatives on MAR (CAGR ÷ max drawdown), and does the whole 4-part portfolio (25% SPY/QQQ, 15% GLD, 20% war chest, 40% sleeve) beat a plain alternative?

**Short answer:** it passes all 7 of the handoff's pre-set bars, so by the handoff's wording it is **"validated"**. But what it validates is a **drawdown reducer, not a return edge**, and nearly all of the benefit comes from the 12-month-vs-T-bills filter, which a single SPY-or-T-bills switch gets just as well. After tax it trails SPY by about 1.5 pts/yr, so it fails the lab's own bar (beat SPY after tax) and is not a Bucket 2 proposal.

## Setup
- QuantConnect project 41299641 (`quantconnect/etf_rotation_qc.py` + `etf_rotation_lib.py` + `etf_rotation_report.py`). The algorithm places no orders: it pulls QC's daily split+dividend adjusted bars (total return) and runs the simulation in Python; only aggregates are logged. `SECTION` picks the report (MAIN, GRID, DETAIL, PORT, EXTRA, CURVES). Debugged first on synthetic data (`analysis/etf_rotation_local_test.py`).
- Data 1998-12 to 2026-09-18 (QC holds back the last ~90 days). First signal 1999-12-31, first trade 2000-01-03.
- Signal on month-end closes, trades at the next day's open. 0.10% per side on every traded dollar, cash legs and monthly re-equalisation included.
- Cash = 3-month T-bill yield (QC Treasury dataset) until BIL (May 2007), BIL until SGOV (Jun 2020); same series for the hurdle and for cash returns.
- Drawdowns are on **daily** closes unless marked "month-end". The runbook's numbers were month-end.
- Raw outputs: `results/etf-rotation-v2/qc_*.txt`, `grid_summary.txt`, `curves_monthly.txt`, chart `equity_drawdown.png`.

## Implementation check (section 10)
November 2026 can't be checked (QC data ends Sep 18). Earlier live signals:
| Month-end | Notion log | This engine | Match |
|---|---|---|---|
| Jun 30, 2026 | XLK 42.65, XLI 20.77, XLE 13.07 | XLK 42.5, XLI 20.7, XLE 12.3 | Yes (same 3, same order) |
| Jul 31, 2026 | (logged on 2026-08-31) XLK 22.26, XLE 20.56, XLV 14.95 | XLK 22.1, XLE 19.9, XLV 14.9 | Yes |
| Aug 31, 2026 | no entry | XLE 25.4, XLK 25.1, XLV 16.1 | — |

- The Notion entry dated **2026-08-31 actually carries the July month-end numbers** (it ran before the Aug 31 close). Harmless, but the log's date is misleading.
- June filter: Notion has XLF failing (12m 3.97% < SGOV 3.99%); QC has XLF passing (4.0% vs 3.91%). A 0.1-pt knife-edge from vendor data; it didn't change the target.

## Sector sleeve vs benchmarks (Jan 2000 – Sep 2026)
| | CAGR | Max DD (daily) | Max DD (month-end) | MAR | Sharpe | After tax (rough) |
|---|---|---|---|---|---|---|
| **Rotation sleeve** | **8.6%** | **−32.1%** | −25.5% | **0.27** | 0.58 | **5.6%** |
| Equal-weight sectors (11, phased) | 8.7% | −53.5% | −49.1% | 0.16 | 0.52 | 5.7%* |
| SPY buy-and-hold | 8.3% | −55.2% | −50.8% | 0.15 | 0.49 | **7.1%** |
| Top 3, no filter | 8.8% | −44.2% | −38.8% | 0.20 | 0.56 | — |
| Top 3, no buffer | 8.7% | −31.9% | −25.9% | 0.27 | 0.58 | — |
| 60/40 SPY/AGG | 6.4% | −35.7% | −32.3% | 0.18 | 0.51 | — |
| *Not in the handoff:* SPY if its 12m return > T-bills, else T-bills | 8.4% | −33.7% | −23.1% | 0.25 | 0.63 | 5.5% |
| *Not in the handoff:* equal-weight all sectors that pass the filter | 6.8% | −26.3% | −16.7% | 0.26 | 0.59 | 4.5% |

After tax: rotation and EW rows = each year's gain taxed at 35% (NJ short-term, crude); SPY = 21.4% on the gain at the end plus a dividend drag. *EW rebalanced monthly would realise far less than this assumes.

- Trades ≈ 12/yr, turnover ≈ 237%/yr, 9.9% of slot-months in cash.
- The sleeve's worst drawdown is **Covid, Feb–Mar 2020 (−32%)**: a month-end filter can't react to a one-month crash. In 2008 it went fully to cash from October and lost 20% vs SPY −37%.
- 2022: +6.3% vs SPY −18.2% (runbook claimed +5.7%: confirmed).
- **Since March 2009: 11.3%/yr vs SPY 16.6% and EW 15.0%.** Rolling 3-year windows vs SPY: won 46% overall, **16% since 2013**. The whole edge is 2000–02 and 2008.
- Yearly excess return vs EW: −0.7 pts/yr (t −0.37); vs SPY −0.6 (t −0.30). Without the best 3 years: −2.8 and −3.3. **No return edge; the MAR win is all drawdown.**
- Dropping XLK or XLE from the universe: MAR 0.23 / 0.22 (still above EW's 0.16), CAGR 7.4% / 7.2%. Not dependent on one sector, but both helped.
- Most-held: XLK 38% of months, XLE 34%, XLY 33%, XLF 30%, XLB 30%, XLU 27%, XLI 25%, XLV 20%, XLP 16%, XLC 14%, XLRE 4%.

### Year by year (%)
| Year | Sleeve | EW sectors | SPY | 60/40 |
|---|---|---|---|---|
| 2000 | −2.9 | 2.9 | −8.2 | −2.4 |
| 2001 | −14.6 | −6.8 | −12.0 | −5.6 |
| 2002 | −1.0 | −18.5 | −22.0 | −12.9 |
| 2003 | 18.2 | 28.6 | 28.1 | 16.6 |
| 2004 | 15.3 | 14.0 | 11.0 | 8.2 |
| 2005 | 16.6 | 7.9 | 4.7 | 3.8 |
| 2006 | 12.9 | 16.2 | 15.7 | 10.9 |
| 2007 | 16.3 | 9.5 | 5.4 | 6.0 |
| 2008 | −20.0 | −35.4 | −36.8 | −21.2 |
| 2009 | 7.8 | 28.0 | 26.2 | 17.2 |
| 2010 | 16.7 | 16.2 | 15.1 | 12.1 |
| 2011 | 0.3 | 3.0 | 1.9 | 4.5 |
| 2012 | 7.0 | 14.8 | 16.1 | 11.2 |
| 2013 | 37.6 | 30.9 | 32.2 | 17.5 |
| 2014 | 5.4 | 13.3 | 13.5 | 10.5 |
| 2015 | −0.2 | −1.3 | 1.3 | 1.2 |
| 2016 | 3.5 | 14.0 | 12.0 | 8.2 |
| 2017 | 16.6 | 18.4 | 21.7 | 14.2 |
| 2018 | −3.4 | −5.9 | −4.6 | −2.5 |
| 2019 | 23.3 | 28.0 | 31.2 | 22.0 |
| 2020 | 9.5 | 10.4 | 18.3 | 14.9 |
| 2021 | 14.3 | 29.8 | 28.7 | 15.7 |
| 2022 | 6.3 | −10.7 | −18.2 | −15.8 |
| 2023 | 14.1 | 16.9 | 26.2 | 17.7 |
| 2024 | 22.3 | 16.3 | 24.9 | 15.0 |
| 2025 | 11.8 | 13.3 | 17.7 | 13.5 |
| 2026 (to Sep 18) | 12.6 | 10.3 | 12.6 | 7.0 |

Worst 5 months: Sep 2008 −10.6% (XLE/XLP/XLB), Mar 2020 −10.4% (XLK/XLC/XLU), Sep 2022 −9.7% (XLE/XLU/XLP), May 2010 −8.6%, Sep 2001 −8.4%.

## Random-3 control (1,000 runs: 3 random sectors from those passing the filter each month)
MAR 5th/50th/95th percentile 0.14 / 0.20 / 0.26; the sleeve's 0.27 is at the **97th percentile**. CAGR median 6.7%, 95th 8.2% vs the sleeve's 8.6%. The ranking adds something over random picks, but only just clears the bar.

## Robustness grid (260 factorial cells + 6 one-at-a-time)
- 91% of the 260 cells beat EW's MAR; 95% beat SPY's MAR (runbook claimed 96% of 54: **reproduced**). Factorial MAR p10/50/90 = 0.16/0.23/0.28.
- **The filter is the whole story:** with the 12m-vs-cash filter every cell beat EW (median MAR 0.25); with no filter the median is 0.18 (EW 0.16), i.e. roughly a tie. Lookback, N and buffer barely matter except the 3-month-only lookback (worse).
- Signal on the 1st trading day: MAR 0.29; mid-month: 0.25. Costs 0% / 0.25%: MAR 0.28 / 0.24 (EW 0.16). 9-sector universe: 0.26 (EW9 0.17). Drift instead of re-equalising: 0.26.
- **Start-date spread (Jan 2001…Jan 2015 starts): CAGR 9.1%–12.1%, a 2.9-pt spread** (runbook claimed 0.8: **refuted**). MAR beat EW in 14 of 15 starts, beat SPY in only 8 of 15; **every start from 2009 on loses to SPY on MAR** (e.g. 2012 start 0.37 vs SPY 0.44).

## Full portfolio (Jan 2005 – Sep 2026; GLD starts Nov 2004)
| | CAGR | Max DD (daily) | MAR | Sharpe |
|---|---|---|---|---|
| **Portfolio, base** (month-end war-chest check, refill at new SPY high, July reset) | **10.3%** | **−30.9%** | **0.33** | 0.84 |
| daily war-chest check | 10.4% | −31.6% | 0.33 | 0.84 |
| refill only at the annual reset | 10.8% | −30.9% | 0.35 | 0.86 |
| quarterly reset / never reset | 10.3% / 10.7% | −30.8% / −29.2% | 0.34 / 0.37 | |
| same weights, EW sectors instead of rotation | 10.3% | −41.6% | 0.25 | 0.77 |
| **no war chest** (60% sleeve) | 11.4% | −29.1% | 0.39 | 0.85 |
| 60/40 | 7.9% | −35.7% | 0.22 | 0.68 |
| SPY | 10.9% | −55.2% | 0.20 | 0.66 |

- After tax (rough): the sleeve's tax drag is ~3.5 pts/yr since 2005, so the portfolio is ~8.9%/yr vs SPY ~9.4%.
- War chest tranches fired 9 times (month-end check) or 13 (daily); one fired in Jan 2005 because SPY was still 17% below its 2000 high. **The war chest costs return and doesn't reduce the drawdown**: dropping it raises CAGR 1.1 pts with a slightly smaller drawdown. Daily vs monthly checking makes no material difference here.
- Year by year: `results/etf-rotation-v2/qc_port.txt`.

## Pass-bar scorecard (bars fixed in the handoff before any run)
| # | Bar | Result | |
|---|---|---|---|
| 1 | Sleeve MAR > EW, full period and both halves | 0.27 vs 0.16; H1 0.19 vs 0.10; H2 0.35 vs 0.33 | PASS (H2 by 0.02) |
| 2 | MaxDD ≥ 25% shallower than SPY | −32.1% vs −55.2% (limit −41.4%) | PASS |
| 3 | CAGR ≥ EW − 1 pt | 8.6% vs 8.7% | PASS |
| 4 | MAR > 95th pct of random-3 | 0.27 vs 0.26 (97th pct) | PASS (barely) |
| 5 | ≥ 75% of grid beats EW MAR | 91% | PASS |
| 6 | Portfolio MAR > 60/40 and > static sleeve | 0.33 vs 0.22 and 0.25 | PASS |
| 7 | Still beats EW at 0.25%/side | 0.24 vs 0.16 | PASS |

**Handoff verdict: "validated" (7 of 7).** Lab verdict: **a genuine drawdown reducer that does not beat SPY after tax** (5.6% vs 7.1%/yr), whose benefit is almost entirely the 12-month-vs-T-bills filter and comes from 2000–02 and 2008. A one-ticker "SPY or T-bills" switch does about as well (MAR 0.25 vs 0.27, same CAGR) with a fraction of the trades.

## Claims in the runbook, checked
| Claim | Result |
|---|---|
| 8.41% CAGR, −28.3% MaxDD, MAR 0.30 (2000-02 to 2026-06) | 8.6%, −25.5% month-end / −32.1% daily, MAR 0.34 / 0.27: **reproduced** |
| EW sectors MAR 0.18, SPY 0.17 | 0.18 / 0.16 month-end: **reproduced** |
| 96% of 54 variants beat SPY's MAR | 95% of 260: **reproduced** |
| Start-date CAGR spread 0.8 pts | 2.9 pts: **refuted** |
| 2022 sleeve +5.7% vs SPY −18.2% | +6.3%: **reproduced** |
| Won only 26% of rolling 3-year windows 2013–2026 | 16% vs SPY: **confirmed, slightly worse** |
| "Filter is the difference between −25% and −40% drawdowns" | −32% vs −44% (daily): **confirmed** |
| +GLD improves portfolio MAR | consistent (portfolio 0.33 vs sleeve 0.27), not isolated |

## Ambiguities and how they were resolved
1. Kept holdings re-equalised monthly (drift also run: MAR 0.26).
2. A sector is eligible once it has a close 12 signal-months earlier.
3. Cash: T-bill yield index → BIL (2007-05-30) → SGOV (2020-06-01); one series for hurdle and returns.
4. Random-3 draws only from sectors that pass the filter ("eligible" = passes step 2), no buffer, empty slots in cash.
5. Turnover and costs include cash legs and monthly re-equalisation.
6. War chest: tranches sized on its value at the last SPY all-time high before the drawdown; one firing per episode; episode ends at a new SPY closing high; refill moves the deployed SPY back until the war chest is 20%, leftover joins the core. While an episode is active, the July reset leaves the war chest and deployed SPY alone.
7. **Runbook vs handoff:** the live Notion log treats tranche 1 as a level (2026-12-16 "triggered", 2026-12-19 "back to idle" after a rally). The handoff (and this test) treat it as a one-time event per drawdown: once SPY closed −10.65% from its high on 12-16, tranche 1 has fired for this episode. Decide which one you mean.
8. Portfolio starts Jan 2005 (real GLD); no gold proxy for 2000–04. 60/40 uses cash before AGG (Sep 2003).
9. "Sell, then buy" timing inside one open is assumed (no rejected-order artefacts: it's a simulation, not QC orders).
10. Tax is approximate (yearly gain × 35%); actual lots would defer a little.

## Bottom line for Sam
- As a **return** strategy: no. Over 26 years it ties SPY before tax and trails it by ~1.5 pts/yr after tax; since 2009 it trails by ~5 pts/yr before tax.
- As a **drawdown** tool it works (−32% vs −55%), but the cheap way to get the same thing is one rule: hold SPY while its 12-month return beats T-bills, else T-bills. Same CAGR, about the same drawdown, far fewer trades.
- If the sleeve is kept for comfort, hold it in a tax-free account if possible, and drop the war chest (it lowered return without lowering the drawdown).
