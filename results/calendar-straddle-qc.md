# Chirag Jain "3 put calendars + long straddle" — SPY port, QuantConnect (2026-12-18)

Source: TradeWise / The Future University podcast, "How This Maths Professor Profits When Nifty Falls 1,000 Points"
(youtu.be/5SJx3QuwEZQ). Hindi audio; the English auto-captions are fragments, so the rules were rebuilt from his
worked examples (Feb 2025 at Nifty 24,878; Apr 2025 at ~23,500; Oct 2025 at ~22,800). Claims: ₹61,000 (≈15%) on one
move, "80% accuracy", "no-loss concept", ~₹1 lakh capital per calendar.

## Rules as tested (fixed before the run)
- Friday close. K = strike nearest spot. Long legs on the standard monthly ~50 DTE (35–70): **buy 1 call + 4 puts at K**
  (1C+1P = long straddle; 3P = long legs of three put calendars).
- **Sell 3 puts on next week's expiry** at ATM +1.2%, ATM, ATM −1.2% (his ±300 Nifty points). Settle at intrinsic each
  Friday, sell 3 new ones.
- Close everything when the long legs are ≤ 9 DTE, open a new cycle the same day.
- Fills: buy at ask, sell at bid; $0.67/contract/side. Capital per unit = long debit + diagonal collateral
  (Σ max(0, short strike − K) × 100).

Variants (all reported): **A** base, shorts re-centred weekly, close and restart if spot moves > 3% from K;
**B** fixed short strikes K+1.2%/K/K−1.2%, no adjustment; **C** A + 15% profit target; **D** leg test: straddle alone;
**E** leg test: three put calendars alone; **F** A with ~80 DTE long legs.

Code: `quantconnect/calendar_straddle_qc.py` (QC project 41238094). In-algorithm simulation on QC's end-of-day SPY
option quotes, no orders; only aggregates logged.

## Run 1 (backtest df1f542e…, all-in each cycle as the guest does)
Bug found after the run: QC dates pre-2015 SPY monthlies on Saturdays, so no cycle opened before 2014. The per-cycle
numbers below therefore cover 2014–Sep 2026.

| Variant | Cycles | Mean R ± 95% CI | Win % | 1st half / 2nd half | Account (all-in) |
|---|---|---|---|---|---|
| A base | 88 | −0.080 ± 0.092 | 28% | −0.114 / −0.046 | wiped out by 2021 |
| B fixed strikes | 7 | −0.288 ± 0.287 | 0% | −0.173 / −0.374 | wiped out in 2015 |
| C + 15% target | 100 | −0.067 ± 0.077 | 31% | −0.097 / −0.037 | wiped out by 2021 |
| D straddle alone | 101 | −0.077 ± 0.115 | 37% | −0.100 / −0.055 | −77%/yr |
| E calendars alone | 42 | −0.100 ± 0.127 | 31% | −0.162 / −0.038 | ruined 2018 |
| F ~80 DTE longs | 75 | −0.079 ± 0.079 | 28% | −0.110 / −0.048 | ruined 2021 |

SPY same window (2010-06 → 2026-09): 14.8%/yr, ≈ 13.4% after long-term tax, max drawdown 31.8%.

Sanity checks:
- Every variant had one cycle lose slightly more than its capital (worst −1.44R, A, Apr–May 2021): re-centring the weekly
  shorts after a rally opens put diagonals wider than the collateral reserved at entry (115 such weeks in A). The defined
  risk in the video is only defined if the shorts stay at or below the long strike.
- Synthetic quotes (strike left the filtered chain): 1–14 per variant; no chain missing on any Friday.
- Win rate 28–37% against ~50%+ needed; the "80% accuracy" claim does not survive.

## Run 2 (backtest e76ed04a…): Saturday-monthly fix, 25% of equity per cycle
2010-06 → 2026-09. SPY 14.8%/yr (after LT tax 13.4%), max drawdown 31.8%.

| Variant | Cycles | Mean R ± 95% CI | Win % | Halves | CAGR (25%/cycle) | After tax | Max DD |
|---|---|---|---|---|---|---|---|
| A base | 229 | −0.065 ± 0.054 | 31% | −0.092 / −0.039 | −27.1% | −26.1% | 99.5% |
| B fixed strikes | 14 | (bug, see below) | | −0.148 first half | ruined Aug 2011 | | |
| C + 15% target | 269 | −0.044 ± 0.044 | 36% | −0.064 / −0.024 | −22.6% | −21.7% | 98.5% |
| D straddle alone | 156 | −0.115 ± 0.084 | 32% | −0.216 / −0.015 | −30.4% | −29.3% | 99.7% |
| E calendars alone | 229 | −0.071 ± 0.072 | 32% | −0.091 / −0.052 | −32.9% | −31.8% | 99.9% |
| F ~80 DTE longs | 199 | −0.061 ± 0.045 | 33% | −0.073 / −0.049 | −20.5% | −19.7% | 97.7% |

Year by year (A, 25% of equity per cycle): 10 −3%, 11 −41%, 12 −17%, 13 −43%, 14 −20%, 15 −53%, 16 −23%, 17 −40%,
**18 +55%**, 19 −58%, **20 +25%**, 21 −59%, **22 +11%**, 23 −34%, 24 −23%, 25 −17%, 26 −19%. Every variant made money only
in 2018, 2020 and 2022 (volatility shocks / bear years) and lost in every calm year. Without its best 3 years A is −34%/yr.

Bug in B: one cycle (Jul–Aug 2011) shows −675R, impossible for this structure — a bad quote or settlement in the
Aug 2011 crash with fixed (far in-the-money) strikes. B is excluded; its first-half mean before the bug was −0.148R.

## Regime reading
The structure is net long volatility: it pays in sudden selloffs (2018 Volmageddon/Q4, 2020 Covid, 2022 bear market)
and bleeds every other year. That is a tail hedge with a large negative carry, not an income stream. Lessons 24–25
found no entry-time filter (VIX level, IV rank, trend, term structure) that predicts these years out of sample.

## Verdict
**Failed.** No variant has a positive per-cycle expectancy; both legs lose on their own (lesson 22: if no leg is
positive, the combination can't be), and every half-period is negative. Lesson 28.
