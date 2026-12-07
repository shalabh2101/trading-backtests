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

## Still to run

| Run | Parameters | Question |
|---|---|---|
| C | `use_stop=0` | Is the stop helping or hurting? (Test the stop only by rerunning without it.) |
| D | `ladder=0` | Does laddering beat one-shot? (Low priority now that A is flat.) |
