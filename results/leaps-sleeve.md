# SPY LEAPs sleeve (deep ITM long calls, ~2x exposure) — QuantConnect results

Algorithm: `quantconnect/leaps_sleeve_qc.py`. Real SPY hourly option quotes, 2010-03 to 2026-09. The algorithm is the sleeve on its own; blends with SPY are computed afterwards on weekly closes.
Rules (run A): buy ~80-delta SPY calls ~18 months out, sized so exposure = 2x the sleeve; spare cash in SHY; roll yearly. No margin, no naked options.

## Run A — 2x exposure

QC backtest: *Alert Apricot Dinosaur*. 17 rolls, 66 orders, fees $1.9k.

| Metric (weekly closes) | LEAPs sleeve | SPY |
|---|---|---|
| Annual return, pre-tax | **23.1%** | 14.2% |
| Max drawdown | **50.1%** (Jan → Oct 2022) | 31.8% (Feb → Mar 2020) |
| Sharpe (weekly) | 0.81 | 0.90 |
| 2022 | −43.0% | −17.3% |
| 2020 crash (Feb–Mar) | −46.8% | −31.8% |
| 2018 Q4 | −31.5% | −17.1% |
| Weekly correlation with SPY | 0.99 | 1 |

- QC's own drawdown figure (69.6%) is an artifact: two bad option marks on 7–8 Apr 2010 briefly valued the sleeve at ~$295k. Weekly closes remove it.
- Cost of the leverage looks modest: 2x SPY's 14.2% minus financing and volatility drag lands near 23%.
- **Tax flaw in run A:** each roll was held 363–364 days, one day short of long-term treatment, so every gain would have been short-term (35%). Fixed in the algorithm: roll after 367 days (or 120 days left).

### Blended with SPY (yearly rebalance, weekly closes)

| LEAPs share | Return/yr | Max drawdown | Sharpe | 2022 |
|---|---|---|---|---|
| 0% (SPY) | 14.16% | 31.8% | 0.90 | −17.3% |
| 10% | 15.17% | 33.4% | 0.88 | −19.9% |
| **20%** | **16.15%** | **34.9%** | **0.87** | **−22.4%** |
| 30% | 17.11% | 36.4% | 0.86 | −25.0% |
| 50% | 18.95% | 39.4% | 0.85 | −30.1% |
| 100% | 23.10% | 50.1% | 0.81 | −43.0% |

- 80/20 adds ~2.0 pts/yr over SPY for ~3 pts more drawdown and ~5 pts more loss in a 2022-type year. Over rolling 5-year windows: +1.6 pts/yr median, range −3.5 to +3.0.
- Sharpe falls slightly: this is **more market exposure (leverage), not an edge**. 80% SPY + 20% 2x LEAPs behaves like ~120% SPY.

## Caveats
- 2010–2026 was one of the strongest bull markets on record; leverage looks best in exactly that kind of period.
- **No 2008 in the data.** SPY fell ~55% peak to trough; 2x deep-ITM calls would likely have lost most of their value. In a flat decade (2000–2012) leverage plus option costs would lag.
- The sleeve's 50% drawdown breaks the trading account's −20% kill switch; as 20% of the whole portfolio, the total drawdown rises from ~32% to ~35%.

**Verdict:** the only test so far that raised return above SPY — but by taking more of the same risk, not by finding an edge. A sizing decision (how much equity risk to carry), not a trading strategy.

## Run A again — with the 367-day roll (tax fix)

QC backtest: *Jumping Red Parrot*. Same rules, rolls after 367 days.

| Metric (weekly closes) | LEAPs sleeve | SPY |
|---|---|---|
| Annual return, pre-tax | **22.4%** | 14.1% |
| Annual return, after tax (rough) | **~19–21%** | ~13.5–14% |
| Max drawdown | 50.4% (Mar 2020 low) | 31.8% |
| 2022 | −43.4% | −17.3% |
| Beta to SPY (weekly) | 1.98 | 1 |

- 13 of 16 rolls held 366–369 days: ~81% of gross gains now long-term (21.4%) instead of short-term (35%). Total tax ~$0.56M on a $2.95M gain; after-tax return depends on when the tax is paid (range shown).
- Three rolls were still short-term (346, 346, 363 days): the chosen expiry was too close, so the 120-day safety exit fired first. Fixed: expiries must now be at least 500 days out.
- Pre-tax result within 0.7 pt/yr of the first run: the roll date matters little, the leverage is what drives everything.
- As a 20% sleeve: roughly +1.7 pts/yr after tax over SPY, for the same higher drawdowns as before.

