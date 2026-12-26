# S12 · Momentum Sleeve — rulebook proposal (draft 2026-12-14)

**Status: PROPOSAL.** Sam approves it in chat (planned: January 2027 quarterly review); then it goes into claude/rulebook.md. Until then the monthly task runs in **paper mode** only.

**Evidence update 2026-12-25 (`results/spmo-vs-s12.md`, lesson 47): Claude no longer recommends funding this.** The numbers below used the 500 largest companies. On S&P 500 members (S12-01), this version made about 10.3% a year after tax since Nov 2015, vs 11.7% for SPY and 14.6% for the SPMO fund. It fell about 50% from its June 2026 high to 20 Nov (estimated from free prices). The rules below are unchanged.

Evidence: results/momentum-qc.md and LEARNINGS.md lesson 19. **Out-of-sample 1999–2005 (dot-com):** 16.3%/yr vs SPY 1.9%, all of it from 1999 (+196%); 2000–05 tied SPY (≈ −1%/yr) with a 55% drawdown. Plan for drawdowns of 55%, not 41%. QuantConnect, survivorship-free, 2005–2026, run B (market filter on new buys): **16.4%/yr vs SPY 11.0%**, after tax roughly 13.5–14% vs 9.4–10.4%; 2008 −14%; max drawdown 41% (2021–23); Sharpe 0.90 vs 0.73. Passed the rebalance-day test. **Not proven:** the profit comes from a handful of giant winners; without its best three years it trails SPY by about 1 pt/yr.

Live signal: `live/momentum_signal.py` (same logic as `quantconnect/momentum_qc.py`). Checked against QuantConnect's own trades for Jun–Oct 2026: the same stocks held 71 of 75 times (14–15 of 15 each month; August exact). The remaining differences come from index-membership timing (e.g. MRVL and ECHO joining the S&P 500 in June 2026), not from the logic.

## Rules

| ID | Rule | Why |
|---|---|---|
| S12-01 | **Universe:** current S&P 500 members (refreshed each run). **When:** the first NYSE trading day of each month. | Same as the backtest. |
| S12-02 | **Score** = average of the 1-, 3-, 6- and 12-month returns (21/63/126/252 trading days, dividend-adjusted closes through the previous close, G-19). Stocks without 12 months of history are skipped. | The backtested ranking. |
| S12-03 | **Sell (day 1):** any holding ranked below 30, or no longer in the S&P 500. No other exit: no stops, no trimming, no selling winners. | Cutting the right tail removes the edge (lesson 19, lesson 14). |
| S12-04 | **Market filter (new buys only):** buy only if SPY's last close is above its 200-day average AND at most 50% of the S&P 500 is below its own 50-day average. If the filter fails: sell as normal, buy nothing, hold cash. | Cut 2008 from −52% to −14% for about 1 pt/yr (run B). |
| S12-05 | **Buy (day 2):** the highest-ranked stocks not held, until 15 are held; each = 1/15 of the sleeve's current value, limit order near the ask. Buying the day after selling keeps the cash account on settled funds. | Same order of operations as the backtest (no rejected orders). |
| S12-06 | **Size:** sleeve **$15,000** of Bucket 2 (about $1,000 per stock) for at least 12 months. Each position's max loss is its full value (no stop), ≤ $1,480 (H-07). The sleeve's planning worst case is **−55%** (dot-com test), about **$8,250 (11% of the bucket)**. Size changes only at a quarterly review, judged on rule-following and G-15 (sleeve vs SPY and T-bills on the same money), never on recent profit. | Keeps a 2008-style or 2021–23-style drop survivable inside the bucket. |
| S12-07 | **Stop the trial and review if:** the sleeve is worth **less than 55% of the money put into it** (a 45% loss of capital), a rule is broken twice, or the Bucket 2 −20% kill switch fires. *(Changed 2026-12-14 from "45% below its high": the 1999–2005 test fell 55% from its March 2000 peak, which would have fired that rule near the bottom while the account was still 34% above its start.)* | A pre-written exit for the strategy itself, measured from what you invested, not from the peak. |
| S12-08 | **Signal and logging:** a scheduled task produces the month's list (sells, buys, filter status, top 30) as one 📡 Signals row and creates DRAFT Trade Journal rows for each buy before Sam orders (G-01: thesis = "S12 rank N", exit = "S12-03 rank > 30 or leaves the index", max risk = position value). **Sam places every order (H-03).** | Human in the loop; the log exists before the order. |
| S12-09 | **Paper first:** the task runs in paper mode (model portfolio, $15,000, priced at the last close) until Sam approves S12. Going live is one decision: approve this proposal and name the Robinhood account. | Builds a forward record and tests the plumbing before real money. |

## Interaction with existing rules (decisions Sam must make)

| Rule | Conflict | Proposed handling |
|---|---|---|
| G-10 (max 3 new setups per day) | The first month buys 15 stocks; later months average ~3. | **Decided by Sam 2026-12-14: S12 is exempt from G-10.** The whole rebalance is placed as the rules say. |
| G-12 (first 10 trades at half size) | 15 positions open at once, so "trade 1–10" isn't meaningful. | S12-06's $15k sleeve *is* the reduced size (the full-size limit would be 15 × $1,480 ≈ $22k). Review after 12 months instead of 10 trades. |
| G-20 (3 consecutive losers → pause) | 57% of momentum trades lose; streaks of 3 are normal and expected. | **Decided by Sam 2026-12-14: S12 is exempt from G-20.** Judged as a sleeve monthly (S12-07, G-15), not per trade. |
| G-09 (tax check before a sale) | Sells are mechanical. | The signal shows each sell's holding period (short- vs long-term) for information; it does not change the sell. |
| G-08 (AI/semis concentration, review item) | Momentum concentrates in whatever is leading. A test run on Oct 2026 data held 13 semiconductor and hardware names out of 15, on top of Sam's existing AI/semis exposure. | Accept it inside S12 (diversifying it would change the strategy), but count it in the quarterly G-08 review. |
| H-06 (buckets) | None: Bucket 2 money only. | Gains stay in Bucket 2 unless moved under H-06(b). |
| Strategy tag | Signals/Journal have no "S12" option yet. | Use "Candidate rule" in Signals until approved; add S12 to both databases on approval. |

## Open decisions for the January review
1. Approve S12 (or not).
2. Account: which Robinhood account holds the sleeve (a separate account makes holdings unambiguous).
3. ~~G-10 handling~~ decided 2026-12-14: exempt (G-20 too).
4. Taxable vs Roth: Roth keeps the full edge but is Bucket 1 / advisor territory (H-06, S7-01). Default: taxable Bucket 2.

## Signal check 2026-12-14 (not a rebalance day)
Run on closes through 2026-12-11: **market filter FAILS** (SPY $705.29 vs 200-day average $733.15; 58% of the S&P 500 below its 50-day average). Under S12-04 nothing would be bought today. Top of the ranking: MRNA, PANW, BIIB, FTNT, CRL, REGN, BDX, MU, PTC, HAS, AMGN, CBOE, CRWD, TGT, LH: leadership has rotated from semis to healthcare and cybersecurity.
