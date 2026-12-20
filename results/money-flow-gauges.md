# Money-flow gauges: can "where money is flowing" improve SIP pacing, lump-sum timing or a LEAP gate? (2026-12-20)

**Plan:** Claude Doc "Money-flow dashboard and deployment test: investigation plan" (approved by Sam 2026-12-20). Gauges, rules and pass bars were fixed in that doc before any run; every variant run is listed below.

**Short answer: no decision rule passes. The gauges describe risk well but do not improve any of the three decisions.**

| Decision | Tested rule vs its default | After-tax result | Verdict |
|---|---|---|---|
| SIP pacing ($1,000/mo SPY/QQQ) | 150% / 100% / 50% by score vs same SIP every month | **−0.06 pts/yr** (−$24k on $320k paid in, 2000–26); worse than all 100 random shuffles of the same scores | Fail |
| Lump sum ($50k SPY) | Stage 1/6 a month while score ≥ 3 vs all in now | When it staged: median **−0.7%** of the sum after 3 years, beat "all in" in **43%** of start months; 2013–26 half median −3.7% | Fail (bars: +1% median, ≥ 50% wins) |
| LEAP gate ($74k, S11 1.5x) | LEAPs only when score ≤ 2, else SPY vs LEAPs always | **−0.96 pts/yr** vs always; worst drawdown −59% vs −66% (a 10% cut, bar needs 25%) | Fail |

The composite also fails bar 3 in the LEAP test (gauge 1 alone did better: −0.64 vs −0.96 pts/yr vs always). Phase 3 (a live tracker as a decision rule) is therefore **not** triggered. What remains is a dashboard to read for context, with today's reading below.

