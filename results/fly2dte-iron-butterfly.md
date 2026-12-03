# 2DTE ATM straddle as SPY iron butterfly (queue item 8, Kirubakaran)

Engine: QuantConnect, real SPY minute data and option quotes, Jan 2018 to Sep 3, 2026. Algorithm: `quantconnect/fly2dte_qc.py`.
Rules: enter 9:35 ET two sessions before the week's last expiry; sell the ATM put and call, wings ~2%; 100% stop per side (checked every 5 min); otherwise close 15:50 on expiry day.
Trades are rebuilt from the orders with `analysis/qc_parse_iron_fly.py` and reconcile to account equity.

| Run | Trades | Win % (break-even) | $/butterfly (95% CI) | Account | Max drawdown | Notes |
|---|---|---|---|---|---|---|
| Stops, old sizing (wing − credit) | 445 | 37.3 (44.5) | **−19.49 ± 18.00** | −32.2% | 41.1% | Risk understated ~2.5× (both sides can be stopped) |
| Stops, fixed sizing (2×wing − credit) | 375 | 36.5 (44.1) | **−19.61 ± 18.72** | −7.5% | 9.4% | 70 weeks skipped: 2% risk too small for one butterfly |
| No stop (`use_stop=0`) | 439 | 48.1 (55.7) | **−40.82 ± 35.08** | −54.6% | 62.0% | 16 trades hit by simulated early assignment (a QuantConnect setting bug, since fixed); excluding them: −$46.06, so the verdict holds |

**By stops hit (fixed-sizing run):** none +$167 (91 trades); one side −$69 (276); both sides −$445 (8).
**P&L by year (fixed sizing, $):** 2018 −1,088; 2019 −720; 2020 +830; 2021 −2,393; 2022 −1,456; 2023 −1,579; 2024 −2,448; 2025 +1,536; 2026 −157.

**No-stop P&L by year ($):** 2018 −12,424; 2019 −6,156; 2020 +11,484; 2021 −13,026; 2022 −32,720; 2023 −4,342; 2024 −3,176; 2025 +12,968; 2026 −6,996.

**Final verdict: Failed.** With or without the stop, the 2-day ATM butterfly loses on SPY. Removing the stop roughly doubles the loss per trade, because losing weeks then run to the full wing. The earlier "+$167 when no stop fired" figure was hindsight selection: those were the calm weeks.
