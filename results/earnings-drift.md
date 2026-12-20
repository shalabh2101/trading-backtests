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

## Phase 2 — portfolio (`quantconnect/earnings_drift_portfolio_qc.py`)
_pending_
