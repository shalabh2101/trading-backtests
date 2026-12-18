# Weekly option structures by regime, walk-forward hybrid, and the selloff put-spread overlay (2026-12-17)

Second pass on `weekly-income-csp-cc-wheel.md`, asked by Sam: is there a regime rule (VIX, trend, direction, IV rank) that picks the right weekly structure each week and produces consistent income? Same data (852 weeks of real SPY option bid/ask, 2010–2026, QC project 41165955); code `analysis/weekly_regime_hybrid.js`. Entry Friday ~15:00 ET at bid/ask, held to expiry, $0.05/contract. Only conditions known at entry. Per-trade results in R (max loss).

## 1. Every structure, every week (30 structures)
Put credit spreads are the only defined-risk structures with a positive mean: +0.02 to +0.03R (2–3% OTM significant, both halves). Everything else is zero or negative: call spreads −0.02 to −0.04R, iron condors −0.03 to +0.01R, iron flies −0.01 to −0.05R, broken-wing butterflies −0.02/−0.09R, butterflies −0.08/−0.10R, long straddle −0.09R, long strangle −0.42R. Bull call spreads +0.04/+0.08R with CIs far wider than the mean. Short strangles were not tested: naked calls are not allowed in Bucket 2's cash account.

Note vs lesson 22: the Ravish credit spread (entered 10:30, 50% profit exit) was +0.000R; held to expiry from the Friday close it is +0.02–0.03R. Consistent with lesson 3b (early exits give up the decay).

## 2. Regime table (6 features x 30 structures, 510 cells with >= 20 trades)
103 cells are significant at 95%, most of them negative (long options and call-side structures lose in almost every regime). With ~500 tests about 25 would be "significant" by chance, so single cells mean little. The positive cells that hold in both halves are all put spreads: after a week down more than 2% (ATM spread +0.13R ± 0.13, n 108; 1%→3% +0.10R ± 0.08), mid IV rank, VIX > 1.25x realized vol. The low-IV condor (+0.05R ± 0.02) is the only non-put-spread positive.

## 3. Walk-forward hybrids (the honest test of "pick the structure that fits the regime")
Each week: look only at trades already settled in the same regime cell, pick the structure with the best past mean if it has >= N trades and t >= T, else sit out. 10 keys x 2 thresholds = 20 hybrids, sized at 2% and 5% of the account per trade, rest in T-bills, 1256 tax.

| Key [N, t] | Trades | R per trade | 2010–17 / 2018–26 | 5% risk: CAGR / after tax / max DD |
|---|---|---|---|---|
| No regime, best so far [20,1] | 813 | +0.011 ± 0.074 | +0.026 / −0.000 | −2.2% / −2.8% / 64% |
| No regime [30,2] | 623 | +0.007 ± 0.038 | +0.025 / +0.001 | 1.6% / 1.2% / 43% |
| VIX level [20,1] | 708 | +0.022 ± 0.089 | +0.056 / −0.004 | −0.9% / −2.3% / 79% |
| VIX level [30,2] | 466 | +0.000 ± 0.044 | +0.040 / −0.053 | 0.9% / 0.1% / 44% |
| Trend [20,1] | 759 | +0.036 ± 0.073 | +0.026 / +0.043 | 4.1% / 2.8% / 67% |
| Trend [30,2] | 630 | −0.001 ± 0.035 | +0.006 / −0.005 | 0.3% / 0.1% / 41% |
| Last week move [20,1] | 679 | +0.020 ± 0.064 | +0.008 / +0.026 | 2.0% / 1.1% / 62% |
| Last week move [30,2] | 250 | +0.011 ± 0.055 | +0.014 / +0.010 | 2.0% / 1.4% / 17% |
| VIX rising/falling [20,1] | 765 | −0.021 ± 0.052 | +0.006 / −0.041 | −6.0% / −6.0% / 72% |
| VIX rising/falling [30,2] | 309 | +0.002 ± 0.037 | +0.006 / −0.000 | 1.5% / 1.1% / 12% |
| IV rank [20,1] | 720 | +0.022 ± 0.074 | +0.044 / +0.008 | 1.0% / −0.3% / 75% |
| **IV rank [30,2]** (best) | 434 | +0.040 ± 0.046 | +0.068 / +0.024 | **6.1% / 4.8% / 26%** |
| VIX vs realized [20,1] | 597 | +0.031 ± 0.090 | +0.014 / +0.050 | 1.8% / 0.9% / 66% |
| VIX vs realized [30,2] | 495 | +0.014 ± 0.047 | +0.018 / +0.010 | 2.5% / 1.6% / 31% |
| VIX x trend [20,1] | 635 | +0.006 ± 0.063 | +0.059 / −0.032 | −0.4% / −1.3% / 72% |
| VIX x trend [30,2] | 399 | −0.020 ± 0.038 | +0.012 / −0.063 | −1.3% / −1.4% / 48% |
| Trend x last week [20,1] | 654 | −0.005 ± 0.056 | −0.040 / +0.016 | −1.9% / −1.9% / 62% |
| Trend x last week [30,2] | 399 | +0.010 ± 0.029 | +0.009 / +0.011 | 2.5% / 1.9% / 19% |
| IV rank x VIX rising [20,1] | 595 | −0.015 ± 0.062 | +0.021 / −0.034 | −3.6% / −3.6% / 76% |
| IV rank x VIX rising [30,2] | 387 | +0.011 ± 0.035 | +0.013 / +0.010 | 2.4% / 1.9% / 25% |

