# 2DTE ATM straddle as SPY iron butterfly (queue item 8, Kirubakaran)

Engine: QuantConnect, real SPY minute data and option quotes, Jan 2018 to Sep 3, 2026. Algorithm: `quantconnect/fly2dte_qc.py`.
Rules: enter 9:35 ET two sessions before the week's last expiry; sell the ATM put and call, wings ~2%; 100% stop per side (checked every 5 min); otherwise close 15:50 on expiry day.
Trades are rebuilt from the orders with `analysis/qc_parse_iron_fly.py` and reconcile to account equity.

| Run | Trades | Win % (break-even) | $/butterfly (95% CI) | Account | Max drawdown | Notes |
|---|---|---|---|---|---|---|
| Stops, old sizing (wing − credit) | 445 | 37.3 (44.5) | **−19.49 ± 18.00** | −32.2% | 41.1% | Risk understated ~2.5× (both sides can be stopped) |
| Stops, fixed sizing (2×wing − credit) | 375 | 36.5 (44.1) | **−19.61 ± 18.72** | −7.5% | 9.4% | 70 weeks skipped: 2% risk too small for one butterfly |
| No stop (`use_stop=0`) | — | — | — | — | — | **Pending** |

**By stops hit (fixed-sizing run):** none +$167 (91 trades); one side −$69 (276); both sides −$445 (8).
**P&L by year (fixed sizing, $):** 2018 −1,088; 2019 −720; 2020 +830; 2021 −2,393; 2022 −1,456; 2023 −1,579; 2024 −2,448; 2025 +1,536; 2026 −157.

**Verdict so far:** Failed with the stop as written. The stop fires on about 75% of trades and turns normal 2-day moves into losses. The no-stop run decides whether the structure itself has any edge.
