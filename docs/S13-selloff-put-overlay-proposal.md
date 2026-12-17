# S13 proposal: selloff put-spread overlay (for the Coach project's quarterly review)

**Status:** passed the research bar narrowly on a fixed-rule backtest (results/selloff-put-overlay-qc.md). Recommended next step: a paper trial, not live money. Sam decides.

## Rules
1. Bucket 2 holds 90% SPY and 10% cash (cash in a money-market fund). Rebalance to 90/10 on the first trading day of each year.
2. Every Friday at about 3:30 pm ET (Thursday in holiday weeks): if SPY is more than 2% below last Friday's 3:30 pm price, open one trade.
3. Trade: sell an XSP put spread expiring next Friday, short strike nearest 1% below XSP, long strike nearest 3% below. Credit only. If the credit is below 5% of the width, skip.
4. Size: number of spreads = (10% of the account) ÷ (width − credit) × 100, and never more than the free cash.
5. No stops, no early exit: hold to expiry (European, cash-settled, no assignment risk).
6. No other triggers, strikes or sizes. If a loss empties the cash reserve, no trades until the January rebalance.

## Evidence (2012–2026, real SPX prices, 10x scale)
- 17.5%/yr vs SPY 15.0%; max drawdown 31.5% vs 31.1%; after tax ≈ 14.8% vs 13.3% (1256 treatment).
- 64 trades, +0.114R ± 0.099, 84% winners; 2012–17 +0.23R, 2018–26 +0.08R.
- Half of all profit came in 2020. Without the best 3 years it adds about 1 pt/yr.

## Worst case at $74k
- One trade: lose the whole 10% reserve, about **$7,400**, in a week when SPY is also falling (SPY's 90% sleeve might lose another 5–10%, ~$3,300–6,700).
- Worst year in the test: about −27% to −28% (2018, 2022) vs SPY −11% / −19%: roughly **$20k** on $74k, versus $8–14k for plain SPY.
- 2008 untested; a long grinding bear market is the main risk (each new 2% drop triggers another trade until the reserve is gone, then it stops).

## Conflicts to check against the rulebook
- Bucket 2 is the options-income account; this turns it into a 90% SPY account with a small options overlay. That changes Bucket 2's purpose.
- Needs XSP (index options) approval on Robinhood; spreads only, no naked options. Cash account: the spread's max loss must be covered by cash (rule 4 does this).
- Taxes: XSP is Section 1256 (60/40); SPY sleeve gains stay long-term if rebalances are small.

## Paper-trial suggestion
Log every Friday's check and hypothetical trade for at least 6 months (or 10 triggers), comparing fills against the backtest's bid/ask assumption, before any real trade.