## Setup
- QuantConnect project **41304349** (`quantconnect/money_flow_qc.py` + `money_flow_lib.py` + `money_flow_report.py`; `SECTION` = MAIN, HIST, SIP, LUMP, LEAP). No orders: QC daily split+dividend adjusted bars (total return) for 34 ETFs, CBOE VIX/VIX3M, Treasury 3m/10y yields; the simulation runs inside the algorithm and only aggregates are logged. Smoke-tested on synthetic data (`analysis/money_flow_local_test.py`).
- Data 1998-12 to 2026-09-18 (QC holds back ~90 days). Signals at month-end closes, trades next open, 5 bps per side on ETFs. Cash = 3m T-bill index → BIL → SGOV.
- Lookbacks in trading days (12m = 252, 6m = 126, 3m = 63). Gauge 4 uses LQD vs IEF before HYG has history; gauge 7 skips the dollar leg before UUP; **VIX3M exists in QC only from Sep 2009**, so gauge 8 is the yield-curve leg alone before that.
- Taxes (NJ): long-term 21.4%, short-term 35%, T-bill interest 35% yearly, 1.7% × 21.4% yearly dividend drag on equity held (same for every variant), realized losses carried forward (no refunds), liquidation tax at the end.
- LEAP sleeve: S11 rules (~80-delta calls ~540 days out, 1.5x, roll after 367 days) **priced with Black-Scholes at VIX × 1.0 and a 1% half-spread**, because real QC option data starts in 2010. Calibration: 2010–26 the model makes 19.6%/yr vs S11's real-price 18.1% (drawdown 39.7% vs 39%), so it flatters LEAPs by ~1.5 pts/yr. That bias hits "always" and "gated" alike.
- Variants for every decision: composite; each gauge alone (risk-on/off mapped to the rule's two extremes); composite minus each gauge; score cut-offs ±1; signal on the first trading day and mid-month; halves 2000–12 / 2013–26; drop the best 3 years; random permutations of the same monthly scores ("coin flips").

## Phase 1: the gauges as a dashboard
Chart: `results/money-flow/gauge_history.png`.

How often each gauge was risk-off (2000-01 to 2026-08): US trend 30%, sector breadth 24%, cyclical vs defensive 45%, credit 36%, US vs world 39% (context only), global breadth 24%, safe havens 28%, fear and curve 25%. Composite score distribution over 320 months: 0: 74, 1: 74, 2: 59, 3: 46, 4: 35, 5: 15, 6: 14, 7: 3.

**What the score said about the next 12 months (SPY minus T-bills):**
| Score | Months | Next 3m | Next 12m (±95%, overlap-adjusted) | Avg worst drop in next 12m | Chance of a >15% drop |
|---|---|---|---|---|---|
| 0–1 | 148 | +2.8% | +10.0% ± 7.5 | −6.8% | 15% |
| 2–4 | 140 | +1.4% | +4.8% ± 10.4 | −12.2% | 33% |
| 5–7 | 32 | +1.2% | **+12.9%** ± 32.5 | **−17.2%** | **41%** |

The score is a good **risk** gauge (drawdown risk rises steadily with it) but not a **return** gauge: high scores come near bottoms, so the following year's average return was the best of the three buckets. That is exactly why every rule that "slows down when risk-off" lost money: it under-buys at the cheapest prices (2009 cost the SIP rule −3.0 pts in that year alone).

Per gauge, next-12m excess return when risk-off vs risk-on: US trend 6.2 vs 8.8; breadth 6.1 vs 8.6; cyc/def 4.9 vs 10.7; credit 8.5 vs 12.2; US vs world 4.6 vs 14.6; global breadth 13.5 vs 10.0; havens 14.7 vs 9.4; fear/curve **0.1 vs 10.2** (worst drop −18.8% vs −7.8%). Gauge 8 is the only one with a big return gap, but before 2009 it is curve-only and the sample is small.

**Episodes (monthly composite score):**
- GFC Jun 2007 – Sep 2009: `1222134666435666666556222222` (5+ from Jan 2008 to Jun 2009, back to 2 by Jul 2009).
- Covid Dec 2019 – Sep 2020: `2257753111` (7 in Mar 2020; back to 1 by Jul).
- 2022 Oct 2021 – Jun 2023: `021453436555433432330`.
- Dot-com 2000 – mid-2003: hovered 2–4, rarely 5+ (most gauges didn't exist yet).

## Phase 2: decision tests (all after NJ tax)

### SIP pacing — $1,000/month SPY/QQQ 50/50, Jan 2000 – Sep 2026, $320k paid in
Default: IRR 12.39% after tax (13.60% pre-tax).
| Variant | IRR diff vs default (pts/yr) | Final $ diff |
|---|---|---|
| **Composite (0–1: 150%, 5+: 50%)** | **−0.06** | −$24k |
| Gauge 1 alone | −0.17 | −$63k |
| Gauge 2 / 3 / 4 / 6 / 7 alone | −0.14 / −0.08 / −0.04 / −0.09 / −0.08 | |
| Gauge 8 alone | **+0.14** | +$56k |
| Composite minus g1 / g2 / g3 / g4 / g6 / g8 | −0.01 / −0.02 / −0.03 / −0.05 / −0.04 / −0.06 | |
| First-day / mid-month signal | −0.06 / −0.07 | |
| Cut-offs (fast ≤ lo, slow ≥ hi): 0/4, 0/5, 0/6, 1/4, 1/5, 1/6, 2/4, 2/5, 2/6 | −0.20, −0.07, −0.04, −0.13, −0.06, −0.03, −0.08, −0.03, −0.01 | |
| Halves: 2000–12 / 2013–26 | −0.15 / −0.08 | |
| Random shuffles of the scores (100) | median −0.00, 90th pct +0.01 | composite is below all 100 |

0 of ~30 variants reach the +0.5 pts/yr bar; only gauge 8 alone is positive (+0.14). Fail.

### Lump sum — $50k into SPY, every start month from Jan 2000
"All in now" vs signal staging; difference in after-tax value as % of the $50k. The signal is identical to "all in" when the score is ≤ 2, so the table also shows the months where it actually staged.
| Variant | Starts | Staged | Median when staged | Mean when staged | Staged beat "all in" | Mean w/o best 3 start years |
|---|---|---|---|---|---|---|
| **Composite, judged at 3 years** | 284 | 106 | **−0.7%** | −0.0% | **43%** | −0.9% |
| Composite, judged at 5 years | 260 | 90 | −1.0% | −0.1% | 41% | −1.2% |
| Gauge 1 alone (3 yrs) | 284 | 92 | −1.3% | −0.6% | 42% | −1.1% |
| Gauges alone 2/3/4/6/8 (3 yrs) | | 74/136/96/68/– | −1.9/−1.0/−1.7/−2.4/0.0 | −0.9/−0.0/−0.7/−0.9/−1.0 | 36/40/30/38/50% | |
| Composite minus g1/g2/g3/g4/g6/g7/g8 (3 yrs) | | 85–99 | −1.8/−1.5/−1.3/−0.0/−1.3/−0.1/−1.6 | | 31–49% | |
| Cut-off 1 / 3 (3 yrs) | | 158 / 65 | −1.4 / −2.2 | −0.7 / −1.6 | 38 / 31% | |
| Half 2000–12 / 2013–26 (3 yrs) | | 67 / 39 | −0.1 / **−3.7** | +1.4 / **−2.6** | 48 / 36% | |
| Random shuffles (100), mean diff | | | | median −0.2%, 90th pct 0.0% | composite at 82nd pct | |

- Worst staged start: −22.8% of the sum (3 yrs); best +25.6%. Staging won in 2001–02 and lost in late 2002 – mid 2003 (it waited through the bottom and missed the rebound) and in most of 2013–26.
- **The one useful finding:** if Sam is going to stage anyway, staging by the signal beat a blind 12-month DCA by a median **+4.2%** of the sum (3 yrs), because blind DCA itself trails "all in now" by a median −4.2% (DCA won only 29% of start months).
- Fails bar 1 (+1% median) and bar 7 (≥ 50% of start months). Fail.

### LEAP gate — $74k sleeve, Jan 2000 – Sep 2026 (model-priced calls)
| Variant | Pre-tax | After tax | Max DD | Switches | vs LEAPs always (pts/yr) |
|---|---|---|---|---|---|
| SPY (never LEAPs) | 8.1% | 7.2% | −55.5% | 0 | |
| **LEAPs always** | 12.5% | **12.0%** | −65.7% | 0 | |
| **Composite gate (score ≤ 2)** | 11.2% | **11.0%** | −58.9% | 62 | **−0.96** |
| Gauge 1 alone | 11.8% | 11.3% | −59.4% | 36 | −0.64 |
| Gauges 2/3/4/6/7/8 alone | | 11.5/9.8/9.9/11.9/9.9/11.0 | −60/−59/−62/−60/−67/−57 | | −0.50/−2.15/−2.08/−0.09/−2.05/−0.95 |
| Composite minus g1/g3/g4/g6/g7/g8 | | 11.1/11.3/11.6/11.1/11.8/11.0 | −58 to −60 | | −0.94/−0.66/−0.41/−0.85/−0.14/−0.98 |
| First-day / mid-month signal | | 11.0 / 11.4 | −57.9 / −57.6 | | −0.99 / −0.60 |
| Cut-off 1 / 3 | | 9.3 / 11.8 | −58.5 / −58.1 | | |
| Random shuffles (40) | | median 7.1, 90th pct 8.1 | | | composite above all |

Halves (after tax): 2000–12 SPY 1.3%, always 3.4%, composite 3.4%, gauge 1 3.4%; 2013–26 SPY 12.5%, always 18.4% (DD −37%), composite 18.1% (DD −31.6%), gauge 1 18.5% (DD −33.3%).

Yearly (%) SPY / always / composite / gauge 1: 2001 −12/−28/−16/−13, 2002 −22/−30/−23/−23, 2008 −37/−42/−41/−40, 2009 26/61/42/28, 2020 18/52/38/35, 2022 −18/−34/−26/−25.

- No gate beats "LEAPs always"; every one of ~20 variants loses 0.1–2.2 pts/yr. The gate does soften 2001 and 2022 but gives back more in rebounds (2009, 2020) and its switches realize short-term gains.
- Drawdown cut at best 14% (gauge 8: −56.6% vs −65.7%), short of the 25% bar.
- It beats random switching easily, but only because random switching trades ~3x as often. Fail.

## Today's reading (Nov 30, 2026 month-end; Robinhood prices, approximate)
QC's data stops at Sep 18, so this uses Robinhood split-adjusted closes plus approximate dividend yields (Robinhood's dividend-adjusted series is known to be wrong), the 3m T-bill ≈ 3.8%, and the curve history from Advisor Perspectives (10y 4.98% on Dec 18; the 10y−3m spread last inverted around end-2025).

| Gauge | Reading | State |
|---|---|---|
| 1 US trend | SPY +8.4% over 12m (beats T-bills) but 0.1% **below** its 200-day average (−1.2% on Dec 18) | Risk-off (knife edge) |
| 2 Sector breadth | 8 of 11 sectors beat T-bills (XLE +41%, XLV +18%, XLP +18%, XLB +18%; XLC −4%, XLU −1%, XLY +2.5%) | Risk-on |
| 3 Cyclical vs defensive | Cyclicals trail defensives by 17 pts over 6m (XLK −15% since May; XLP, XLV up) | Risk-off |
| 4 Credit | HYG trails IEF by 2.2 pts over 3m | Risk-off |
| 5 US vs world (context) | SPY trails EFA/EEM by 2 pts over 12m | Money leaning abroad |
| 6 Global breadth | 1 of 7 country ETFs above its 200-day (only India) | Risk-off |
| 7 Safe havens | Gold and long bonds trail SPY by 5 pts over 3m, dollar +6% | Risk-on |
| 8 Fear and curve | VIX 17.4 (VIX3M not available, normally above VIX at this level); curve positive within 12 months of its last inversion | Risk-off (curve leg; rolls off around Jan 2027) |

**Composite: 5 of 7 risk-off**, up from 1 in Jun–Aug 2026. Historically a 5+ reading came with a 41% chance of a >15% SPY drop within a year, but also the best average following-year return (+12.9% over T-bills, very wide range). Per the tests above, that reading is **not** a reason to change the SIP, delay a lump sum or exit LEAPs: every rule that acted on it lost money after tax.

## Recheck after Sam's challenge (post-hoc, same engine, backtest b72dc596…)
Did we test the wrong direction? The forward-return table says high scores came before good years, so the opposite rule (buy *more* when risk-off) was run too. These were chosen after seeing the data, so a pass would only have been a lead.
| SIP rule (after tax, vs plain SIP) | 2000–26 | 2000–12 | 2013–26 |
|---|---|---|---|
| Tested: slow when risk-off | −0.06 | −0.15 | −0.08 |
| Contrarian 0–1: 50%, 5+: 150% | −0.65 (−$232k) | −0.20 | −2.24 |
| Contrarian 0: 75%, 5+: 150% | −0.08 | −0.05 | −0.20 |
| Contrarian 0–1: 75%, 4+: 150% | −0.05 | +0.08 | −0.60 |
| Contrarian 0–1: 50%, 5+: 200% | −0.34 | +0.08 | −1.79 |
| Contrarian 0–1: 75%, 6+: 200% | −0.14 | +0.07 | −0.93 |
| Contrarian, gauge 8 alone | −1.78 | | |

Both directions lose. The problem isn't the direction: any rule that sits on cash while waiting gives up more than it gains from buying cheaper. Pre-tax (an IRA) gives the same answer for the SIP (pre-tax diffs match after-tax within 0.02).
LEAP gate pre-tax (IRA view): SPY 8.5%, LEAPs always 15.1%, gated 15.1% with drawdown −56% vs −65%. In a tax-free account the gate costs nothing and trims the drawdown by 13%, still short of the 25% bar.

## Lessons
See LEARNINGS.md lesson 33.

## Files
- QC project 41304349, backtests MAIN d3223706…, HIST 2fce1132…, SIP 2dafc5ca…, LUMP 6dda191a…, LEAP cc194b4a….
- `results/money-flow/` raw aggregate outputs (`qc_*.txt`) and `gauge_history.png`.