**No hybrid comes close to SPY (14.1%, 12.4% after tax).** Every confidence interval includes zero; patterns that look strong in the regime table fade once the rule must be chosen from past data. The VIX-level hybrids are the clearest case: +0.04–0.06R in 2010–17, negative in 2018–26.

### 3b. Regime map: what each single-feature hybrid [n>=30, t>=2] actually picked (added 2026-12-18)
Picks are out-of-sample (chosen from settled past trades only); R is the result of those picks.

| Condition | Mostly picked | Trades | R per trade |
|---|---|---|---|
| VIX < 15 | Condor ±2/±3, IronFly ±2 | 201 | −0.008 ± 0.049 |
| VIX 15–20 | PutSpread −1/−3, 0/−1 | 251 | +0.010 ± 0.067 |
| VIX 20–25 | PutSpread 0/−1 (mostly sat out) | 14 | −0.047 ± 0.395 |
| VIX 25+ | sat out | 0 | – |
| Above 200d | PutSpread −1/−3 | 598 | +0.011 ± 0.028 |
| Below 200d | BullCall +1/+2 | 32 | −0.210 ± 0.423 |
| Last week down >2% | PutSpread −1/−2 | 45 | +0.061 ± 0.169 |
| Last week up >2% | Condor ±2/±3, CallSpread 2/3 | 79 | +0.003 ± 0.112 |
| IV rank low | IronFly ±2, Condor ±2/±3 | 324 | +0.035 ± 0.047 |
| IV rank mid | PutSpread 0/−1 | 110 | +0.054 ± 0.117 |
| IV rank high | sat out | 0 | – |

Every cell's CI includes zero. The rule collapses to condors/flies when calm and put spreads otherwise.

## 4. One pattern with a prior: sell a put spread only after a selloff (overlay on SPY)
Lesson 15 predicted it (after a spike only the put side has support) and the regime table agreed, so it was tested as a fixed rule, not chosen by the hybrid. All 16 variants listed; "core" = 90% SPY (dividends reinvested, rebalanced each January) + 10% cash that secures the spreads; risk per trade 5% or 10% of the account.

