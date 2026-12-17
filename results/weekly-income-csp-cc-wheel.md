# Weekly options income on SPY: cash-secured puts, covered calls, wheel, put spreads — QuantConnect, 2010–2026 (2026-12-17)

**Question (Sam):** is there a consistent weekly options income setup (CSP, covered calls, wheel, credit spreads, with VIX / trend filters, defined risk) that beats holding SPY after tax in Bucket 2 ($74k cash, no margin)?

**Answer: no.** Weekly cash-secured puts have a real, statistically clear edge per trade (the volatility risk premium), but in a cash account they can only hold about half of SPY's market exposure, so they trail SPY by 3–7 points a year before tax and 5–9 after. Covered calls have no edge (calls are not overpriced in an up-drifting market). Put credit spreads at 2% risk earn T-bill-like returns. No filter turns any of them into a SPY beater. **Verdict: Failed the bar.** The best *income* setup is useful only as a lower-risk substitute for part of an equity allocation.

## Method
- `quantconnect/weekly_quote_logger_qc.py` (QC project 41165955): on the last trading day of each week (~15:00 ET) it records the real bid/ask of SPY options expiring the next week on a moneyness grid (puts +1% to −8%, calls −1% to +5%), SPY's 200-day average, VIX, dividends and the SPY close on the previous expiry. 852 weeks, Jan 2010 – Sep 2026, 851 settled. (Free tier caps logs at 10 KB per backtest, so the data rides in the tags of 1-share SPY orders.)
- `analysis/weekly_income_sim.py` / `.js` (identical rules, checked on a sample): sell at the **bid**, buy at the **ask**, $0.05/contract fees, settle at intrinsic value on the expiry-day close. $74,000 start; puts fully cash-secured; idle cash earns T-bills.
- Taxes paid every year-end: option P&L at 35% (SPY options) or 26.8% (XSP/SPX 1256), T-bill interest 35%, dividends 21.4%, stock gains by holding period; everything liquidated and taxed at the end. SPY buy-and-hold: dividends taxed yearly, gain taxed at 21.4% at the end.
- Every variant run is listed below (31), not just the best.

