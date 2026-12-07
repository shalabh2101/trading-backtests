# Laddered QQQ short puts (Naresh Kusunam) — QuantConnect results

Algorithm: `quantconnect/qqq_put_ladder_qc.py`. Real QQQ minute data and option quotes, 2018-01 to 2026-09 (QC free tier holds out the last 90 days). Fills at bid/ask (combo market orders) plus IB fees.

Cash-account version: every tranche is a **put credit spread** (short put at the target delta, long put ~2.5% lower). Whole-book max loss = 20% of equity, split across the open tranches.

## Run A — 30 delta / ~30 DTE, weekly ladder (up to 5 tranches), 2x-credit stop, 90% profit take

QC backtest: *Virtual Fluorescent Orange Chicken* (default parameters). Trades CSV: `qc_qqq_ladder_A_trades.csv`.

| Metric | Run A | QQQ buy-and-hold |
|---|---|---|
| Annual return (pre-tax) | **1.1%** | 20.0% |
| Net profit, 8.7 years | +9.8% | — |
| Max drawdown | **24.7%** (Sep 2021 → Nov 2022) | — |
| −20% kill switch | Would have fired 14 Jun 2022 | — |
| Sharpe | −0.23 | — |

Trade level (400 complete tranches; parser reconciles to within the open positions at the end):

| | All | 2018–21 | 2022–26 |
|---|---|---|---|
| Win rate / break-even | 60.0% / 59.7% | 64.2% / 61.1% | 56.3% / 57.4% |
| Avg win / avg loss per spread | +$151 / −$224 | +$101 / −$160 | +$201 / −$271 |
| Expectancy per spread | **+$1.06 ± $20** | +$7.93 ± $22 | −$4.96 ± $33 |

- Exits: 243 profit takes, 159 stops, 2 at expiry.
- Winners keep 0.88× the credit; stopped trades lose **1.27× the credit**, not 1×. The stop fires at mid = 2× credit but fills at the natural price, and fast markets move past it.
- P&L by year ($): 2018 −11.0k, 2019 +9.3k, 2020 +13.2k, 2021 −0.7k, 2022 −12.0k, 2023 +16.4k, 2024 +0.8k, 2025 +2.8k, 2026 −6.7k.
- Average credit $1.77 on a $9.60 wide spread (19% of width); fees ~$5 per spread round trip.
- **Fill artifact:** T105 (opened 2 Mar 2020) was stopped at 9:45 on 9 Mar 2020 for $12.32 on a $6-wide spread, i.e. more than the spread can ever be worth (crash-open quotes). Capping every trade at its max loss lifts the total from $12.1k to $16.5k and the expectancy to +$2.64 per spread. Verdict unchanged.

**Verdict for the source's headline version: Failed.** About break-even per trade (win rate 0.3 points above break-even, inside noise), 1.1% a year against 20% for QQQ, and a drawdown that trips the kill switch. It makes money in calm up-years and gives it back in 2018, 2022 and 2026 — selling downside insurance with a stop that slips.

## Run B — 15 delta / ~90 DTE, weekly ladder (up to 13 tranches), 2x-credit stop, 90% profit take

QC backtest: *Logical Fluorescent Orange Baboon* (`RUN_B = True`). Trades CSV: `qc_qqq_ladder_B_trades.csv`.

| Metric | Run B |
|---|---|
| Annual return (pre-tax) | **−0.7%** (net −6.1% over 8.7 years) |
| Max drawdown | 7.3% (Oct 2025) |
| Sharpe | −2.2 |

| | All | 2018–21 | 2022–26 |
|---|---|---|---|
| Win rate / break-even | 57.1% / 65.4% | 62.1% / 63.0% | 51.3% / 65.1% |
| Avg win / avg loss per spread | +$70 / −$133 | +$57 / −$98 | +$88 / −$164 |
| Expectancy per spread | **−$16.96 ± $13** | −$1.32 ± $13 | −$34.58 ± $24 |

- 319 complete tranches: 204 profit takes, 120 stops, 2 at expiry. Median 87 days to expiry at entry.
- The credit is small: $0.93 on a $9.40 spread (10% of width). Round-trip fees of ~$6 eat 7% of it before bid/ask.
- Winners keep 0.79x the credit; stopped trades lose **1.46x** the credit. Over three months a 15-delta put has plenty of time to be tested, so the stop fires often and slips further than in run A.
- Low drawdown only because the book is small (1–4 spreads per tranche); the edge per trade is negative and statistically clear (CI excludes zero).

**Verdict: Failed — worse than run A.** Clearly negative expectancy, losing in both halves of the sample.

## Run C — 30 delta / ~30 DTE, weekly ladder, NO stop, 90% profit take

QC backtest: *Emotional Brown Kitten* (`RUN_C = True`). Trades CSV: `qc_qqq_ladder_C_trades.csv`.

| Metric | Run C | Run A (with stop) |
|---|---|---|
| Annual return (pre-tax) | **−3.2%** (net −24.3%) | +1.1% |
| Max drawdown | **55.4%** (Sep 2018 → Oct 2022) | 24.7% |
| −20% kill switch | Would have fired 18 Dec 2018 | 14 Jun 2022 |

- Win rate jumps to ~84%, but 39 trades lost more than 80% of their maximum loss, together about −$150k, wiping out the many small wins.
- Account P&L by year ($, rebuilt trades): 2018 −14.7k, 2019 +14.7k, 2020 −3.5k, 2021 +11.6k, 2022 −26.8k, 2023 +10.2k, 2024 +5.8k, 2025 +6.0k, 2026 +1.2k.
- Some expiry-day combo closes were rejected by QC, so those spreads were exercised; the trade rebuild can't assign those exercises to the right tranche (21 incomplete). Use the account-level figures above, which are exact.

**Verdict: Failed — the worst of the three.** The stop doesn't create an edge, but removing it turns a flat strategy into a 55% drawdown.

## Final verdict: Failed (all variants)

| Run | Setup | Return/yr | Max drawdown | Per spread |
|---|---|---|---|---|
| A | 30Δ / 30 DTE, stop | +1.1% | 24.7% | +$1 ± 20 |
| B | 15Δ / 90 DTE, stop | −0.7% | 7.3% | −$17 ± 13 |
| C | 30Δ / 30 DTE, no stop | −3.2% | 55.4% | (account level) |

QQQ buy-and-hold over the same period: ~20%/yr. Run D (one-shot vs ladder) dropped: with no per-trade edge in A–C, spacing entries can't create one. See lesson 13 in `LEARNINGS.md`.
