# TQQQ / leveraged index above the 200-day average (Implied Edge video, 2026-12-19)

**Source:** YouTube "Why the 200-Day MA Works on TQQQ, Not QQQ" (Implied Edge, video 9WR5vrDemmA).
**Guest rule:** at each daily close, hold TQQQ (3x Nasdaq-100) if QQQ closes above its 200-day simple average; otherwise sell everything and hold T-bills.
**Guest claim (1986–2026, rebuilt history, 0.05%/trade):** 18.6%/yr vs 12.1% for TQQQ buy-and-hold and 14.4% for QQQ; still −96.1% in the dot-com crash; on plain QQQ the same rule loses to buy-and-hold.

## Verdict
- **The guest's exact rule fails our bar.** 2000–26: 12.1%/yr (10.1% after NJ tax) vs SPY 8.3% (7.5%), but a **94% max drawdown**; the first half (2000–mid 2013) made **−8.7%/yr vs SPY +2.8%** (sign flip); without its best 3 years it trails SPY (2.5% vs 5.9%); per-trade mean +10.4% ± 11.6% (CI includes zero; 17% winners). Its strong 2010–26 numbers (real TQQQ 31.2%/yr, 25.8% after tax, 56% drawdown) are leverage in a bull market (lesson 17).
- **Best variant: 3x S&P 500 (UPRO) above SPY's 200-day average.** 2000–26: 13.8%/yr (11.2% after tax) vs SPY 8.3% (7.5%), max drawdown 56% vs 55%; both halves ahead; robust to trading a day late (12.9%) and a ±2% band (16.3%); 10-year windows beat SPY 96% of the time. **But:** with a 100-day or 50-day average it collapses (6.7% and 2.3%/yr, 87–90% drawdowns); without its best 3 years it only ties SPY (6.1% vs 5.7%); per-trade +7.1% ± 6.8% (barely above zero); real UPRO 2009–26 had a 52% drawdown vs SPY's 34% and −40% in 2022 vs −18%. **Promising, not proven.** Not promoted.
- The mechanism is real and simple: volatility clusters below the average, and daily-reset leverage loses most in volatile chop (volatility drag). The filter does not predict crashes; it only steps out of the high-volatility regime. That helps a 3x fund and costs a 1x fund return (lesson 6).

## Method
- QuantConnect project 41297486, daily dividend-adjusted closes for SPY, QQQ, TQQQ, QLD, UPRO, SSO, 1999-03-10 to 2026-09-18 (QC holds back 90 days). Signal from 1999-12-22.
- Simulated in the algorithm from closes (no orders): a position chosen at a close earns the next day's return; "lag1" trades one day later. 10 bps per switch. Cash earns the year's average 3-month T-bill yield.
- Synthetic 2x/3x series for the whole period: L × daily index return − (L−1) × (T-bill + 0.5%) − 0.95% fee − an extra drag **calibrated so the synthetic CAGR equals the real fund's** over its life: TQQQ +2.98%/yr, QLD +1.71%, UPRO +3.02%, SSO +1.79% (uncalibrated synthetic TQQQ overstated the real fund by 4.3 pts/yr). Run 1 (uncalibrated) is kept in raw_outputs for the record.
- NJ tax: each in-market spell is a lot, 35% if ≤ 365 days else 21.4%; T-bill interest 35%; losses carried forward; tax paid yearly from the account; liquidated at the end. Buy-and-hold pays 21.4% once at the end. Wash sales and dividend tax ignored for all (wash sales mostly defer losses from 1–3-day whipsaws).
- Not covered: pre-1999 data (QC has none), so no 1987. A one-day −20% crash from above the average would cost a 3x fund ~60% in a day; the guest's 1986 history includes 1987, ours doesn't.

## Results (calibrated, backtest 02df1bb9a72d9310b6edfc1bbb1c22ef; SPY checks 8f1b89b1d4b13da0705467704ea36762)
CAGR / max drawdown [after tax] / switches. H1 = Dec 1999–May 2013, H2 = Jun 2013–Sep 2026.

