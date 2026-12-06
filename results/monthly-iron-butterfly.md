# Monthly SPY iron butterfly: Cboe BFLY rules ± VIX filter / tastytrade management

Not from the YouTube pipeline. Added as a known benchmark after the 2DTE butterfly failed. Algorithm: `quantconnect/monthly_fly_qc.py`.
QuantConnect, real SPY minute data and option quotes, Jan 2018 to Sep 2026. Combo orders at bid/ask, no stops, early assignment off on every contract.
Trades are rebuilt with `analysis/qc_parse_iron_fly.py` and reconcile to account equity.

| Run | Settings | Trades | Win % (break-even) | $/butterfly (95% CI) | Avg R vs max loss | Account | Max DD |
|---|---|---|---|---|---|---|---|
| A | BFLY rules: roll on the monthly expiry day, ATM short, 5% wings, hold to expiry | 94 | 40.4 (48.0) | **−94.34 ± 153.98** | −0.152 ± 0.176 | −19.8% (−2.5%/yr) | 22.8% |
| B | A + VIX filter (VIX ≥ its 1-year median), **hourly data** | 54 | 50.0 (42.8) | **+97.82 ± 228.28** | +0.026 ± 0.247 | −3.0% (−0.35%/yr) | 11.1% |
| A-hour | A on hourly data (same entry/exit times as B) | 95 | 50.5 (47.9) | +33.36 ± 156.84 | −0.010 ± 0.162 | −7.0% (−0.83%/yr) | 15.9% |
| C | tastytrade: ~45 DTE entry, 25% profit take, close at 21 DTE (minute data) | 97 | 28.9 (68.1) | **−211.52 ± 66.01** | −0.278 ± 0.091 | −37.3% (−5.2%/yr) | 37.3% |
| D | C + VIX filter | — | — | — | — | — | — | **Not run**: the filter adds ~0.04R and C is −0.28R ± 0.09, so it can't rescue C |

**Run A detail:**
- Average credit $1,192 per butterfly on a $21 wing (credit is 56% of the wing).
- 30% of trades lost more than 75% of the maximum loss.
- P&L by year ($): 2018 −3,727; 2019 −647; 2020 −4,821; 2021 +410; 2022 −4,002; 2023 −6,750; 2024 +2,142; 2025 −987; 2026 −1,411.
- No simulated early assignment (the fix worked).

**Reading of A:** negative point estimate. The interval is wide (94 trades) but centred well below zero, and the strategy loses in 7 of 9 years. The max drawdown of 22.8% at 2% risk breaches the −20% kill switch.
- **Not directly comparable to the published BFLY index.** The index is on SPX (AM-settled), its returns are on collateral including T-bill interest, and its 35-year history includes regimes before 2018.

**Run B detail:**
- First attempt with the "top half of 1-year range" filter made 0 trades (too strict), so it was switched to the median.
- 54 completed trades (2 excluded as incomplete at the data end).
- P&L by year ($): 2018 −1,630; 2019 −176; 2020 +845; 2021 −106; 2022 +445; 2023 −2,711; 2024 +3,726; 2025 −715; 2026 +918.

**Reading of B: break-even, not an edge.**
- The point estimate is slightly positive, but the 95% interval runs from about −0.22R to +0.27R per trade.
- **Apples-to-apples check:** A's own trades in the same 52 months that B traded averaged **−0.138R**, while B averaged **+0.026R** on near-identical trades.
  - The months the filter skipped were only slightly worse in A (−0.171R).
  - So most of B's improvement comes from **execution timing** (hourly data: exit 14:55 and enter on the 15:00 bar, versus minute data at 15:50/15:51), not from the VIX filter.
  - That gap (~0.16R) shows how sensitive monthly butterfly results are to execution details. It's itself a warning against trusting small edges.
- **To isolate the filter:** rerun A on hourly data (`option_res=hour`, `vix_filter=0`). This is now "run A-hour".

**Run A-hour (isolating the filter), 2026-12-06:**

| Slice (hourly data) | Trades | Avg R (95% CI) | $/butterfly |
|---|---|---|---|
| A-hour, all months | 95 | −0.010 ± 0.162 | +33 |
| A-hour, months the filter traded | 54 | +0.007 ± 0.249 | +81 |
| A-hour, months the filter skipped | 41 | −0.032 ± 0.185 | −29 |
| B (filter on) | 54 | +0.026 ± 0.247 | +98 |

- **The VIX filter adds about +0.04R per trade**, well inside the noise. Not a real effect on this sample.
- **Hourly data reads about +0.09R per trade better than minute data** on the same months (94 matched months, correlation 0.97). Hourly fills use quotes up to an hour stale, so treat the hourly numbers as **optimistic**. Minute data is the reference.
- **Verdict for the monthly butterfly (BFLY rules ± VIX filter): no edge.**
  - Minute data: −0.15R per trade.
  - Hourly data: about 0R.
  - The filter makes no measurable difference.
  - None of these beats SPY or justifies a trading lane.
- Remaining: tastytrade management (C, D), run on **minute** data to avoid the hourly optimism.

**Run C detail (2026-12-06):**
- Exits: 92 at 21 days left, 5 at the 25% profit target. The target almost never hits in 24 days.
- Lost money in **every year** 2018–2026 (−$1.2k to −$7.9k a year).
- Average credit $1,427 on a $21.7 wing (credit is 67% of the wing).

**Why management made it worse:**
1. An at-the-money butterfly earns most of its time decay in the **last 2–3 weeks**. Closing at 21 days left gives up exactly that part.
2. Between 45 and 21 days, the position mostly carries **movement risk** (any SPY move away from the short strike hurts) with little decay to offset it.
3. Every trade pays the bid/ask on **8 legs** (4 in, 4 out before expiry) instead of 4 plus expiry.
- Result: 29% wins against 68% needed. The confidence interval is far below zero. The −20% kill switch is breached.

**FINAL VERDICT, monthly SPY iron butterfly: Failed (closed).**
- No variant shows an edge: Cboe rules −0.15R (minute data), VIX filter ≈ no change, tastytrade management −0.28R.
- The monthly butterfly is not a candidate for the options lane.
