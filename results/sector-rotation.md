# Sector rotation vs SPY (step 1 of the sector-LEAPs idea) — QuantConnect results

Algorithm: `quantconnect/sector_rotation_qc.py`. 9 SPDR sector ETFs + SMH, 12-1 momentum, daily adjusted data 2000-01 to 2026-09, 5 bps slippage + IB fees. No leverage.

## Run 1b — yearly, hold the #1 sector (switch only after 367 days)

QC backtest: *Retrospective Asparagus Armadillo*. Trades CSV: `qc_sector_rot_1b_trades.csv`.

| Weekly closes | Rotation 1b | SPY |
|---|---|---|
| Return/yr, pre-tax, 2000–2026 | **11.3%** | 8.25% |
| 2000–2009 | 3.0% | −0.9% |
| 2010–2026 | 16.7% | 14.2% |
| Return/yr, after tax (rough) | **~9.5–10%** | ~7.5–8% |
| Max drawdown | 52.4% (Mar 2009) | 54.6% |
| Sharpe (weekly) | 0.58 | 0.54 |
| Correlation with SPY | 0.68 | 1 |

- 18 picks in 26 years: XLY ×5 (plus holds), SMH ×4, XLU ×3, XLE ×2, XLV, XLK, XLP, XLB. Every holding lasted 366–368 days, so **all gains were long-term** (~$352k tax on $1.65M realized).
- Beat SPY in 14 of 26 years; rolling 5-year gap: median +3.1 pts/yr, worst −5.1, best +17.4.
- **The edge rests on three years:** 2007 (XLE +38% vs +6%), 2020 (SMH +59% vs +16%) and 2022 (XLE +15.5% vs −17.3%). Without those, the average yearly excess is **−0.8 pts**.
- Average yearly excess +3.4 pts with a standard deviation of 16.3 over 26 years: t ≈ 1.1. **Not statistically distinguishable from luck.** Bad years too: 2023 (−0.2% vs +26%), 2025 (+7% vs +17%), 2026 (−6% vs +11%).
- Only 18 decisions, one sector at a time: the result depends heavily on which day each year the switch happens.

**Status: promising, not proven.** First strategy in the queue to beat SPY after tax in a backtest, but the margin comes from three lucky-or-skilful years and could be a calendar artefact.

## Robustness checks needed before step 2 (LEAPs)
1. Rebalance month: `START_MONTH = 4`, `7`, `10` (same rule, different switch dates). If the edge survives in most, it's the rule; if not, it was the calendar.
2. Run 1b2 (top 2, 50/50): less concentrated.
3. Run 1a (buy-and-hold report): how far apart the sectors were.
4. Run 1c (monthly): responsiveness vs short-term tax.

## Wider universes added (2026-12-12)
`UNIVERSE = "global"` adds EFA, EEM, VGK, EWJ (broad regions only: single small countries add country risk, e.g. the Russia ETF went to ~0 in 2022). `UNIVERSE = "all"` also adds GLD, TLT, IEF, VNQ, DBC. `DUAL = True` holds SHY when the winner can't beat T-bills (absolute momentum, as in Antonacci's dual momentum). Each extra fund is one more chance to fit noise, so the wider runs must pass the same START_MONTH check.

## Robustness: same rule, switching in April (`START_MONTH = 4`)

QC backtest: *Calculating Apricot Fly*. Trades CSV: `qc_sector_rot_1b_m4_trades.csv`. Summary script: `analysis/sector_rot_summary.py`.

| From Apr 2001 | Rotation, April switch | Rotation, January switch | SPY |
|---|---|---|---|
| Return/yr | **5.7%** | 11.3% | 9.75% (from Apr 2001) |
| 2010–2026 | 7.7% | 16.7% | 14.2% |
| Max drawdown | 55.5% | 52.4% | 54.6% |
| Beat SPY | 12 of 25 years | 14 of 26 | — |
| Mean yearly excess (t) | −3.5 pts (t −1.5) | +3.4 pts (t +1.1) | — |