| Variant | 2000–26 | 2003–26 | 2010–26 | H1 | H2 |
|---|---|---|---|---|---|
| SPY buy & hold | 8.3% / 55% [7.5%] | 11.4% / 55% | 14.5% / 34% [13.0%] | 2.8% | 14.2% |
| QQQ buy & hold | 8.8% / 83% [8.0%] | 16.0% / 53% | 19.4% / 35% [17.8%] | −1.0% | 19.8% |
| 3x QQQ buy & hold | −0.8% / 100% | 28.9% / 95% | 42.4% / 81% [40.4%] | −30.9% | 42.9% |
| QQQ + 200-day | 8.1% / 54% [6.4%] 186 | 11.1% / 26% | 13.2% / 25% [10.4%] | 1.0% | 15.8% |
| **3x QQQ + 200-day (guest)** | **12.1% / 94% [10.1%] 186** | 23.3% / 63% | 29.9% / 59% [24.7%] | **−8.7%** | 38.0% |
| same, trade a day late | 15.7% / 86% [12.9%] | 23.6% / 62% | 28.2% / 62% [23.2%] | −1.6% | 36.2% |
| 3x QQQ + 100-day | 6.7% / 93% [4.8%] 320 | 13.4% / 75% | 19.3% / 59% | −6.7% | 22.3% |
| 3x QQQ + 50-day | 11.0% / 87% [7.6%] 428 | 17.7% / 55% | 21.0% / 55% | 0.7% | 22.5% |
| 3x QQQ + 200-day ±2% band | 13.3% / 90% [10.9%] 62 | 22.2% / 71% | 27.0% / 71% | −3.8% | 33.6% |
| 2x QQQ + 200-day | 11.1% / 83% [9.0%] 186 | 17.8% / 47% | 22.2% / 44% [18.0%] | −2.9% | 27.3% |
| **3x SPY + 200-day** | **13.8% / 56% [11.2%] 174** | 18.4% / 53% | 22.0% / 53% [17.8%] | 3.4% | 25.3% |
| same, trade a day late | 12.9% / 58% [10.3%] | 17.3% / 58% | 19.4% / 57% [15.6%] | 5.1% | 21.3% |
| 3x SPY + 200-day ±2% band | 16.3% / 58% [13.0%] 40 | 20.0% / 58% | 22.2% / 58% [17.9%] | 11.5% | 21.3% |
| 3x SPY + 100-day | 6.7% / 90% [4.9%] 292 | 16.2% / 50% | 19.8% / 48% | −5.3% | 20.4% |
| 3x SPY + 50-day | 2.3% / 87% [1.5%] 466 | 8.5% / 78% | 12.9% / 55% | −5.9% | 11.3% |
| 2x SPY + 200-day | 10.4% / 40% [8.2%] 174 | 13.4% / 38% | 15.8% / 38% [12.5%] | 3.5% | 17.9% |
| same, trade a day late | 9.8% / 43% [7.7%] | 12.7% / 43% | 14.1% / 43% [11.2%] | 4.7% | 15.4% |

Real funds: TQQQ buy & hold 2010–26 42.4% / 82% [40.4%]; real TQQQ + 200-day 31.2% / 56% [25.8%]; real UPRO buy & hold 2009–26 32.7% / 77%; real UPRO + 200-day 24.5% / 52% [19.5%] vs SPY 15.1% / 34% [13.6%].
Blends of SPY with the guest's rule (rebalanced yearly, 2000–26): 80/20 10.4% / 62%; 70/30 11.3% / 69%; 50/50 12.4% / 79%.

### Robustness (2000–26)
| | Without best 3 yrs vs SPY | Years behind SPY | 5-yr windows beating SPY / worst | 10-yr windows / worst | Per spell (95% CI) |
|---|---|---|---|---|---|
| 3x QQQ 200 (guest) | 2.5% vs 5.9% | 13/28 | 75% / −37.9%/yr | 75% / −15.4%/yr | +10.4% ± 11.6%, n=94, 17% wins, worst −49% |
| 2x QQQ 200 | 4.9% vs 6.4% | 11/28 | 70% / −24.1% | 76% / −7.6% | |
| 3x SPY 200 | 6.1% vs 5.7% | 10/28 | 83% / −8.2% | 96% / +0.3% | +7.1% ± 6.8%, n=88, 22% wins, worst −19% |
| 2x SPY 200 | 7.0% vs 8.6% | 11/28 | 69% / −4.3% | 82% / +1.2% | +4.4% ± 4.2%, n=88 |

