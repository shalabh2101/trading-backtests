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
_pending_

## Phase 2 — portfolio (`quantconnect/earnings_drift_portfolio_qc.py`)
_pending_