Verdict unchanged: leverage, not edge. Still missing: 1x control (cost of holding SPY through calls) and a 2008 estimate.

## Run C — 1x control (cost of owning SPY through calls)

QC backtest: *Hipster Yellow Green Pelican* (`RUN_LEV_1 = True`; same roll dates as the 367-day run, i.e. before the 500-day expiry fix).

| Metric (weekly closes) | 1x calls | SPY |
|---|---|---|
| Annual return, pre-tax | **12.0%** | 14.2% |
| Max drawdown | 29.2% (Oct 2022) | 31.8% (Mar 2020) |
| Beta to SPY | 0.92 | 1 |

- Holding SPY through deep ITM calls costs about **2.2 pts/yr**: roughly half from running slightly under 1x (delta drifts, cash in SHY), half from option costs (bid/ask on rolls, the financing built into call prices).
- Lagged SPY in 15 of 16 years; worst in 2022 (−7.7 pts) and 2012 (−4.7).
- Read-across to 2x: 2 x 14.2% = 28.4% before costs vs 22.4% achieved, so leverage through calls cost about 6 pts/yr at 2x — still a net gain in this bull market, but only because SPY returned far more than the cost of borrowing.
- The leverage only pays while SPY's return beats roughly 3%/yr per extra unit of exposure; in a flat or falling decade it loses on both counts.

## 2008 estimate (model-priced) — 2026-12-12

Script: `analysis/leaps_2008_model.py` (runs: `leaps_2008_model_runs.csv`). SPY and VIX daily closes 2006–2011 from Robinhood; calls priced with Black-Scholes at VIX x 0.8 / 0.9 / 1.0, 1% half-spread on every trade, same rules as the QC algorithm (2x, ~80 delta, ~540 days, roll after 367 days). Started on each of the 24 months Jul 2006 – Jun 2008 and held to Dec 2011, because the outcome depends heavily on where the yearly roll falls.

| IV = VIX x 0.9 (middle case) | Best start | Median start | Worst start | SPY |
|---|---|---|---|---|
| Sleeve, calendar 2008 | −44.8% | **−54.0%** | −58.3% | −37.0% |
| Sleeve, worst peak-to-trough | −48.1% | **−68.9%** | −79.4% | −48.7 to −54.7% |
| Sleeve, return/yr to Dec 2011 | +8.7% | −0.1% | −13.4% | −2.8 to +1.8% |
| 80/20 blend, worst peak-to-trough | −47.4% | **−57.4%** | −60.1% | −54.7% |

- The other volatility assumptions move these by only 2–3 points.
- **The model is optimistic.** Over Mar 2010 – Dec 2011, where real prices exist, the model made +29.6% against +20.6% in QuantConnect, with a smaller drawdown. Real 2008 losses were probably worse than the table.
- The sleeve is not wiped out: calls can't go below zero, part of the money sits in T-bills, and the yearly roll re-buys at the lower level, so it rides the 2009 rebound with leverage. Starting near the 2007 peak, though, it lost up to ~80% and was still deeply behind by 2011.
- At 20% of the portfolio the extra damage is modest: the whole-portfolio worst drop goes from ~55% (SPY) to ~57–60%.

**What it means:** in a 2008-type crash, expect the 2x sleeve to lose roughly two-thirds of its value peak to trough, and possibly more. The extra ~2 pts/yr in a bull market is paid for with that.

## 2008 model: 2x vs 1.5x vs 2x with a crash brake — 2026-12-12

Crash brake: on the first trading day of each month, if SPY's last month-end close is below its 10-month average, cut the sleeve to 1x (sell calls); when it closes back above, rebuild to 2x. Model as above (IV = VIX x 0.9), every start month Jul 2006 – Jun 2008, held to Dec 2011. Runs: `leaps_2008_variants.csv`.

| Median start (worst start) | 2x | 1.5x | **2x + brake** | SPY |
|---|---|---|---|---|
| Sleeve, calendar 2008 | −54.0% (−58.3%) | −41.6% (−45.6%) | **−32.1% (−35.3%)** | −37.0% |
| Sleeve, peak-to-trough | −68.9% (−79.4%) | −55.2% (−66.0%) | **−47.4% (−54.4%)** | −54.7% |
| Sleeve, return/yr to Dec 2011 | −0.1% (−13.4%) | +1.6% (−8.9%) | **+4.7% (−2.9%)** | −0.8% (−2.8%) |
| 80/20 portfolio, peak-to-trough | −57.4% (−60.1%) | −54.6% (−57.0%) | **−52.4% (−54.6%)** | −54.7% |

