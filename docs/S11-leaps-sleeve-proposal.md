# Proposal: S11 — SPY LEAPs sleeve (1.5x long calls, rolled yearly)

*Draft 2026-12-12 for Sam's approval. Not in the rulebook until approved in chat (layer S), and it needs a hard-limit exception (layer H) that belongs to the January 2027 quarterly review. Evidence: `results/leaps-sleeve.md`, lesson 17 in `LEARNINGS.md`.*

## What it is, in one paragraph
Hold SPY through deep in-the-money calls about 18 months from expiry, sized so the sleeve moves about 1.5x as much as SPY. Spare cash sits in T-bills. Once a year, after the calls have been held 367 days, sell them and buy new ones re-sized to 1.5x. Nothing else happens in between. It is **leverage on the market, not an edge**: it earns more than SPY only while SPY beats the cost of the leverage, and it loses more in every crash.

**Who pays:** nobody; this is the equity risk premium, taken with more exposure. Expect roughly +1 to +3 pts/yr for the sleeve over SPY in normal markets at today's rates (2010–26 gave +3.9 pts at 1.5x, with near-zero rates for much of it).

## Evidence (real SPY option prices 2010–2026 unless noted)

| | 1x | **1.5x** | 2x | 2x + brake | SPY |
|---|---|---|---|---|---|
| Return/yr, pre-tax | 12.0% | **18.1%** | 22.4% | 17.8% | 14.2% |
| Max drawdown (weekly closes) | 29% | **39%** | 50% | 48% | 32% |
| 2022 | — | **−33%** | −43% | −43% | −17% |
| 2008 (model, median start) | — | **≈ −42% (yr), −55% peak-to-trough** | −54% / −69% | −32% / −47% | −37% / −55% |

All rolls in the 1.5x run were held 367–368 days, so every gain was long-term.

## Rules

