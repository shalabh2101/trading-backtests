# When to hold a leveraged index fund: 75-year study (2026-12-20)

Follow-up to `results/tqqq-200dma.md` (lesson 30). Sam's question: can short-term capital (Bucket 2, $74k cash, taxable) be deployed into 2x/3x index funds only at good times, and which indicator says when?

## Verdict
- **No rule clears the bar once it has to be chosen in advance and taxed.** Picking the best rule from past data every 5 years (walk-forward, 80 rules × 1x/2x/3x) made 9.4–9.9%/yr after tax from 1971 vs SPY's 10.5%, with 69% drawdowns. Choosing by risk-adjusted return picked 1x rules and made 6.3%.
- **The one sensible fixed rule, 3x S&P 500 above its 200-day average (T-bills otherwise), has a real pre-tax edge but a thin after-tax one:**
  - 1951–2026: 17.2%/yr vs SPY 11.2%; after NJ tax 13.7% vs 10.8%; max drawdown 63% vs 55%.
  - 1971–2026: 14.0% vs 11.0%; after tax **11.0% vs 10.5%**; drawdown 63% vs 55%. Much of the 75-year edge came from the 1950s (1954: +222%).
  - 2000–2026: 16 implementation versions (price vs total-return signal, trade same day or next, 0–3% band) range from 5.9% to 12.4% after tax (median 9.0%) vs SPY 7.3%. Tiny differences in when the whipsaws land move the result by 3–5 pts/yr (QC's run gave 13.8% pre-tax; this data gives 8.3–11.0% for the same rule).
  - 226 in-market spells since 1951: +8.7% ± 5.6% each, median −1.3%, 42% winners; the top 10 spells make 80% of the profit.
- **Adding a volatility filter (also require 20-day volatility < 20%)** cuts the worst drawdown to 47% (44–61% across versions) at the same after-tax return (13.3% from 1951; 10.5% from 1971 = SPY's 10.5%).
- **Tax is what kills it:** 6 switches a year make almost every gain short-term (35%). In a tax-free account the same rule would be +3 pts/yr over SPY from 1971 (14.0% vs 11.0%) with a deeper drawdown: that's a retirement-account question, not Bucket 2.
- **Dip-buying swings (3x after a 2–4% three-day drop in an uptrend, hold 5–10 days):** 2.7–8.5%/yr, every version below SPY. Swing trading the index with leverage fails again.
- **Nasdaq-100 (1986–2024):** the 200-day rule on 3x has an 88% drawdown (2000–02 −87%). Nasdaq is too volatile for 3x even with the filter.
- **Today's signal (18 Dec 2026 close):** S&P 500 7,301 is 1.1% below its 200-day (7,379) and 20-day volatility is 29%: both rules say **out** (T-bills).

## 1987 check
The 200-day rule left on the 15 Oct 1987 close (S&P 298.1 vs average 298.6), before the −20.5% day on 19 Oct; trading a day late, it sold on 16 Oct after a −15.5% day on the 3x fund. The volatility filter left on 14 Oct. So a crash that starts from a falling market is mostly avoided; a crash out of a calm uptrend is not (Feb 2020: −35% on the 3x rule).

## Method
- Data: S&P 500 daily closes 1950–2026 (two independent public copies agree to 0.2% on 19,330 days), Shiller monthly dividends for total return, FRED DTB3 3-month T-bill, Nasdaq-100 daily closes 1985–2024 (0.8%/yr dividend assumed). Sources in `analysis/lev_timing/README.md`.
- Funds: L × daily index total return − (L−1) × (T-bill + 0.5%) − 0.95% fee − calibrated extra drag (3x 3.0%, 2x 1.75%, from QC real TQQQ/UPRO/QLD/SSO). 1x = SPY with 0.09% fee.
- Signal at a close, trade at the next close unless stated; 10 bps per trade. NJ tax with FIFO lots (35% ≤ 1 year, 21.4% > 1 year), T-bill interest 35%, losses carried forward, paid yearly, liquidated at the end. Dividend tax and wash sales ignored for all (flatters SPY slightly).
- Rules tested (all reported in `results/raw_outputs/lev_timing/study_spx.txt`): price above SMA 50/100/150/200/250/300; 200-day with 1/2/3/5% bands; EMA 100/200; 50/200 and 20/100 crossovers; 200-day checked monthly; 20-day volatility below 15/20/25%; 200-day + volatility below 20/25/30%; volatility targeting 15–30% (± 200-day); dip-buying 2/3/4% × 5/10 days. Each on 1x, 2x, 3x.

## Key table (S&P 500, 1951-03 to 2026-12, trade next close)
CAGR / after tax / max drawdown; H1 = 1951–1988, H2 = 1989–2026; crash = worst fall inside each episode.

| Rule | CAGR | After tax | Max DD | H1 | H2 | Worst yr | Switches/yr | 73–74 | 1987 | 00–02 | 07–09 | 2020 | 2022 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SPY buy & hold | 11.2% | 10.8% | 55% | 11.2% | 11.1% | −37% | 0 | 45% | 33% | 48% | 55% | 34% | 25% |
| 1x 200-day | 10.3% | 7.6% | 23% | 11.8% | 8.8% | −16% | 6.1 | 10% | 16% | 14% | 11% | 13% | 17% |
| 2x 200-day | 13.8% | 10.6% | 45% | 15.9% | 11.7% | −35% | 6.0 | 21% | 31% | 27% | 22% | 24% | 32% |
| 2x 200-day + vol < 20% | 13.8% | 10.2% | 34% | 15.3% | 12.2% | −24% | 6.0 | 21% | 23% | 16% | 14% | 24% | 22% |
| **3x 200-day** | **17.2%** | **13.7%** | **63%** | 20.1% | 14.3% | −51% | 6.1 | 32% | 43% | 42% | 31% | 35% | 45% |
| **3x 200-day + vol < 20%** | **17.5%** | **13.3%** | **47%** | 19.4% | 15.5% | −35% | 5.9 | 32% | 33% | 25% | 21% | 35% | 31% |
| 3x 150-day | 16.1% | 12.6% | 79% | 19.8% | 12.4% | −54% | 8.2 | 34% | 33% | 59% | 26% | 38% | 46% |
| 3x 250-day | 13.2% | 11.1% | 82% | 15.4% | 11.0% | −48% | 5.1 | 43% | 78% | 43% | 41% | 46% | 49% |
| 3x 100-day | 11.3% | 8.2% | 91% | 16.1% | 6.6% | −61% | 10.6 | 40% | 30% | 75% | 34% | 23% | 53% |
| 3x 200-day monthly | 16.9% | 13.8% | 79% | 17.5% | 16.1% | −55% | 1.5 | 23% | 79% | 39% | 29% | 35% | 58% |
| 3x vol target 25% + 200-day | 14.2% | 9.9% | 42% | 17.4% | 11.0% | −29% | 31 | 26% | 22% | 20% | 17% | 21% | 22% |
| 3x buy & hold | 11.9% | 11.5% | 99% | 11.6% | 12.0% | −86% | 0 | 90% | 80% | 93% | 96% | 77% | 65% |
| 3x dip 3%/5 days | 7.0% | 4.5% | 34% | 5.4% | 8.7% | −13% | 3.1 | 0% | 29% | 18% | 16% | 16% | 13% |

By start year (CAGR / after tax / max DD):

| Start | SPY | 3x 200-day | 3x 200-day + vol | 2x 200-day |
|---|---|---|---|---|
| 1951 | 11.2 / 10.8 / 55% | 17.2 / 13.7 / 63% | 17.5 / 13.3 / 47% | 13.8 / 10.6 / 45% |
| 1971 | 11.0 / 10.5 / 55% | 14.0 / 11.0 / 63% | 14.2 / 10.5 / 47% | 12.0 / 9.1 / 45% |
| 2000 | 8.1 / 7.3 / 55% | 10.0 / 7.9 / 57% | 13.0 / 9.9 / 47% | 8.4 / 6.5 / 42% |
| 2010 | 13.5 / 12.1 / 34% | 14.6 / 11.9 / 56% | 15.4 / 12.1 / 47% | 11.5 / 9.2 / 42% |

Robustness (pre-tax, 1951–2026): without the best 3 years 13.7% vs SPY 10.1% (3x 200-day); behind SPY in 33 of 76 years; 10-year windows beat SPY 90% of the time (worst −7.8%/yr), 20-year windows 99%. Decade CAGR (SPY / 3x 200 / 3x 200+vol): 1950s 17/39/40, 1960s 8/16/15, 1970s 6/6/5, 1980s 17/29/26, 1990s 18/24/19, 2000s −1/0/7, 2010s 13/16/18, 2020s 14/14/13. Yearly table in `results/raw_outputs/lev_timing/detail.txt`.

## Tax-loss harvesting and sleeve scenarios (2026-12-20)
3x 200-day + vol < 20% rule, after tax: ST gains at 35% / all gains at 21.4% (harvested losses cover the short-term premium) / no tax (unlimited losses). From 1971: 10.5% / 11.6% / 14.2% vs SPY 10.5% / 10.5% / 11.0%. From 2000: 9.9% / 10.6% / 13.0% vs 7.3%. From 2010: 12.1% / 12.7% / 15.4% vs 12.1%.
Sleeves (SPY + share in the rule, from 1971): 70/30 11.0–11.5% after tax, drawdown 45% vs 55%; 50/50 11.0–11.7%, drawdown 40%. From 2010: 70/30 12.7–13.0% vs 12.1%, drawdown 36% vs 34%. Harvested losses are worth the same elsewhere, so the 35% column is the honest default. Raw output `results/raw_outputs/lev_timing/tax_scenarios.txt`.