| Trigger | Spread | n | R per trade | 2010–17 / 2018–26 | Core + 5%: CAGR / after tax / DD | Core + 10%: CAGR / after tax / DD |
|---|---|---|---|---|---|---|
| SPY week < −1% | 0/−1% | 193 | +0.060 ± 0.096 | 0.120 / 0.021 | 13.8 / 11.3 / 34.9 | 11.9 / 9.5 / 40.9 |
| | −1/−2% | 193 | +0.052 ± 0.074 | 0.114 / 0.012 | 15.8 / 13.3 / 35.3 | 14.5 / 11.7 / 40.1 |
| | −2/−3% | 192 | +0.036 ± 0.056 | 0.071 / 0.013 | 14.8 / 12.7 / 35.7 | 15.8 / 13.2 / 39.5 |
| | −1/−3% | 193 | +0.050 ± 0.063 | 0.100 / 0.018 | 15.6 / 13.3 / 35.3 | 16.0 / 13.5 / 39.7 |
| SPY week < −2% | 0/−1% | 108 | +0.130 ± 0.128 | 0.101 / 0.148 | 16.0 / 13.7 / 30.1 | 14.0 / 11.6 / 35.2 |
| | −1/−2% | 108 | +0.103 ± 0.099 | 0.116 / 0.095 | 15.5 / 13.2 / 31.3 | 15.8 / 13.0 / 33.7 |
| | −2/−3% | 107 | +0.073 ± 0.072 | 0.086 / 0.066 | 14.9 / 12.8 / 31.3 | 15.8 / 13.5 / 33.4 |
| | **−1/−3%** | 108 | **+0.098 ± 0.083** | 0.115 / 0.088 | 15.7 / 13.4 / 31.1 | **16.6 / 14.1 / 33.0** |
| SPY week < −3% | 0/−1% | 48 | +0.072 ± 0.208 | 0.019 / 0.107 | 13.0 / 11.1 / 30.7 | 12.6 / 10.7 / 33.0 |
| | −1/−2% | 48 | +0.040 ± 0.172 | 0.021 / 0.053 | 13.1 / 11.2 / 31.4 | 12.7 / 10.9 / 33.4 |
| | −2/−3% | 47 | +0.017 ± 0.140 | 0.016 / 0.018 | 12.9 / 11.1 / 31.3 | 11.8 / 10.1 / 34.0 |
| | −1/−3% | 48 | +0.047 ± 0.153 | 0.042 / 0.051 | 13.3 / 11.4 / 30.9 | 12.5 / 10.7 / 33.4 |
| VIX up 20%+ in week | 0/−1% | 86 | +0.075 ± 0.137 | 0.136 / 0.027 | 14.3 / 11.9 / 30.8 | 13.9 / 11.1 / 36.9 |
| | −1/−2% | 86 | +0.074 ± 0.097 | 0.057 / 0.088 | 14.7 / 12.5 / 31.0 | 15.7 / 13.0 / 34.1 |
| | −2/−3% | 86 | +0.079 ± 0.069 | 0.037 / 0.112 | 15.0 / 12.9 / 31.2 | 16.1 / 13.7 / 34.0 |
| | −1/−3% | 86 | +0.084 ± 0.079 | 0.053 / 0.109 | 15.1 / 13.0 / 31.0 | 16.2 / 13.6 / 34.0 |
| **SPY buy & hold** | | | | | **14.0 / 12.4 / 31.8** | |
| 90% SPY + 10% cash, no overlay | | | | | 12.8 / 11.2 / 28.7 | |

- All 16 variants have a positive mean; the −2% trigger is positive in both halves for every spread. 18 of the 32 runs (16 variants x 2 sizes) beat SPY after tax, by up to 1.7 pts/yr (7 of 8 with the −2% trigger); the −3% trigger never does (too few trades), and the 0/−1% spread at 10% risk loses to SPY.
- R per year without the best 3 years falls to about a third to a half of the full figure (e.g. −2% trigger, 1%→3% spread: 0.63R → 0.34R a year): the edge is spread out, not one lucky year, but it is thin.
- Max drawdown goes up by 0–3 pts at 10% risk: losing overlay weeks come in crash weeks, when SPY falls too.
- Caveats: the trigger was picked after seeing the regime table (lesson 15 gives it a prior, but it is still data-mined); each CI barely clears zero; 2008 is not in the data; XSP spreads are wider than SPY's (the after-tax column uses SPY prices with 1256 tax).

**Verdict:** the hybrid idea fails. The selloff put-spread overlay is the one candidate worth a confirmatory test (fixed rules: trigger SPY week < −2%, XSP put spread 1% to 3% below, 5–10% risk, 10% cash reserve), not a proposal yet.
