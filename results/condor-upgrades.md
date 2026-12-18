# Iron condor upgrades (QC, SPY/QQQ/IWM monthlies, 2010–2026)

*2026-12-18, asked by Sam. All 13 variants were fixed before the run; every one is reported. QC project 41217189, backtest 590695f0f417a052289c9d88301fda32, code commit ec4596b (`playbook_lib.py` RUN = "condor"). Same engine and sanity checks as `results/regime-playbook.md`: weekly entries at the Friday close, standard monthly expiry nearest 45 DTE (31–59), natural bid/ask fills, $0.67/contract, early assignment modelled, crossed quotes dropped. 23,483 virtual trades; 30 lost slightly more than 1R (assignment path, worst −1.36R in Mar 2020); none exceeded max gain.*

**Verdict: the best "condor" is no condor.** The put side alone beats every condor variant. The base condor loses (−0.023R ± 0.011). Lopsiding it toward the put side and holding to expiry turns it slightly positive. The all-upgrades combo is the only condor with a CI above zero (+0.026R ± 0.020, both halves +, all three ETFs +), but it is still below the plain put spread (+0.036R ± 0.026). **Sam's trend-skewed condor** (lean bearish below the 200-day) is worse than always leaning bullish: −0.015R with stops, +0.014R held, versus +0.025R for the always-bullish lopsided condor.

## Variants (r per trade at natural fill ± 95% CI, all three ETFs pooled)
Exits: **M** = managed (50% profit, 2× credit stop, close at 21 DTE, close on a 1% breach of a short strike); **H** = hold to expiry.

| # | Variant | Exit | r ± CI (n) | 2010–16 / 2017–26 | Portfolio alone* | After tax |
|---|---|---|---|---|---|---|
| 0 | Base: 16Δ put + 16Δ call, 5% wings | M | **−0.023 ± 0.011** (2102) | +0.002 / −0.036 | −0.41%, DD 17.2% | −0.90% |
| 1 | Base, hold to expiry | H | +0.002 ± 0.034 (2098) | +0.019 / −0.007 | +0.81%, DD 12.4% | +0.24% |
| 2 | Lopsided: 20Δ put + 8Δ call | M | −0.007 ± 0.010 (2092) | +0.016 / −0.020 | +1.19%, DD 9.1% | +0.58% |
| 3 | Lopsided, hold | H | +0.025 ± 0.031 (2090) | +0.041 / +0.017 | +1.99%, DD 8.6% | +1.40% |
| 4 | Call side at half size | M | −0.008 ± 0.009 (2101) | +0.013 / −0.019 | +0.96%, DD 7.1% | +0.37% |
| 5 | 10% wings | M | −0.006 ± 0.007 (2102) | +0.011 / −0.016 | +0.91%, DD 6.7% | +0.38% |
| 6 | Only after a > 2% down week | M | −0.052 ± 0.034 (331) | −0.013 / −0.068 | +0.59%, DD 6.1% | +0.11% |
| 7 | After a > 2% down week, lopsided, hold | H | +0.001 ± 0.092 (328) | +0.070 / −0.028 | +1.85%, DD 4.5% | +1.26% |
| 8 | Skip VIX > VIX3M or VIX > 30 | M | −0.021 ± 0.011 (2026) | +0.005 / −0.035 | −0.13%, DD 15.1% | −0.64% |
| 9 | **Combo:** lopsided + 10% wings + calm gate + hold | H | **+0.026 ± 0.020** (2014) | +0.034 / +0.022 | +2.17%, DD 5.2% | +1.56% |
| 10 | **Trend-skewed (Sam):** above 200-day 20Δ put/8Δ call, below it 8Δ put/20Δ call | M | −0.015 ± 0.010 (2051) | +0.002 / −0.024 | +0.49%, DD 12.0% | −0.02% |
| 11 | Trend-skewed, hold | H | +0.014 ± 0.032 (2049) | +0.020 / +0.011 | +1.35%, DD 8.5% | +0.83% |
| 12 | Reference: 20Δ put spread alone, 5% wide | H | **+0.036 ± 0.026** (2099) | +0.044 / +0.031 | +2.76%, DD 6.8% | +2.01% |