- Different picks entirely: April missed SMH in 2020 (held XLU, −10.7% vs +16.4%) and held XLE into 2022's second half (−25.7%).
- Moving the switch date by three months swung the result by ~7 pts/yr. **The January result was mostly calendar luck**, not a reliable rule.

## Robustness: July switch (`START_MONTH = 7`)

QC backtest: *Pensive Fluorescent Yellow Hamster*. **4.7%/yr vs SPY 9.6%** (from Jul 2001); 2010–2026 8.1% vs 14.2%; max drawdown 55.8%; beat SPY in 8 of 25 years; mean yearly excess −4.0 pts (t −1.7).

| Switch month | Return/yr | SPY (same start) | Gap |
|---|---|---|---|
| January | 11.3% | 8.25% | **+3.0** |
| April | 5.7% | 9.75% | −4.1 |
| July | 4.7% | 9.6% | −4.9 |

Two of three switch months lose to SPY by 4–5 pts/yr. **Verdict for yearly single-sector rotation: Failed** — the January result was the lucky calendar draw. October not needed to decide.

## Correction (2026-12-12): rejected buys invalidated the start-month comparison

Every run had buy orders that QuantConnect rejected (status Invalid) on switch day; the algorithm then sat in cash until the next yearly switch (or, if the same sector was picked again, indefinitely):
- January: SMH, Mar 2026 (small effect).
- April: XLU 2007, XLK 2020, XLE 2022, XLF 2025 (large effect).
- July: XLP 2009, SMH Aug 2023 (missed SMH's 2023–24 run).
- October (*Virtual Brown Manatee*, 12.5%/yr vs SPY 10.2%): SMH Nov 2023, then in cash through 2026 (0% in 2024–26).

Cause: the sale of the old sector and the buy of the new one were sent together; the buy was checked against buying power before the sale filled. **Fix:** sell on day 1, buy on day 2, retry any rejected buy daily, and log rejections. The April/July "Failed" verdict above is withdrawn until all four start months are rerun with the fixed code.

## Rerun with the fixed code — January (`START_MONTH = 1`)

QC backtest: *Measured Violet Chimpanzee*. **No rejected orders.** Trades CSV: `qc_sector_rot_fixed_m1_trades.csv`.

| From Jan 2000 | Rotation (fixed) | Rotation (buggy run) | SPY |
|---|---|---|---|
| Return/yr | **8.8%** | 11.3% | 8.3% |
| 2000–2009 | −1.3% | 3.0% | −0.7% |
| 2010–2026 | 15.3% | 16.7% | 14.2% |
| Max drawdown | **61.8%** | 52.4% | 54.6% |
| Beat SPY | 12 of 26 years | 14 of 26 | — |
| Mean yearly excess (t) | +2.5 pts (t 0.85) | +3.4 (t 1.1) | — |

- The first pick is now made in Jan 2000 (XLK at the dot-com top), which the buggy run had skipped.
- About 30% of holdings were still 1–3 days short of a year (sale counted from the switch date, buy a weekend later). Fixed: the holding period now counts from the actual buy date.
- With the bug removed, January is roughly a tie with SPY before tax, with a deeper drawdown; after tax it is likely behind (gains realised yearly vs SPY's deferral).

## Rerun with the fixed code — April (`START_MONTH = 4`), run by Claude in QuantConnect

Backtest *Claude sector rotation START_MONTH=4* (launched and pulled through Sam's QuantConnect session; compact results in `raw_outputs/qc_sector_rot_fixed_m4.json`). No rejected orders; all 23 holdings held over a year.

| From Apr 2000 | Rotation (fixed) | SPY |
|---|---|---|
| Return/yr | **6.1%** | 8.2% |
| 2000–2009 | −6.6% | −1.1% |
| 2010–2026 | 14.4% | 14.1% |
| Max drawdown | **67.4%** | 53.5% |
| Beat SPY | 14 of 26 years | — |
| Mean yearly excess (t) | +0.6 pts (t 0.27) | — |

Lost 51% in 2008 (held XLE from May 2008) vs SPY −40%.

## July and October reruns (fixed code, run by Claude in QuantConnect) and verdict

No rejected orders in any of the four fixed runs; every holding was held over a year (median 370 days).

| Switch month | Return/yr | SPY (same start) | Gap | Max drawdown (SPY ~54%) | Beat SPY | Mean excess (t) | Excess without best 3 years |
|---|---|---|---|---|---|---|---|
| January | 8.8% | 8.3% | +0.4 | 61.8% | 12/26 | +2.5 (0.85) | −1.3 |
| April | 6.1% | 8.2% | −2.1 | 67.4% | 14/26 | +0.6 (0.27) | −1.7 |
| July | 10.1% | 8.45% | +1.6 | 70.8% | 10/26 | +4.5 (1.08) | −1.7 |
| October | 9.7% | 8.5% | +1.2 | 58.0% | 12/26 | +2.7 (0.83) | −1.5 |
| **Average** | **8.7%** | **8.4%** | **+0.3** | **64.5%** | | | |

- Before tax, yearly single-sector rotation is a coin flip around SPY (+0.3 pts/yr on average across switch months, none statistically significant).
- Every version had a **deeper drawdown** than SPY (58–71% vs ~54%), and lost more in 2000–2009 in all four.
- In every version the edge disappears without its three best years (one lucky sector call each: XLE 2005/2007/2022, SMH 2020/2024–26).
- After tax it falls behind: gains are realised every year (long-term, ~21.4%) while SPY's are deferred.

**Verdict: Failed.** No reliable edge, more risk. Step 2 (LEAPs on the winning sector) is dropped. Remaining question: the wider universe with dual momentum (`UNIVERSE = "all"`, `DUAL = True`).

## Wider universe + dual momentum (run by Claude in QuantConnect)

Universe "all" (10 US sectors + EFA, EEM, VGK, EWJ + GLD, TLT, IEF, VNQ, DBC), `DUAL = True` (hold SHY when the winner can't beat T-bills).

| From Jan 2000 | Yearly (Jan) | **Monthly** | SPY |
|---|---|---|---|
| Return/yr, pre-tax | 8.0% | **11.3%** | 8.4% |
| 2000–2009 | −10.2% | −5.9% | −0.5% |
| 2010–2026 | 20.6% | 22.9% | 14.2% |
| Max drawdown | 69.1% | 63.0% | 54.6% |
| 2008 | −41.1% | −50.8% | −39.5% |
| Beat SPY | 16 of 26 years | 17 of 26 | — |
| Mean yearly excess (t) | +1.8 (0.52) | +5.6 (1.20) | — |
| Excess without best 3 years | −1.6 | −1.2 | — |
| Holdings over a year (tax) | 100% | **1.9%** (median hold 33 days) | — |

- **The T-bill switch did not protect in crashes.** 12-1 momentum looks back a year and skips the last month, so in 2008 the winners (energy in the yearly run; similar in the monthly run) were still "up" when they collapsed. SHY was bought only 3 times in 26 years in the monthly run; 2008 was worse than SPY in both.
- **Monthly beats SPY before tax (11.3% vs 8.4%)** but almost every gain is short-term: ~$328k tax on $1.1M realised, roughly a third of each year's gain. After tax it lands around SPY's after-tax return, with a deeper drawdown.
- The lead is concentrated in 2022–2026 (XLE +62% in 2022, SMH +76% in 2026): recent, theme-driven years, without which the edge is negative.

**Verdict: Failed.** Neither the yearly nor the monthly dual-momentum version is a reliable after-tax improvement on SPY, and both fall harder in crashes. Monthly dual momentum is the only version with a plausible pre-tax edge; it would only make sense inside a tax-free account (a Bucket 1 / advisor question), and even there it relies on a few recent years.