Top 5 spells make all the profit: guest rule +95…+331%, the other 89 spells sum to −163%.

### Yearly returns (%)
| Year | SPY | QQQ | 3x QQQ B&H | 3x QQQ 200 | 2x QQQ 200 | 3x SPY 200 | 2x SPY 200 |
|---|---|---|---|---|---|---|---|
| 2000 | −9 | −37 | −90 | −73 | −50 | −41 | −27 |
| 2001 | −12 | −33 | −88 | −36 | −24 | 2 | 3 |
| 2002 | −22 | −38 | −86 | −22 | −15 | −11 | −7 |
| 2003 | 28 | 49 | 162 | 89 | 60 | 57 | 37 |
| 2004 | 11 | 11 | 18 | −7 | −3 | 4 | 4 |
| 2005 | 5 | 2 | −5 | −28 | −19 | −16 | −10 |
| 2006 | 16 | 7 | 9 | 6 | 6 | 26 | 17 |
| 2007 | 5 | 19 | 45 | 45 | 33 | −23 | −14 |
| 2008 | −37 | −42 | −89 | −43 | −30 | −1 | 0 |
| 2009 | 26 | 55 | 193 | 97 | 61 | 69 | 45 |
| 2010 | 15 | 19 | 45 | −15 | −8 | −11 | −6 |
| 2011 | 2 | 3 | −11 | −38 | −25 | −31 | −21 |
| 2012 | 16 | 18 | 46 | 23 | 17 | 32 | 22 |
| 2013 | 32 | 37 | 132 | 132 | 78 | 112 | 67 |
| 2014 | 13 | 19 | 52 | 52 | 35 | 28 | 19 |
| 2015 | 1 | 9 | 13 | −5 | −2 | −19 | −13 |
| 2016 | 12 | 7 | 8 | −10 | −6 | 26 | 18 |
| 2017 | 22 | 33 | 115 | 115 | 69 | 69 | 43 |
| 2018 | −5 | 0 | −19 | −24 | −14 | −12 | −6 |
| 2019 | 31 | 39 | 136 | 52 | 35 | 46 | 30 |
| 2020 | 18 | 49 | 109 | 98 | 69 | 16 | 14 |
| 2021 | 29 | 27 | 78 | 78 | 52 | 93 | 58 |
| 2022 | −18 | −33 | −79 | −43 | −31 | −40 | −28 |
| 2023 | 26 | 55 | 221 | 128 | 78 | 40 | 27 |
| 2024 | 25 | 26 | 71 | 71 | 48 | 77 | 49 |
| 2025 | 18 | 21 | 43 | 33 | 24 | 29 | 20 |
| 2026* | 13 | 18 | 44 | 28 | 21 | 18 | 13 |
*to 18 Sep 2026.

### In dollars at $74k (after NJ tax, 2000–26)
SPY ≈ $512k; guest rule ≈ $970k but it fell to ~6% of its peak in 2000–02; 3x SPY + 200-day ≈ $1.27M, worst fall 56% (≈ −$40k on the starting $74k in 2000–02, −$400k+ from a 2022-size peak).

## Why the guest's numbers differ from ours
- His history starts in 1986 and gets 13 years of the 1990s bull before the crash; ours starts at the 1999–2000 top. Over 2000–13 his rule lost 8.7%/yr.
- Our synthetic leverage is calibrated to the real funds (+3 pts/yr of drag the naive formula misses).
- His "every average from 30 to 300 days beats buy-and-hold" compares with 3x buy-and-hold (which went to zero in 2000–02), not with SPY. Against SPY, the 100-day versions lose.