## Results (pre-tax CAGR, worst weekly drawdown, after-tax CAGR)
| Variant | CAGR | Max DD | Sharpe | After tax (SPY opts) | After tax (XSP 1256) | vs SPY/yr 2010–17 | 2018–26 | w/o best 3 yrs | Per trade, % of capital (95% CI) | Win weeks |
|---|---|---|---|---|---|---|---|---|---|---|
| **SPY buy & hold** | **14.1%** | **31.8%** | 0.90 | **12.4%** | | | | | | |
| CSP ATM | 10.8% | 19.5% | 1.23 | 7.0% | 7.8% | −1.0 | −6.2 | −6.2 | +0.195 ± 0.088 | 74% |
| CSP −1% | 9.8% | 17.7% | 1.42 | 6.2% | 7.0% | −3.4 | −6.4 | −8.5 | +0.172 ± 0.070 | 83% |
| CSP −2% | 8.4% | 16.4% | 1.53 | 5.3% | 6.1% | −5.9 | −6.9 | −10.6 | +0.146 ± 0.056 | 91% |
| CSP −3% | 7.0% | 15.5% | 1.60 | 4.5% | 4.9% | −7.6 | −7.8 | −12.4 | +0.116 ± 0.045 | 95% |
| CSP ATM, VIX > 20 only | 6.3% | 10.2% | 1.10 | 4.1% | 4.5% | −9.9 | −7.1 | −12.5 | +0.370 ± 0.220 (237) | 73% |
| CSP −1%, VIX > 20 | 5.9% | 9.9% | 1.27 | 3.8% | 4.3% | −10.5 | −7.2 | −13.2 | +0.346 ± 0.181 | 79% |
| CSP −2%, VIX > 20 | 5.6% | 9.4% | 1.43 | 3.6% | 4.1% | −10.8 | −7.5 | −13.7 | +0.323 ± 0.147 | 86% |
| CSP −3%, VIX > 20 | 5.1% | 8.7% | 1.61 | 3.3% | 3.6% | −11.0 | −8.3 | −14.5 | +0.283 ± 0.119 | 92% |
| CSP ATM, SPY > 200-day | 8.1% | 11.3% | 1.27 | 5.1% | 5.6% | −4.9 | −8.0 | −9.4 | +0.170 ± 0.083 (684) | 75% |
| CSP −1%, trend | 7.1% | 11.2% | 1.46 | 4.5% | 5.0% | −6.6 | −8.4 | −10.8 | +0.146 ± 0.061 | 84% |
| CSP −2%, trend | 6.0% | 8.9% | 1.71 | 3.8% | 4.3% | −8.7 | −8.7 | −12.4 | +0.121 ± 0.046 | 93% |
| CSP −3%, trend | 4.7% | 8.3% | 1.70 | 3.1% | 3.2% | −10.1 | −9.9 | −14.1 | +0.089 ± 0.036 | 97% |
| Covered call ATM | 10.6% | 26.4% | 1.04 | 8.8% | 8.8% | −2.2 | −5.2 | −5.9 | −0.072 ± 0.082 | 59% |
| CC +1% | 11.0% | 25.8% | 0.96 | 9.3% | 9.3% | −1.7 | −4.5 | −4.3 | −0.054 ± 0.062 | 73% |
| CC +2% | 11.6% | 25.0% | 0.95 | 10.0% | 10.0% | −1.5 | −3.6 | −3.4 | −0.033 ± 0.048 | 86% |
| CC +3% | 11.9% | 24.7% | 0.94 | 10.3% | 10.3% | −1.3 | −3.2 | −3.0 | −0.024 ± 0.042 | 92% |
| CC ATM, VIX > 20 | 10.8% | 26.0% | 0.89 | 9.0% | 9.0% | −2.2 | −4.5 | −4.9 | −0.232 ± 0.238 | 54% |
| CC +1%, VIX > 20 | 11.0% | 25.6% | 0.88 | 9.2% | 9.2% | −1.9 | −4.3 | −4.3 | −0.195 ± 0.195 | 62% |
| CC +2%, VIX > 20 | 11.4% | 25.0% | 0.90 | 9.8% | 9.8% | −1.6 | −3.8 | −3.4 | −0.132 ± 0.154 | 73% |
| CC +3%, VIX > 20 | 11.8% | 25.1% | 0.91 | 10.3% | 10.3% | −1.5 | −3.2 | −3.0 | −0.084 ± 0.119 | 80% |
| CC ATM, trend | 11.8% | 27.2% | 0.97 | 10.2% | 10.3% | −1.7 | −3.4 | −4.5 | −0.029 ± 0.070 | 59% |
| CC +1%, trend | 12.1% | 27.3% | 0.95 | 10.6% | 10.6% | −1.4 | −2.8 | −3.4 | −0.016 ± 0.046 | 76% |
| CC +2%, trend | 12.3% | 27.3% | 0.94 | 10.9% | 10.9% | −1.4 | −2.4 | −2.9 | −0.006 ± 0.030 | 90% |
| CC +3%, trend | 12.3% | 27.2% | 0.92 | 10.9% | 10.9% | −1.4 | −2.5 | −2.7 | −0.006 ± 0.023 | 96% |
| Wheel ATM | 10.9% | 22.9% | 1.19 | 6.8% | 7.1% | −1.6 | −5.6 | −6.0 | +0.012 ± 0.086 | 67% |
| Wheel 1% OTM | 10.5% | 22.4% | 1.17 | 6.5% | 6.8% | −1.8 | −6.3 | −7.3 | +0.034 ± 0.067 | 78% |
| Wheel 2% OTM | 9.4% | 25.6% | 1.04 | 6.0% | 6.2% | −4.2 | −6.1 | −8.4 | +0.036 ± 0.056 | 87% |
| Put credit spread −2%/1% wide, 2% risk | 4.5% | 8.3% | 1.15 | 2.9% | 3.1% | −10.5 | −9.9 | −13.6 | +0.030R ± 0.020 | 89% |
| PCS, VIX > 20 | 2.6% | 6.5% | 0.91 | 1.7% | 1.8% | −13.3 | −10.9 | −16.4 | +0.043R ± 0.053 (235) | 83% |
| PCS, trend | 4.1% | 4.9% | 1.49 | 2.6% | 2.9% | −10.8 | −10.4 | −14.4 | +0.033R ± 0.017 (683) | 91% |
| PCS, trend + VIX > 20 | 2.3% | 2.8% | 1.51 | 1.5% | 1.5% | −13.3 | −11.6 | −17.2 | +0.066R ± 0.063 (101) | 87% |

