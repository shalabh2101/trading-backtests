# Earnings drift (PEAD) swing trading — QuantConnect test

Requested 2026-12-20: after every generic swing setup failed, test the earnings-based idea: stocks that keep
drifting after an earnings surprise (post-earnings-announcement drift, PEAD) and analyst estimate revisions.

## Pass bars (fixed before any result was read)
- **Phase 1 (does the drift exist?):** top-decile surprise events must show a positive 60-day return vs SPY after
  20 bps round-trip costs, with a 95% CI above zero, in BOTH halves of the period (2000–12 and 2013–26) and in the
  size bucket that would be traded. A sign flip between halves = no edge.
- **Phase 2 (does it beat SPY for Bucket 2?):** $74k cash account, long only, 20 slots, 60-day hold, 10 bps slippage:
  after-tax CAGR above SPY buy-and-hold after tax (35% short-term vs 21.4% long-term deferred), worst drawdown no
  worse than SPY's, and still ahead in each half and without its best 3 years.
- Prior from the literature (stated up front): Martineau (2022, Critical Finance Review) finds PEAD gone outside
  microcaps since ~2006 and in microcaps since ~2016. Lesson 5: short-term-taxed strategies need ~4–5 pts/yr pre-tax.

## Data
- Earnings dates/times: EODHD Upcoming Earnings in QC (free, from 1998). Report date + before/after-market flag.
- Surprise measures available at entry: EAR (market reaction vs SPY) and SUE (seasonal EPS change from Morningstar,
  only when Morningstar already holds the new quarter).
- **Analyst estimate revisions: not testable on free data.** EODHD carries only the consensus figure for the 7 days
  before a report (a single backfill before Nov 2024, no capture time); ExtractAlpha/Estimize revisions are a paid
  QC dataset. Not tested.

## Phase 1 — event study (`quantconnect/earnings_drift_qc.py`, QC project 41305273)
QC backtest ed0aea43340bb54eb5a154b508f69238 (2000-01 to 2026-09, 31 min). 130,369 earnings events in the top-1,500
stocks (95,802 flagged before-open, 34,567 after-close). Entry at the open after the reaction window; returns are vs
SPY over the same days, after 20 bps round trip. Deciles are set against the trailing 3,000 events (no look-ahead).
Sanity: mean |EAR| 4.6% (before-open) and 7.4% (after-close) vs ~1.5% on a normal day, so the dates line up. The
before-open share looks too high (real split is ~50/50): some after-close reports are probably mislabelled, which
dilutes EAR for them (entry is then at the reaction open, not after it). No look-ahead either way.

**60-day return vs SPY by EAR decile (bp per event / events)** — L = rank 1–500, M = rank 501–1,500

| Era | L worst 10% | L best 10% | M worst 10% | M best 10% |
|---|---|---|---|---|
| 2000–05 | −18 / 554 | +100 / 532 | +300 / 1,250 | +491 / 1,242 |
| 2006–12 | +34 / 1,083 | +106 / 1,108 | +110 / 1,986 | +155 / 1,968 |
| 2013–19 | −94 / 1,333 | +46 / 1,353 | −101 / 2,695 | −58 / 2,702 |
| 2020–26 | +57 / 1,244 | +99 / 1,238 | −204 / 2,749 | −19 / 2,793 |
| All | −6 / 4,214 | **+84 / 4,231** | −27 / 8,680 | **+81 / 8,705** |

- Deciles 2–9 are flat: no monotonic drift. Best-minus-worst spread ≈ 0.9% per 60 days (L), 1.1% (M).
- By horizon (L best decile): +0.19% at 5 days, +0.47% at 20, +0.55% at 40, +0.84% at 60.
- **Year-level test of the best decile (60 days, 27 years):** L +0.80% ± 1.30 (2000–12 +0.79, 2013–26 +0.81;
  without the best 3 years +0.07%). M +1.21% ± 1.61 (2000–12 **+2.97**, 2013–26 **−0.42**: sign flip; without best
  3 years +0.09%). 2020 alone: +12.3% (L), +13.1% (M); 2021: −8.2%, −7.8%.
