# Run B: put spread every week on 90% SPY, SPXW, QuantConnect (2026-12-18)

Rules: 90% SPY (yearly rebalance, dividends reinvested) plus, every Friday at 15:30 ET, sell an SPXW put spread about 1% / 3% below
the index, next-week expiry, max loss 5% of equity capped by free cash, held to cash settlement. Account scaled to $740k
(1 SPX spread = 10 XSP at $74k). QC project 41195368. Code `quantconnect/selloff_put_overlay_qc.py` (TRIGGER = None, RISK = 0.05).

## First run: invalid (test bug)
Backtest f08aac3f2d30abfec68d72c6c4a32dcb (commit e70d9fa) gave 14.5%/yr with a 61% drawdown. QC's default assignment model
"assigned" the short SPXW leg on expiry morning at the prior close while the long leg settled at the expiry close (5 weeks:
2016-01-08, 2018-02-09, 2020-02-28, 2020-03-13, 2025-04-04). In March 2020 one spread lost about $0.9M against a $119k max loss.
Fixed with NullOptionAssignmentModel (commit 5fe1de7). This trap was already in LEARNINGS (Data and engine traps) and was missed.

## Fixed run: backtest fb9e2471b0276a34b5eef2d18be6e985
Sanity checks: 0 simulated assignments, 0 trades losing more than 1R, 679 trades in 2727 orders, all filled.

| | CAGR | Max DD (daily chart) | Max DD (QC stat) |
|---|---|---|---|
| Run B | **17.8%** | 34.8% | 37.8% |
| SPY | 15.0% | 31.8% | – |
| SPY 1.2x / 1.3x (browser model, 2010–26) | 16.3% / 17.5% | 37.8% / 40.8% | |

Per trade (678 settled; 83 settlement prices approximated by the next 15:30 index price): **+0.027R ± 0.024**, 83% wins.
2012–18 +0.021R (305), 2019–26 +0.031R (373). 1.22R/yr; 0.50R/yr without the best 3 years (2016, 2013, 2019).

| Year | Run B | SPY | Trades | Sum R |
|---|---|---|---|---|
| 2012 | 20.0 | 15.4 | 35 | +1.79 |
| 2013 | 51.0 | 32.4 | 38 | +3.53 |
| 2014 | 4.0 | 15.5 | 39 | −1.23 |
| 2015 | −3.2 | 0.9 | 41 | −1.10 |
| 2016 | 23.7 | 11.0 | 50 | +4.20 |
| 2017 | 33.7 | 21.6 | 52 | +2.59 |
| 2018 | −13.8 | −5.4 | 50 | −3.25 |
| 2019 | 46.1 | 32.8 | 52 | +2.87 |
| 2020 | 25.1 | 17.3 | 52 | +2.58 |
| 2021 | 37.3 | 30.0 | 52 | +1.77 |
| 2022 | −26.7 | −18.5 | 24 | −1.10 |
| 2023 | 29.1 | 26.2 | 52 | +0.89 |
| 2024 | 19.6 | 25.2 | 52 | +0.26 |
| 2025 | 23.4 | 18.7 | 52 | +1.79 |
| 2026 (to Sep) | 22.2 | 11.4 | 37 | +2.40 |

(2012 and 2013 yearly % include the start-up period. 2022 had only 24 trades because losses used up the cash reserve until the January rebalance.)

After tax (estimate): the overlay's ~4 pts/yr is 1256 income taxed at 26.8% every year (~2.9 pts kept); the 90% SPY core keeps ~88%
of its return like SPY. That gives roughly 15% after tax against SPY's ~13%, so **about +2 pts/yr after tax**.

## Verdict
Thin but real. The per-trade edge matches the browser model and holds in both halves, and it beats equal-drawdown leverage by ~1.5 pts/yr.
Costs: 3–6 pts more drawdown, and SPY's bad years get worse (2018, 2022). At $74k the worst drawdown is about $26–28k vs SPY's
$23.5k; the worst single week loses at most 5% (~$3.7k) on the options plus whatever SPY does. Not yet tested: start-shift and the
biweekly version. Compare with S13 once it is rerun with the fix.

## Cross-check from the SIP-plan thread (2026-12-18, `results/sip-options-plan.md`)
The same every-week rule on SPY weekly options with end-of-day natural fills gave −0.019R ± 0.022 (744 trades, 2012–26), against
+0.027R on SPXW at 15:30. The selloff-trigger version stayed positive there (+0.047R ± 0.081, 90 trades). So the every-week edge
depends on the instrument and fill time, and is not robust. That is one more reason to prefer S13 over run B.
