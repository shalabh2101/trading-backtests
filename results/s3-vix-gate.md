# S3 (live) with a VIX gate — QuantConnect, real QQQ option prices, 2012–2026 (2026-12-15)

Algorithm: `quantconnect/s3_vix_gate_qc.py` (QC project "Claude - S3 VIX gate", run by Claude). Parser: `analysis/s3_vix_parse.py`. Trades: `qc_s3_vix_none_trades.csv`.

**Question:** does skipping new S3 put spreads when VIX is unusually high (Sanjay Baid: skip above ~85th percentile; Sam's PS-04: skip above VIX 35) improve S3?

**S3 as written in the rulebook:** QQQ above its 200-day and oversold (IBS < 0.2 or RSI(2) < 10) at 15:40; 30–45 DTE (weekly or monthly expiries), 0.25-delta short put, long put 3% lower, credit ≥ 15% of width judged at mid; exit at 50% profit or a 2x-credit loss; one spread at a time. Fills at the natural price (conservative), $0.65 per contract per leg. Size: max loss = 5% of the account per spread, so results are in R (1R = the spread's max loss).

Every trade records VIX and its 1-year percentile at entry; the gates are compared on the same trades. (A first run used monthly expiries only and judged the credit floor at the natural price; it found only 39 trades. Fixed here: weeklies included, credit judged at mid.)

## Results: 85 trades

| | Trades | Win rate | Per trade (95% CI) | Total |
|---|---|---|---|---|
| **S3, no VIX gate** | 85 | 87% | **+0.025R ± 0.039** | +2.1R |
| PS-04 (skip VIX > 35) | 83 | 87% | +0.023R ± 0.040 | +1.9R |
| Skip above 85th percentile | 73 | 90% | +0.038R ± 0.039 | +2.8R |
| Skip above 75th percentile | 60 | 90% | +0.036R ± 0.045 | +2.1R |
| *Trades the 85th gate would skip* | 12 | 67% | −0.055R ± 0.128 | −0.7R |

- **The VIX gate makes no reliable difference.** The 85th-percentile gate looks slightly better (+0.038R vs +0.025R) because 12 trades above it averaged −0.055R, but the uncertainty (±0.13R on those 12) is far larger than the effect. PS-04 almost never fires (2 trades in 15 years, both winners). By VIX level, the worst bucket was VIX 15–20, not high VIX.
- **The bigger finding is S3 itself.** On real option prices it earns **+0.025R per trade, with a 95% range that includes zero**: about +$37 a trade at the full $1,480 risk, +$18 at half size. The account made **0.6% a year** at 5% risk per trade (max drawdown 7.7%), before interest on the idle cash. This matches the earlier modelled backtest (about +3% of max risk per trade), so the model was right, and the edge is real but very small.
- **Trades are rare:** 85 in 15 years (about 6 a year). The S3-06 credit floor blocks most oversold days: the median credit at mid is 13.5% of the width, below the 15% floor, so 359 of 475 gate days were skipped.
- Win rate 87% vs the 83% needed to break even at these exits (+0.5x credit wins, −2x credit losses). The margin is thin: one extra stop a year erases a year's profit.

## Verdict (2026-12-15)
- **VIX gate: not adopted.** No evidence it helps; it would skip about 1 trade in 7 on a strategy that already trades rarely. PS-04 can stay as a crisis rule (it is about tail risk, not edge, and almost never fires).
- **S3: keep only with honest expectations.** It is a skill-building strategy that adds roughly nothing in dollars: about $100–200 a year at Sam's sizing. Its G-12 review after 10 live trades should compare it with T-bills and judge whether the time is worth it.