- SUE (Morningstar seasonal EPS surprise, available point-in-time for only 15% of events): L quintiles −0.40 / −0.20
  / +1.13 / −0.69 / +0.83%: not monotonic, no signal on its own.
- EAR best 10% AND SUE best 20% (pre-planned combo, few events): L 2013–26 +5.3% on 92 events, M +1.4% on 193;
  pre-2013 +0.8% on 109. Thin samples; checked in the portfolio run D rather than trusted here.

**Phase 1 verdict: fails its pre-set bar.** The best-surprise decile beats SPY by under 1% per 60 days, the CI
includes zero, mid caps flip sign after 2012, and without the best 3 years (mostly 2020) the drift is ~0. This matches
Martineau (2022): PEAD outside microcaps is gone. Analyst revisions untested (no free point-in-time data).

## Phase 2 — portfolio (`quantconnect/earnings_drift_portfolio_qc.py`, QC project 41306784)
$74k, 2000-01 to 2026-09, buy the top-10% EAR events (highest first) at the next open, 1/20 of equity each, sell after
60 trading days, 10 bps slippage each way, no margin. After-tax: 35% on each year's net realized gain with loss
carry-forward (`analysis/earnings_drift_aftertax.py`); SPY 21.4% on dividends yearly, range = hold vs sell at the end.

| Run | CAGR pre-tax | After tax | Max DD | Trades | Mean trade (95% CI) |
|---|---|---|---|---|---|
| **A** top 10% surprises (backtest 142706928c…) | **12.8%** | **~8.7%** | **45.0%** | 2,102 | +3.67% ± 0.92 (59% win) |
| **R** control: middle 10% (no signal), same mechanics (989efdd5…) | 7.1% | ~4.7% | 52.9% | 2,093 | +2.17% ± 0.64 (57% win) |
| SPY buy-and-hold | 8.2% | 7.0–7.8% | ~55% | — | — |
| **BD** SPY core + trades only when EAR top 10% AND SUE top 20%, idle cash in SPY (8abb1694…) | 9.85% | ~6.8–8.0% | 50.7% | 455 | +5.14% ± 2.39 (61% win) |

Slots were always full in A and R (80 trades a year; 11,671 signals skipped for lack of a slot). BD trades rarely
(~20 a year from 2004; SUE needs 2 years of EPS history, so 2000–03 is pure SPY).

**Run BD (SPY core + combined surprise):** 2000–12 1.9% vs SPY 1.6%; 2013–26 17.9% vs SPY 14.9% pre-tax, but ~11.9%
after tax if every realized gain is taxed at 35% (the SPY parking is rebalanced every few weeks, so most of its sells
are short-term). After-tax range for the full period 6.8% (all at 35%) to 8.0% (all at 21.4%) vs SPY 7.0–7.8%: a tie at
best. The lead is 2020 (+43% vs +16%) and 2026 (+31% vs +12%); without the best 3 years 9.9% vs SPY 10.3% pre-tax.
Per trade +5.1% ± 2.4% raw over 60 days (not vs SPY). Fails the bar: loses without its best 3 years, no after-tax edge.

**Splits (pre-tax / after tax vs SPY pre-tax):**
- 2000–12: A 10.7% / 7.5% vs SPY 1.6%. 2013–26: A 14.8% / **9.9%** vs SPY **14.9%** (≈14.2% after tax).
  The whole lead over SPY comes from the first half: **sign flip in the second half = fails the bar.**
- Without the 3 best years vs SPY (2001, 2003, 2009): A 8.6% pre-tax / 4.9% after tax vs SPY 7.8%.
- In dollars at $74k, 2013–26: about −$3,000 a year after tax vs holding SPY.
- Signal vs control (A − R by year): +6.6 pts/yr ± 5.9, similar in both halves (+7.0 / +6.2). So big positive
  reactions do beat random earnings trades. The problem is the base: 20 equal-weighted mid caps held 60 days earn
  less than SPY since 2013, and the signal only lifts that back to about SPY before tax.

