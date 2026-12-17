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