*$50k, 1% max loss per trade, 5% open, 2% per ETF, idle cash in T-bills (≈ 1.5%/yr of the figure is T-bill interest). SPY buy-and-hold: 14.02%/yr, DD 31.8%, 12.11% after tax.

Per ETF, the combo: SPY +0.028 ± 0.030, QQQ +0.024 ± 0.034, IWM +0.027 ± 0.039. Put alone: SPY +0.040, QQQ +0.037, IWM +0.029 (CIs ±0.04–0.05). Trend-skewed held: SPY +0.021, QQQ +0.001, IWM +0.019.

### Yearly R (SPY)
| | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Base (M) | +0.8 | −1.4 | +1.0 | −0.2 | +0.2 | +0.7 | +0.8 | −0.1 | −3.1 | −1.1 | −5.5 | +0.2 | −2.1 | −0.7 | −0.3 | −0.6 | −1.4 |
| Lopsided (H) | +5.2 | +1.2 | +2.4 | +2.3 | +2.2 | +0.1 | +4.0 | +0.9 | −1.5 | +2.9 | +1.7 | +3.2 | −1.8 | +2.2 | +4.4 | −0.3 | +0.0 |
| Combo (H) | +3.1 | −0.9 | +2.1 | +1.6 | +1.6 | +0.5 | +2.8 | +0.8 | −0.8 | +2.1 | −1.3 | +2.5 | −0.4 | +1.9 | +2.7 | +0.5 | +0.5 |
| Trend-skewed (H) | +0.8 | −1.0 | +2.3 | +2.3 | +2.2 | −0.8 | +2.0 | +0.9 | −0.6 | +0.1 | −3.0 | +3.2 | +0.4 | +1.5 | +4.4 | −0.9 | +1.0 |
| Put alone (H) | +4.1 | −0.1 | +1.5 | +3.8 | +1.9 | −1.0 | +4.7 | +3.2 | −1.5 | +4.3 | +0.3 | +3.2 | −3.3 | +3.3 | +3.9 | −0.6 | +2.3 |

## What the upgrades did
- **Holding to expiry** helped every structure (+0.02 to +0.03R). The managed exits (stop at 2× credit, close at 21 DTE, close on breach) lock in losses on moves that later reverse. The same finding as lesson 24 on weekly puts.
- **Moving risk to the put side** helped (lopsided, half-size call). The call side is the loser in an up-drifting market.
- **Wider wings** helped a little (lower spread cost per unit of risk) but didn't turn the condor positive on its own.
- **The calm gate** (skip backwardation / VIX > 30) did nothing measurable here. In the playbook run the harmful signal was the ETF's own IV term structure (30-day IV above 90-day), not VIX vs VIX3M; the VIX gate removes only ~4% of entries.
- **Selloff entry** hurt the managed condor (−0.052R). The call side gets hit in the rebound. Held and lopsided, it's flat.
- **Trend skew (Sam's idea):** leaning bearish below the 200-day turns a bullish-lopsided condor into a bear-call-heavy one exactly when bounces are sharpest. Held: +0.014R vs +0.025R for the always-bullish version; SPY 2020 −3.0R vs +1.7R. Managed: still negative. **Verdict: don't flip the lean below the 200-day.** At most go neutral.
- **The put spread alone beats everything.** Each step that removed call-side risk moved the condor toward the put spread's result.

## In dollars
At $500 risk per trade (1% of $50k) with the 5% open cap: the combo adds ≈ +0.7%/yr over T-bills (≈ $350/yr on $50k, ≈ $500/yr on $74k, before 35% tax); the put spread alone ≈ +1.3%/yr (≈ $650 / $960). SPY buy-and-hold makes ≈ 14%/yr. As a standalone book it can't beat SPY; as an overlay on a fully invested core (lesson 26) it might add about 1 point a year.

## Limits
- 13 variants: at 95% about 0.65 false positives are expected. The combo and the put spread were pre-specified and both halves agree, but the edge is small.
- Monthly options, weekly entries, end-of-day fills; no intraday stops.
- SPY/QQQ/IWM are taxed short-term; on XSP/SPX (60/40) the after-tax figures would be ≈ 25% better.