| ID | Rule | Why |
|---|---|---|
| S11-01 | **Instrument:** SPY calls only. No other underlying, no XSP/SPX (SPX's 60/40 tax, ~26.8%, is worse than the 21.4% long-term rate this strategy earns), no QQQ (a sector bet, not an improvement). | Tested on SPY only. |
| S11-02 | **Strike and expiry at entry:** the expiry closest to 540 days out, and at least 500 days. Strike = the call whose delta is closest to 0.80. | Slow time decay; 500+ days lets the calls be held past a year and still have 120+ days left. |
| S11-03 | **Size:** contracts = 1.5 × sleeve value ÷ (delta × SPY price × 100), rounded **down**. Premium may use at most 97% of the sleeve's cash. Spare cash goes into T-bills or SHY. | 1.5x had the same return per unit of risk as 2x with a 39% instead of 50% drawdown. Rounding down never exceeds the target. |
| S11-04 | **Roll:** on the first trading day the calls have been held ≥ 367 days (or if they ever reach 120 days left): sell them, then buy new calls per S11-02 and S11-03, re-sized to the sleeve's value that day. | Long-term tax; yearly re-sizing takes profits after rises and rebuilds after falls. |
| S11-05 | **Nothing between rolls:** no selling after drops, no adding after rises, no short calls against the calls (no PMCC, no covered calls), no trend brake. | Every in-between action tested made it worse (crash brake: 15 whipsaws, worse than plain 1.5x); short calls on SPY lose (lesson 2) and cap the years that pay for the crashes. |
| S11-06 | **Orders:** limit orders only, starting at the bid/ask midpoint, stepping toward the ask in small increments over the session; never market orders. Trade 10:00–15:00 ET. Sell the old calls before buying the new ones. | Deep ITM LEAPs have wide spreads; the open and close are the widest. |
| S11-07 | **Sleeve size:** set once a year at the roll, as a fixed $ amount approved by Sam. Never topped up between rolls. Year 1 = **one contract**; full size only from the second roll, and only if S11-05 was followed all year. | Half-size first year; living through the swings before committing more. |
| S11-08 | **Exit only on a rule break, never on a loss:** close the sleeve only if (a) the money is needed within 3 years, (b) Sam's income or situation changes, or (c) SPY LEAPs become impractical to trade. A drawdown alone is never a reason. | Selling after a crash locks in the loss and misses the rebound the strategy depends on. |
| S11-09 | **Written worst case before entry (G-01):** the journal row states the premium paid, the expected loss in a 2022-type year (≈ −35% of the sleeve) and a 2008-type crash (≈ −55%, possibly more), and Sam's sentence: "I accept seeing $X and will not sell." | Pre-commitment is the only defence against selling at the bottom. |
| S11-10 | **Review cadence:** looked at only at the roll and the quarterly review. The daily board shows it as one line with days-to-roll; no alerts on price moves. | Leverage doubles the daily noise; watching it is the habit Sam wants to break. |

## Conflicts with the current rulebook (v1.13) — decisions for Sam

| Rule | Conflict | Proposed resolution |
|---|---|---|
| **H-07** max loss per trade $1,480 (2% of the $74,000 bucket) | One SPY LEAP contract costs ~$14,000, and the premium is the max loss. | An explicit H-07 carve-out for S11, decided at the **January 2027 quarterly review** (hard limits only change there). The carve-out is the S11-07 dollar cap, not the 2% rule. |
| **G-12** SMALL-LIVE = 1 contract and ≤ $1,000 | A single contract is ~14x the $ limit. | S11-07's one-contract first year *is* the small-live stage; the $1,000 test can't apply to a $14k instrument. Needs Sam's explicit exception. |
| **H-08 / bucket mixing** | It behaves like a long-term holding but sits in Bucket 2. | Keep it in Bucket 2 with its own tag and S11-08 exit. Never moved to Bucket 1 after a loss (H-08 stands). |
| **G-16 / G-17** (IV gate, events) | — | Not applicable: no options are sold. |
| **"Adds new strategies before mastering current ones"** | S10 (PMCC) is still paper; trading P&L since Sep is −$6,016 vs T-bills +$744. | A strong reason to wait for the January review instead of starting now. |

## Sizing at today's prices (12 Dec 2026, model estimate)
SPY $705, VIX 23. An ~80-delta call ~540 days out: strike ≈ $605, price ≈ $141/share ≈ **$14,000 per contract**, controlling ≈ **$56,000** of SPY.

| Sleeve | Contracts at 1.5x | Premium | In T-bills | Actual exposure |
|---|---|---|---|---|
| $37,000 (year-1 start) | 1 | ≈ $14,000 | ≈ $23,000 | ≈ 1.5x |
| $74,000 (whole trading bucket) | 2 | ≈ $28,000 | ≈ $46,000 | ≈ 1.5x |
| $20,000 | 0 (1.5x needs 0.53 of a contract) | — | — | Too small for SPY LEAPs; one contract would be ≈ 2.8x |

**Minimum sleeve for 1.5x with SPY LEAPs ≈ $37,000.** Smaller sleeves would need XSP (worse tax, thin LEAP liquidity) and aren't covered by this test.

## Timing the entry
There is no tested timing rule; every timing filter tried (brake, VIX filter, trend switch) cost return or did nothing. Enter on a **fixed date** after approval — the first trading day after the January review — at 10:00–15:00 ET with S11-06 limit orders. Don't wait for a dip. A high VIX makes the calls only slightly dearer: at VIX 23 vs 15 the time value differs by about 1% of SPY over 18 months.

## Automation
- **Daily (existing position check):** one line: contracts, value, exposure multiple, days held, days to roll. No price alerts.
- **Day 360:** a roll-prep alert with the candidate expiry, strike, contract count and limit price.
- **Day 367:** a pre-filled order draft (sell old, buy new). Sam approves each order (no auto-execution).
- **Journal:** each roll logged with strike, expiry, premium, exposure, holding dates and the S11-09 worst-case sentence.
- **Code:** `quantconnect/leaps_sleeve_qc.py` has the selection and sizing logic (delta solved from the quote).