Yearly (A pre-tax / SPY): 2000 −19/−8, 2001 +39/−13, 2002 −5/−21, 2003 +63/+24, 2004 +6/+13, 2005 +10/+5,
2006 +4/+14, 2007 +12/+7, 2008 −20/−38, 2009 +53/+28, 2010 +21/+14, 2011 −10/+3, 2012 +18/+16, 2013 +41/+31,
2014 +6/+16, 2015 +4/+1, 2016 +19/+12, 2017 +19/+21, 2018 +7/−6, 2019 +22/+33, 2020 +36/+16, 2021 +27/+28,
2022 −28/−17, 2023 +25/+26, 2024 +4/+28, 2025 +14/+16, 2026 (to Sep) +27/+12.

## Exit rules instead of a fixed 60 days (sam's request, 2026-12-20)
Same buy signal as run A (top-10% EAR, 20 slots, $74k). `EXIT` switch in `quantconnect/earnings_drift_portfolio_qc.py`.
After tax: 35% on short-term, 21.4% on gains held over a year, with carry-forward (`analysis/earnings_drift_aftertax_lt.py`).
Open positions at the end are not taxed, which flatters the long-hold exits slightly.

| Exit | CAGR pre-tax | After tax | Max DD | Trades | Mean trade (95% CI) | Median hold | 2013–26 pre / after tax (SPY 14.9 / ~14.2) |
|---|---|---|---|---|---|---|---|
| 60 days (run A) | 12.8% | 8.7% | 45.0% | 2,102 | +3.7% ± 0.9 | 60 tdays | 14.8% / 9.9% |
| 15% trailing stop, no time limit | 11.1% | 8.9% | 43.3% | 1,457 | +5.1% ± 1.7 | 65 days | 10.0% / 7.5% |
| 25% trailing stop, no time limit | 10.5% | 9.0% | 49.3% | 582 | +17.3% ± 7.5 | 133 days | 13.4% / 11.3% |
| −10% stop → breakeven at +10% → trail 15% | 11.5% | 9.3% | **36.5%** | 1,713 | +4.7% ± 1.5 (38% win) | 48 days | 12.8% / 9.8% |
| −10% stop, else 60 days (a2d97ae7…) | 11.1% | 7.7% | 45.7% | 2,841 | +2.5% ± 0.8 (45% win) | 85 days | 11.3% / 7.7% |
| SPY | 8.2% | 7.0–7.8% | ~55% | | | | |

- Trailing stops do what they promise: most taxable gains become long-term (the losers are cut short-term), so the
  after-tax gap to pre-tax shrinks from 4 pts to 1.5–2 pts, and the breakeven version cuts the worst drawdown to 36.5%.
- But none fixes the real problem: **every exit trails SPY in 2013–26** (by 2.9–7.4 pts after tax), and without the best
  3 years each one trails SPY (TRAIL25 5.6% vs 7.8% after tax; breakeven 8.6% vs 11.2%). The full-period lead is still
  2000–12 small/mid-cap strength, not the exit.
- The plain 10% stop is the worst after tax (7.7%, all gains short-term) and changes nothing on drawdown (45.7%): it cuts
  winners that dip before they drift, so trades rise in number but fall in quality.
- Report of every variant tried: the five exits above, nothing else. No exit is promoted.

## Verdict: Failed for Bucket 2
- The earnings reaction is a real relative signal (it beats random earnings trades by ~6 pts/yr), but in a long-only
  cash account it only beat SPY in 2000–12, when equal-weighted small and mid caps beat the S&P anyway. Since 2013 it
  ties SPY before tax and trails by ~4 pts a year after tax, with a −28% 2022.
- Fails the pre-set bars: Phase 1 CI includes zero; Phase 2 flips sign in the second half and loses without its
  best 3 years. Analyst revisions could not be tested on free data.
- Not worth more variants: the gap since 2013 (~4 pts after tax) is bigger than anything a filter has added in this
  lab (lesson: don't add a filter whose gain is smaller than its own CI).
