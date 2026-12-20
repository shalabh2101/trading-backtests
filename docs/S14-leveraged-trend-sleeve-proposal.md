# S14 proposal: 3x S&P 500 trend sleeve (for the Coach project's quarterly review)

**Status:** DRAFT, paper trial only. Not a proven edge: a strong pre-tax result over 75 years, a thin after-tax one, and the rule lost to SPY when it had to be picked in advance (walk-forward). Sam decides. Evidence: `results/tqqq-200dma.md`, `results/lev-timing-study.md`, lessons 30–31.

## Rules
1. Bucket 2 holds 70% SPY and a 30% sleeve. Rebalance to 70/30 on the first trading day of each year.
2. After each daily close, check the S&P 500 index:
   - **IN** if it closed above its 200-day simple average **and** its 20-day realized volatility (annualized standard deviation of daily log returns) is below 20%.
   - **OUT** otherwise.
3. The next trading day, near the close: if IN, hold the whole sleeve in UPRO (3x S&P 500); if OUT, hold it in a T-bill/money-market fund (e.g. SGOV).
4. No stops, no discretion, no other leverage, no Nasdaq (TQQQ fell 88% even with the filter).
5. Signal today (18 Dec 2026): OUT (S&P 1.1% below its 200-day, 20-day volatility 29%).

## Evidence (S&P 500 daily, calibrated synthetic UPRO, next-day execution, NJ tax)
- Whole account at 70/30, from 1971: 12.8%/yr pre-tax vs SPY 11.0%; after tax 11.0% (35% short-term) to 11.5% (if harvested losses cover the short-term premium) vs 10.5%. Worst drawdown 45% vs 55%.
- From 2010: 12.7–13.0% after tax vs 12.1%; drawdown 36% vs 34%.
- Sleeve alone, 1951–2026: 17.5%/yr vs 11.2%; after tax 13.3% vs 10.8%; drawdown 47% (44–61% across 16 implementation versions).
- About 6 switches a year, many lasting 1–3 days; 45% of in-market spells win, and the top 10 spells make ~73% of the profit.
- **Against it:** a walk-forward pick among 80 rules lost to SPY after tax from 1971 (9.4–9.9% vs 10.5%). From 2000, implementation details alone move the result 3–5 pts/yr. Edge after tax ≈ +0.5–1 pt/yr on the account ≈ **$400–800 a year on $74k**.

## Worst case at $74k (30% sleeve = $22k)
- Sleeve: worst modeled drawdown 47–61% ≈ **−$10k to −$13.5k**; a crash out of a calm uptrend (Feb 2020) took the sleeve down 35% in weeks. A one-day −20% crash while IN would cost UPRO ~60% (≈ −$13k) in a day; 1987 was avoided only because the rule had already turned OUT.
- Whole account: worst modeled drawdown 45% (≈ −$33k), worst year −26%.

## Conflicts to check against the rulebook
- Leveraged ETFs and a daily signal: a new instrument and a new routine for Bucket 2.
- Taxes: nearly all sleeve gains short-term (35%). Uses up harvested losses that could offset other gains.
- Wash sales: re-entering UPRO within 30 days of a loss sale defers the loss (not modeled).
- Rule 4 of lesson 19 applies: right-tail strategy, no drawdown stop measured from the peak.

## Paper-trial suggestion
Run the daily signal as a paper log for 12 months (or until at least 6 IN/OUT switches), recording the signal, the hypothetical UPRO/T-bill fill and the after-tax P&L against plain SPY. Decide at the quarterly review after that; no real money before.
