# Selloff put-spread overlay: fixed-rule QuantConnect confirmation (2026-12-17)

Rules fixed before the run (lesson 24), nothing tuned: hold 90% SPY (rebalanced each January) with 10% cash. On the last trading day of a week, ~15:30 ET, if SPY is more than 2% below its price at the same check a week earlier, sell a next-week SPXW put spread, short strike ~1% below the index and long strike ~3% below. Credit only, held to cash-settled expiry, max loss 10% of the account and capped by free cash. Real SPXW bid/ask fills (combo market orders). The account is $740k, 10x Sam's $74k, so one SPX spread = ten XSP spreads. Code: `quantconnect/selloff_put_overlay_qc.py` (QC project 41195368, backtest 73ff9c9a512ba51af99b651d14adbbd7). Trades: `qc_selloff_overlay_trades.csv`.

## Result, Jan 2012 – Sep 2026
| | CAGR | Max drawdown | Worst years (approx., chart samples) |
|---|---|---|---|
| **Overlay (90% SPY + put spreads)** | **17.5%** | **31.5%** | 2018 −28%, 2022 −27% |
| SPY (total return) | 15.0% | 31.1% | 2018 −11%, 2022 −19% |

- 64 trades: **+0.114R ± 0.099** per trade, 84% winners (break-even 73%). 2012–17: +0.234R ± 0.043 (13 trades, all winners); 2018–26: +0.083R ± 0.122 (51 trades).
- Matches the browser model (+0.10R, ~+2.5 pts/yr) within noise: the model wasn't a bug.
- After tax (estimate): overlay income taxed yearly at 26.8% (XSP/SPX 1256), the SPY core like SPY ≈ **+1.5 pts/yr over SPY** (about 14.8% vs 13.3%).
- **Concentration:** 3.5R of the 7.3R total came in 2020 alone. Without the best 3 years (2020, 2021, 2015) it adds about 0.11R a year, roughly +1 pt/yr pre-tax.
- **It deepens SPY's bad years.** Losses come in grinding selloffs that keep going (Feb 2018, 2022: five −1R trades); one full loss empties the 10% reserve, so the overlay sits out the rest of that year. The worst drawdown is no deeper because the worst SPY drop (2020) was a V where the overlay won.
- Skipped triggers: 8 weeks with no SPXW chain in QC's data, 15 for lack of cash after a loss, 1 bad quote. Fees were tiny in QC; at Sam's size, XSP fees and wider XSP spreads cost well under 0.1 pt/yr.

## Verdict
**Passes the bar narrowly:** beats SPY after tax by about 1.5 pts/yr with the same max drawdown, on a fixed rule, with real prices. It is fragile: one year (2020) supplies half the profit, the per-trade CI barely clears zero, the 2018–26 half is much weaker than 2012–17, and its losing years make SPY's losing years worse. 2008 can't be tested (no SPXW data). Recommendation: a paper trial before any money, and a decision at the Coach project's quarterly review (proposal `docs/S13-selloff-put-overlay-proposal.md`).

## Rerun with the early-assignment fix (2026-12-18), backtest 7ef04de96b210d350fe5cba26ce7802b
The first run's Feb 2018 spread was "assigned" at the prior close by QC's default model (see LEARNINGS, Data and engine traps),
which lost more than the spread's max loss and drained the cash reserve. Fixed with NullOptionAssignmentModel (commit 5ce3ae2).
Checks: 0 simulated assignments, no trade below −1R, no credit ≤ 0 or ≥ width.

| | CAGR | Max DD (daily / QC) |
|---|---|---|
| S13 fixed | **18.6%** | 33.8% / 34.4% |
| Run B (every week, 5% risk) | 17.8% | 34.8% / 37.8% |
| SPY | 15.0% | 31.8% |

74 trades (73 scored; 7 settlement prices approximated by the next entry's 15:30 index price): **+0.133R ± 0.089**, 86% wins.
2012–17 +0.234R (13), 2018–26 +0.111R (60). 0.66R/yr; 0.25R/yr without the best 3 years (2020 3.48R, 2018 1.40R, 2021 1.16R).
Scoring note: settlement closes ride on the next entry's tag, so back-to-back trigger weeks were missing at first. Those were the
losers (7 of 8 missing were losses), which made the first count read 95% wins. They are approximated now.

| Year | S13 | SPY | Trades | Sum R |
|---|---|---|---|---|
| 2012 | 19.9 | 15.4 | 3 | +0.75 |
| 2013 | 30.2 | 32.4 | 1 | +0.18 |
| 2014 | 17.2 | 15.5 | 2 | +0.35 |
| 2015 | 11.4 | 0.9 | 5 | +1.08 |
| 2016 | 16.9 | 11.0 | 2 | +0.68 |
| 2017 | 19.5 | 21.6 | 0 | 0 |
| 2018 | −11.2 | −5.4 | 10 | +1.40 |
| 2019 | 36.9 | 32.8 | 3 | +0.64 |
| 2020 | 51.9 | 17.3 | 9 | +3.48 |
| 2021 | 40.4 | 30.0 | 4 | +1.16 |
| 2022 | −27.8 | −18.5 | 14 | −1.97 |
| 2023 | 27.0 | 26.2 | 7 | +0.36 |
| 2024 | 34.8 | 25.2 | 5 | +1.03 |
| 2025 | 24.1 | 18.7 | 7 | +0.84 |
| 2026 (to Sep) | 8.9 | 11.4 | 1 | −0.27 |

(Yearly % include the SPY sleeve. 2012/2013 also include the start-up period. 2018 shows positive R but a worse year than SPY, because SPY fell in the weeks the reserve was at risk.)

After tax (estimate): ≈ 15.5% vs SPY ≈ 13.2%. Excluding 2020: ≈ 17.8% vs 14.8% before tax.
**Verdict:** still passes narrowly, slightly better than before the fix. It is the better of the two overlay versions on return and drawdown, but
it rests on 73 trades with 2020 carrying a third of the R.
