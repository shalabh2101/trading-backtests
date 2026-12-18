# Run B: put spread every week on 90% SPY, SPXW, QC (2026-12-18) — INVALID, rerun pending

Rules: 90% SPY (yearly rebalance) + every Friday 15:30 ET sell SPXW put spread ~1% / ~3% below, next-week expiry,
max loss 5% of equity capped by free cash, held to cash settlement. QC project 41195368, backtest
f08aac3f2d30abfec68d72c6c4a32dcb, code commit e70d9fa.

## Headline (contaminated by a test bug)
| | CAGR | Max DD |
|---|---|---|
| Run B | 14.5% | 61.2% (Feb–Mar 2020) |
| SPY | 15.0% | 31.8% |

## Bug found (sanity check: losses beyond defined risk)
QC's default option assignment model "assigned" the short SPXW leg on the morning of expiry (5 weeks: 2016-01-08,
2018-02-09, 2020-02-28, 2020-03-13, 2025-04-04) while the long leg settled at that day's close. SPXW is
European and cash-settled, so this cannot happen. In March 2020 the short settled at the 3/12 close (2480) and the long at
the 3/13 close (2711): about −$0.9M on a spread whose max loss was $119k, equity −30% in one step. The excess losses
drained the cash reserve, so the free-cash cap then blocked most later trades (2018: 4 trades, 2020: 8).
Fix: NullOptionAssignmentModel on index options (commit 5fe1de7). S13 (selloff overlay) held the
2018-02-02→02-09 spread too, so its QC CAGR/DD must be rerun with the fix.

## Per-trade result (settled at the expiry close from E tags, unaffected by the cash bug)
510 of 592 trades matched to a settlement close: +0.027R ± 0.025 per trade, 83% wins; 2012–18 +0.033R (197),
2019–26 +0.024R (313). Matches the browser model (+0.031R ± 0.023 for every week, 1%→3%).