- The brake turned 2008 from the strategy's worst case into roughly SPY's: SPY was already below its 10-month average by early 2008, so the sleeve rode most of the crash at 1x.
- 1.5x helps less than the brake and gives up bull-market return all the time.
- The brake's cost shows up in choppy markets (2011, 2015–16, 2018, a fast V like 2020), which the 2008 window barely tests — that is what QC runs D and E (2010–2026, real prices) measure.
- Tax note: brake sells and re-buys create short-term gains or losses, and lots bought on a brake-off date are held under a year at the next roll.

## Run D — 1.5x (real prices, all fixes in)

QC backtest: *Muscular Black Falcon* (`RUN_LEV_15 = True`). All 16 rolls held 367–368 days, so every gain is long-term (the 500-day expiry fix works).

| Weekly closes | 1x (run C) | **1.5x (run D)** | 2x (run A) | SPY |
|---|---|---|---|---|
| Return/yr, pre-tax | 12.0% | **18.1%** | 22.4% | 14.2% |
| Max drawdown | 29.2% | **39.0%** (Mar 2020) | 50.4% | 31.8% |
| 2022 | — | **−32.7%** | −43.4% | −17.3% |
| 2018 | — | −13.4% | −17.9% | −5.4% |
| Sharpe (weekly) | — | 0.81 | 0.81 | 0.90 |
| 80/20 with SPY: return / max drawdown | — | **15.1% / 33.3%** | ~16.2% / ~35% | 14.2% / 31.8% |

- Return and drawdown scale almost linearly with leverage; return per unit of risk is the same at 1.5x and 2x. Choosing the leverage is choosing how big a loss you can sit through, not a better strategy.
- QC's own 63.2% drawdown figure again includes the Apr-2010 bad option mark; weekly closes give 39.0%.

## Run E — 2x with crash brake (real prices)

QC backtest: *Calculating Light Brown Guanaco* (`RUN_BRAKE = True`). 15 brake-on / 15 brake-off switches in 16.5 years, 141 orders.

| Weekly closes | 2x (A) | 1.5x (D) | **2x + brake (E)** | SPY |
|---|---|---|---|---|
| Return/yr, pre-tax | 22.4% | 18.1% | **17.8%** | 14.2% |
| Max drawdown | 50.4% | 39.0% | **47.9%** (to Mar 2023) | 31.8% |
| 2022 | −43.4% | −32.7% | **−42.7%** | −17.3% |
| 2018 | −17.9% | −13.4% | −18.3% | −5.4% |
| 2015 | −6.2% | −3.9% | −12.0% | +0.7% |
| Sharpe (weekly) | 0.81 | 0.81 | **0.75** | 0.90 |
| 80/20 with SPY: return / max drawdown | ~16.2% / ~35% | 15.1% / 33.3% | 15.1% / 32.4% | 14.2% / 31.8% |

- **The brake whipsawed.** It cut to 1x after drops and rebuilt after rebounds — selling low and buying back higher 15 times: e.g. sold Jan 2019 at $37.31, rebought Mar 2019 at $61.98; in 2022–23 it flipped five times (sold May 2022 at $92.55, rebought Dec at $85.02, sold Jan 2023 at $60.70, rebought Feb at $75.69).
- It helped in 2020 (cut on 2 Mar, rebuilt in June: +37.9% vs +30.6% for plain 2x) but did almost nothing in 2022 and hurt in 2015 and 2018–19.
- Worse than plain 1.5x on return, drawdown and Sharpe, with twice the trades and many short-term gains.
- The 2008 model flattered it: 2008 was one long, clean downtrend, the best case for a trend brake. 2010–2026 was mostly sharp dips and V-shaped recoveries, the worst case.

**Verdict:** the brake is not worth it as designed. It is insurance that pays only in slow, prolonged bear markets (2000–02, 2008) and costs in every choppy year. **1.5x is the better way to cut risk**: same return as the brake, a smaller drawdown, no extra trades, all gains long-term.

## Next
- ~~Run C (1x control)~~ done: ~2.2 pts/yr cost. Run B (3x) optional.
- ~~Model-priced 2008 estimate~~ done: median −69% peak-to-trough for the sleeve, −57% for the 80/20 portfolio.
- Rerun A with the 367-day roll for the after-tax figure.
