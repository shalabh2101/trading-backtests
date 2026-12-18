# Should the biweekly SIP go through an options account? (QC, 2012–2026)

*2026-12-18. Sam's plan: put the biweekly SIP into an options account, trade defined-risk options, and move the profits into the ETF. Tested against a plain SIP with real SPY weekly-option end-of-day bid/ask. Code `quantconnect/sip_options_qc.py` (commit 5f59f49), QC project 41232762, backtest e0269593cb22a63f2622979a53929862. All numbers above are copied from the backtest log.*

**Verdict: keep the SIP going straight into the ETF.** Routing it through cash-secured puts costs a little. Keeping 10% as an options reserve and selling spreads every week costs a lot. The one version that added money is selling a put spread only after SPY falls > 2% in a week (S13). It made +$86k after tax on $384k contributed (2012–26), but **lost $8k** for the 2019–26 cohort, and its per-trade edge isn't statistically clear (+0.047R ± 0.081, 90 trades).

## Setup
- $1,000 every second Friday into SPY (2012-01 → 2026-11; $384k contributed). Also tested: a $74k start plus the same SIP, and a 2019 start.
- Weekly step at the close. Options: SPY weekly puts expiring in 4–10 days, natural fills (sell at bid, buy at ask), $0.67/contract, held to expiry, fractional contracts.
- Tax (NJ): option gains and T-bill interest 35% each year (losses carried forward), dividends 21.4% each year, paid from the account; at the end everything is sold and long-term gains taxed 21.4%.
- Accounts:
  - **A:** plain SIP.
  - **B1/B2:** SIP via cash-secured puts. Sell next-week puts on the waiting cash (ATM / 2% OTM). If assigned you own shares; cash not used within 4 weeks is bought anyway.
  - **C0:** control: 90% to SPY, 10% kept as cash, no options.
  - **C1:** C0 + a put spread (1%→3% below) every week, 5% max loss, reserve above 10% swept into SPY monthly.
  - **C2:** same, but only after SPY fell > 2% that week, 10% max loss (S13 rule).

## Results
| Account (2012 start, $0 + $1k biweekly) | Value pre-tax | **After tax, liquidated** | vs plain SIP | IRR after tax | Max DD | Per-trade |
|---|---|---|---|---|---|---|
| A plain SIP | $1,212,150 | **$1,050,993** | — | 12.74% | 31.8% | — |
| B1 SIP via ATM puts | $1,205,335 | $1,045,208 | −$5,785 | 12.67% | 31.8% | premium 0.52% of cash/wk, 217 assignments |
| B2 SIP via 2% OTM puts | $1,205,007 | $1,044,350 | −$6,643 | 12.66% | 31.8% | 0.16%/wk |
| C0 90% SPY + 10% cash | $1,104,226 | $964,860 | −$86,133 | 11.71% | 29.0% | — |
| C1 + put spread every week | $1,013,606 | $873,710 | **−$177,283** | 10.51% | 32.9% | −0.019R ± 0.022 (744) |
| C2 + put spread after −2% week | $1,312,797 | **$1,136,675** | **+$85,682** | 13.68% | 29.4% | +0.047R ± 0.081 (90) |

| Same, $74k start + $1k biweekly | After tax | vs A | IRR |
|---|---|---|---|
| A | $1,500,459 | — | 12.87% |
| B1 / B2 | $1,479,725 / $1,475,045 | −$20.7k / −$25.4k | 12.72 / 12.69% |
| C0 | $1,352,090 | −$148.4k | 11.79% |
| C1 | $1,297,434 | −$203.0k | 11.36% |
| C2 | $1,714,425 | +$214.0k | 14.23% |

| 2019 start, $0 + $1k biweekly ($202k in) | After tax | vs A | IRR |
|---|---|---|---|
| A | $346,294 | — | 13.79% |
| B1 / B2 | $343,942 / $343,552 | −$2.4k / −$2.7k | 13.62 / 13.59% |
| C0 | $332,505 | −$13.8k | 12.76% |
| C1 | $299,397 | −$46.9k | 10.10% |
| C2 | $337,990 | **−$8.3k** | 13.18% (−0.024R ± 0.114, 57 trades) |

### Year by year ($74k start; time-weighted return)
| Year | A | B1 | C0 | C1 | C2 |
|---|---|---|---|---|---|
| 2013 | +33.5% | +32.6% | +29.8% | +58.8%* | +35.9% |
| 2014 | +15.2% | +15.0% | +13.6% | +0.5% | +24.6% |
| 2015 | −0.5% | −0.5% | −0.4% | −2.9% | +14.8% |
| 2016 | +11.5% | +11.4% | +10.4% | +12.0% | +6.7% |
| 2017 | +21.2% | +21.1% | +19.1% | +26.6% | +18.4% |
| 2018 | −5.7% | −5.8% | −5.0% | −15.9% | −10.9% |
| 2019 | +32.2% | +32.1% | +28.9% | +31.2% | +35.3% |
| 2020 | +17.6% | +17.5% | +16.4% | +13.8% | +34.3% |
| 2021 | +28.3% | +28.3% | +26.0% | +27.0% | +27.2% |
| 2022 | −18.4% | −18.4% | −16.9% | −20.0% | −24.0% |
| 2023 | +25.7% | +25.7% | +23.6% | +23.8% | +24.4% |
| 2024 | +26.4% | +26.4% | +24.2% | +24.9% | +27.3% |
| 2025 | +17.0% | +17.0% | +15.8% | +15.8% | +17.0% |
*Years include the after-tax-day mark (taxes paid in the first week of the next year), so they are approximate; 2013's C1 figure is inflated by a small base.

## What this says
1. **Cash collateral is the cost.** Money parked as collateral earns T-bills instead of SPY. Holding just 10% back (C0) cost $86k over 15 years, before any option trade. An account where all of the SIP waits as collateral would cost far more.
2. **Selling puts to enter the SIP ("get paid to wait") ≈ no change.** The premium almost exactly offsets buying later and higher: −$6k on $1.05M.
3. **Every-week put spreads on SPY lost** (−0.019R; run B on SPXW at 15:30 hourly fills made +0.027R). This thin edge doesn't survive SPY weekly end-of-day bid/ask. Treat run B as fragile.
4. **Only the selloff trigger (S13) added money**, and only from the 2012 start (+0.9 pts/yr IRR). From 2019 it lost a little. Gains come from 2014–15 and 2020; 2018 and 2022 were worse than plain SIP. That matches the S13 rerun on SPX (18.6% vs 15.0%, worse 2022).
5. The idea "options profits feed the ETF" works only if the options trade itself has an edge. Moving profits doesn't create any.

## Limits
SPY weekly options at the daily close (not intraday); no early assignment on weekly puts; fractional contracts (a real $1k SIP can't trade one SPY contract; XSP would be needed); taxes simplified (premium on an assigned put treated as income, not a basis reduction); 1 week without a chain.
