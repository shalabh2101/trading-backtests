# Put-spread overlay comparison: S13 trigger vs monthly 20Δ every week (2026-12-19)

QC project 41297340, backtest ffc98063a6b8a23c3bf389592630a7eb, code `quantconnect/overlay_compare_qc.py` (commit 5e32e7e). SPY options, real end-of-day bid/ask, sell at bid / buy at ask, $0.67/contract. Every account holds 90% SPY + 10% cash reserve (reserve above 10% swept into SPY monthly), except A (100% SPY). Taxes: NJ 35% short-term / 21.4% long-term, paid each year; "after tax" = value if liquidated at the end. Includes the fix for QC's Saturday-dated pre-2015 monthly expiries.

Accounts
- A: plain SPY buy-and-hold. C0: 90% SPY + 10% cash, no options.
- S13: next-week put spread ~1% → ~3% below, only after a SPY week below −2%; risk 10% of equity.
- M1 / M2: every Friday, a 45-DTE (31–59) put spread, short at 20Δ, long ~5% of spot lower, held to expiry; risk 1% / 2% of equity per trade.
- BOTH: S13 at 5% risk + M1 at 1%.

## Results ($, after tax at liquidation; DD = worst drawdown)

| Account | 2012 $74k | DD | 2019 $74k | DD | 2012 $0 + $1k biweekly | DD |
|---|---|---|---|---|---|---|
| A SPY | 449,443 | 31.8% | 211,175 | 31.8% | 1,050,993 | 31.8% |
| C0 cash 10% | 387,283 | 29.0% | 195,145 | 29.0% | 964,860 | 29.0% |
| S13 | **565,564** | 29.6% | **223,686** | 29.5% | **1,132,477** | 29.4% |
| M1 | 464,335 | 35.7% | 210,399 | 35.8% | 1,061,655 | 35.6% |
| M2 | 466,102 | 38.6% | 204,237 | 38.1% | 1,073,033 | 38.9% |
| BOTH | 545,544 | 35.8% | 212,333 | 35.8% | 1,117,979 | 35.7% |

vs SPY in $/yr after tax: S13 +$7.7k/yr from 2012, +$1.6k/yr from 2019; M1 +$1.0k/yr from 2012, −$0.1k/yr from 2019; M2 +$1.1k/yr, −$0.9k/yr; BOTH +$6.4k/yr, +$0.1k/yr.

Per-trade expectancy (R = max loss), 2012 $74k: S13 +0.082R ± 0.074 (83 trades; from 2019: +0.031R ± 0.104, 51); M1 +0.041R ± 0.015 (719); M2 +0.037R ± 0.016 (656, 65 skipped for the 5% open-risk cap); in BOTH the weekly leg +0.056R ± 0.079, the monthly leg +0.037R ± 0.016.

## Yearly return (TWR, 2012 $74k)

| Year | A | C0 | S13 | M1 | M2 | BOTH |
|---|---|---|---|---|---|---|
| 2012 | +11.8 | +10.7 | +18.5 | +12.6 | +11.8 | +15.9 |
| 2013 | +33.5 | +29.8 | +36.4 | +35.2 | +38.9 | +38.9 |
| 2014 | +15.1 | +13.6 | +24.3 | +15.6 | +17.1 | +21.0 |
| 2015 | −0.6 | −0.4 | +14.7 | −0.5 | −0.0 | +6.6 |
| 2016 | +11.4 | +10.4 | +6.5 | +12.5 | +14.4 | +9.8 |
| 2017 | +21.1 | +19.1 | +18.4 | +22.3 | +24.1 | +22.1 |
| 2018 | −5.8 | −5.0 | −11.5 | −8.7 | −10.7 | −8.1 |
| 2019 | +32.1 | +28.9 | +34.6 | +36.3 | +38.9 | +39.9 |
| 2020 | +17.5 | +16.4 | +33.6 | +13.9 | +5.8 | +19.9 |
| 2021 | +28.3 | +26.0 | +28.1 | +31.0 | +29.5 | +34.3 |
| 2022 | −18.4 | −16.9 | −24.3 | −21.2 | −19.7 | −27.2 |
| 2023 | +25.7 | +23.6 | +24.6 | +29.1 | +28.6 | +25.2 |
| 2024 | +26.4 | +24.2 | +27.1 | +28.8 | +31.5 | +28.1 |
| 2025 | +17.0 | +15.8 | +17.0 | +12.7 | +10.5 | +15.6 |

TWR CAGR pre-tax (2012 $74k): A 14.45%, C0 13.26%, S13 16.22%, M1 14.60%, M2 14.66%, BOTH 15.87%.

## Reading
- The monthly 20Δ spread has a real but small edge: +0.04R per trade with a CI that excludes zero over 700 trades. It is the only every-week option trade so far whose CI clears zero on SPY. But at 1–2% risk it adds about $1k/yr and makes the worst drawdown 4–7 points deeper (it loses in 2018, 2020, 2022 and 2025). Not worth it.
- S13 still wins, but its edge is concentrated: 2015 (+15 pts over SPY), 2020 (+16), 2014 (+9) and 2012 (+7) make it; it trails SPY in 2016, 2018 and 2022. From a 2019 start it adds only $1.6k/yr and its CI includes zero. "Fires rarely" is the design: about 6 trades a year, each with 10% risk.
- Combining them is worse than S13 alone in every scenario: the monthly leg takes open-risk room and adds drawdown.
- Lesson 26 check (Saturday-expiry fix): the SIP + S13 account is $1,132,477 here vs $1,136,675 in lesson 26 (+0.044R vs +0.047R, 90 trades): no material change; lesson 26 stands.
- Coverage: 768 weeks, 1 week with no chain, 1 with no weekly expiry.