Per trade = option P&L ÷ capital tied up that week (strike × 100 for puts, share value for calls, max loss = R for spreads). Wheel per-trade excludes stock moves between assignment and call-away.

## Yearly returns (pre-tax)
| Year | SPY | CSP ATM | CSP −2% | CSP −2% trend | CC +3% trend | Wheel ATM | PCS −2% |
|---|---|---|---|---|---|---|---|
| 2010 | 11.9 | 17.4 | 8.9 | 3.2 | 10.8 | 8.1 | 3.7 |
| 2011 | 2.2 | 3.3 | 8.9 | 2.1 | 1.7 | 5.0 | −2.1 |
| 2012 | 13.9 | 19.3 | 10.2 | 8.6 | 14.8 | 16.6 | 5.8 |
| 2013 | 33.7 | 19.6 | 9.1 | 8.8 | 29.2 | 19.7 | 6.6 |
| 2014 | 15.6 | 9.6 | 5.2 | 4.3 | 14.3 | 12.2 | 0.2 |
| 2015 | 0.0 | 5.2 | 7.4 | 1.1 | 0.4 | 6.2 | 2.6 |
| 2016 | 11.7 | 12.1 | 8.9 | 7.8 | 9.9 | 13.5 | 6.3 |
| 2017 | 21.9 | 16.0 | 5.3 | 5.3 | 18.9 | 17.0 | 4.2 |
| 2018 | −5.6 | −6.6 | −4.3 | 0.3 | −4.7 | −5.8 | −4.6 |
| 2019 | 33.0 | 18.8 | 11.1 | 8.1 | 28.5 | 19.8 | 8.3 |
| 2020 | 18.1 | 9.2 | 6.5 | 1.1 | 13.0 | 5.2 | 6.5 |
| 2021 | 28.6 | 13.8 | 12.3 | 12.9 | 24.2 | 16.9 | 7.4 |
| 2022 | −18.2 | −6.4 | 6.7 | −0.9 | −15.8 | −5.8 | −4.7 |
| 2023 | 26.2 | 17.6 | 11.5 | 8.9 | 24.2 | 18.6 | 8.3 |
| 2024 | 26.8 | 11.8 | 9.2 | 8.8 | 21.2 | 12.9 | 7.4 |
| 2025 | 17.4 | 12.1 | 11.0 | 10.4 | 15.6 | 12.8 | 9.7 |
| 2026 (to Sep) | 11.2 | 11.6 | 11.7 | 9.2 | 9.1 | 12.4 | 10.1 |

## What it means
- **The put side has a real edge; the call side doesn't.** Weekly ATM puts earned +0.195% of collateral a week (the 95% CI excludes zero; the book made money in 15 of 17 years). Weekly calls lost money at every strike (lesson 2 again).
- **The edge can't beat SPY in a cash account.** A fully secured put has roughly half of SPY's upside and most of its downside on crash weeks (worst: week of 21 Feb 2020 −11%, 13 Mar 2020 −8%, 28 Mar 2025 −8%). It wins on risk (Sharpe 1.2–1.6 vs 0.9, drawdown 16–20% vs 32%, 2022 +6.7% for CSP −2% vs SPY −18%) and loses on return.
- **Tax widens the gap.** Every dollar of premium is short-term income; SPY's gain is deferred and long-term. XSP (1256) recovers only ~0.8 pt/yr.
- **Filters cut risk and return together** (lesson 6): VIX > 20 and the 200-day trend roughly halve drawdowns and lose 2–5 pts/yr. The VIX > 20 filter raises per-trade edge (+0.37% vs +0.195%) but trades only 28% of weeks, so it earns less in total (lesson 20).
- **At $74k:** CSP ATM ≈ $144/week average before tax ($7.5k/yr) with a −$8k worst week; CSP −2% ≈ $108/week, 91% winning weeks, −$7k worst week. SPY beat ATM puts in 10 of 17 years, by a lot in the strong years (2013, 2019, 2021, 2024: 13–15 pts).

## Checks
- 851 of 852 weeks settled; 10 missing weeks (7 in early 2010, before SPY weeklies were listed every week).
- No losses beyond defined risk (worst PCS week −100% of R, as designed). No rejected orders (all 852 logger orders filled).
- Not tested: entry on other weekdays (Friday close only); 2008 (QC option data starts 2010) — lesson 7: unproven in a deep bear market; XSP's wider bid/ask (the 1256 column uses SPY prices).
