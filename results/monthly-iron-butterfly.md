# Monthly SPY iron butterfly: Cboe BFLY rules ± VIX filter / tastytrade management

Not from the YouTube pipeline. Added as a known benchmark after the 2DTE butterfly failed. Algorithm: `quantconnect/monthly_fly_qc.py`.
QuantConnect, real SPY minute data and option quotes, Jan 2018 to Sep 2026. Combo orders at bid/ask, no stops, early assignment off on every contract.
Trades are rebuilt with `analysis/qc_parse_iron_fly.py` and reconcile to account equity.

| Run | Settings | Trades | Win % (break-even) | $/butterfly (95% CI) | Avg R vs max loss | Account | Max DD |
|---|---|---|---|---|---|---|---|
| A | BFLY rules: roll on the monthly expiry day, ATM short, 5% wings, hold to expiry | 94 | 40.4 (48.0) | **−94.34 ± 153.98** | −0.152 ± 0.176 | −19.8% (−2.5%/yr) | 22.8% |
| B | A + VIX filter (VIX in top half of its 1-year range) | — | — | — | — | — | — |
| C | tastytrade: ~45 DTE entry, 25% profit take, close at 21 DTE | — | — | — | — | — | — |
| D | C + VIX filter | — | — | — | — | — | — |

**Run A detail:**
- Average credit $1,192 per butterfly on a $21 wing (credit is 56% of the wing).
- 30% of trades lost more than 75% of the maximum loss.
- P&L by year ($): 2018 −3,727; 2019 −647; 2020 −4,821; 2021 +410; 2022 −4,002; 2023 −6,750; 2024 +2,142; 2025 −987; 2026 −1,411.
- No simulated early assignment (the fix worked).

**Reading of A:** negative point estimate. The interval is wide (94 trades) but centred well below zero, and the strategy loses in 7 of 9 years. The max drawdown of 22.8% at 2% risk breaches the −20% kill switch.
- **Not directly comparable to the published BFLY index.** The index is on SPX (AM-settled), its returns are on collateral including T-bill interest, and its 35-year history includes regimes before 2018.
