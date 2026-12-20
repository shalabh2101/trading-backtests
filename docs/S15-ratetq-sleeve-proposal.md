# S15 proposal: RateTQ sleeve, TQQQ with a fed funds futures gate (for the Coach project's quarterly review)

**Status:** DRAFT, paper trial only. Sam chose to write it up (20 Dec 2026). It is not a proven edge. It reproduces exactly and beats SPY by a wide margin after tax in 2003–25, but the rules were designed on that same history, its lead over plain TQQQ comes from 4 crash years, and whether it survives a dot-com crash depends on one setting. Evidence: `results/ratetq.md`, lesson 35, code `analysis/ratetq/` (repo shalabh2101/trading-backtests). Source: Reddit r/TQQQ "RateTQ" post, Dec 2026.

## Rules
1. Bucket 2 holds SPY plus a **10% sleeve** ($7.4k at $74k; 20% at most). Rebalance to target on the first trading day of each year.
2. **Rate gate**, after each close. Spread = (100 − settle of the fed funds future 9 months ahead) − (100 − settle of the current-month contract), in points. Example for 18 Dec 2026: Sep 27 95.285 → 4.715%, Dec 26 95.935 → 4.065%, spread +0.65.
   - 5 trading days in a row at **≥ +0.50** → new buys BLOCKED.
   - 5 trading days in a row at **≤ +0.25** → new buys ALLOWED.
   - Otherwise keep the previous setting. A missing quote resets both counts.
3. **Sell** the sleeve's TQQQ at the next open if any of these is true at the close:
   - buys are BLOCKED and QQQ's 10-day simple average is below its 20-day;
   - QQQ fell 4% or more today;
   - QQQ fell by at least 3 × the sample standard deviation of its previous 63 daily returns (today excluded).
4. **Buy** TQQQ with the whole sleeve at the next open only if all of these are true: buys ALLOWED, QQQ 10-day > 20-day, no 3-sd drop today, QQQ 5-day return > −3.5%.
5. When out, the sleeve sits in SGOV. Signals use QQQ's split-adjusted closes. No discretion, no stops, no partial positions.
6. **Signal today (18 Dec 2026): OUT.** The spread was ≥ +0.50 on all 5 of the last trading days (0.61, 0.56, 0.58, 0.62, 0.65), so buys are blocked, and QQQ's 10-day average (644.0) is below its 20-day (646.7) on 17 Dec.

## Rate gate data (changed 20 Dec 2026)
CME blocks automated reading of its site (cloud IPs get "blocked due to suspected web scraping", and its terms ban scripts), so the live gate uses a stand-in from official government feeds: **gap = 1-year Treasury yield (Treasury daily par yield curve, "1 Yr") − effective fed funds rate (NY Fed EFFR)**, same 0.50 / 0.25 thresholds and 5-day runs, no refitting. Backtest (`analysis/ratetq/proxy.py`, `results/ratetq/proxy_out.txt`):
| CAGR / max DD | 2000–25 | 2003–25 | 2010–25 |
|---|---|---|---|
| Futures gate | 37.3 / −89 | 50.2 / −43 | 58.8 / −43 |
| Treasury gap, 1-day data lag | 22.3 / −99 | 47.3 / −72 | 59.4 / −43 |
The gap agrees with the futures gate on 83% of days (correlation 0.59). It matches 2010–25 but did not block in 2001 and blocked late in 2008, so the dot-com and 2008 protection is gone: size it as if it can go to zero. It also blocked spuriously in 2016–17. 18 Dec 2026: 4.74 − 4.14 = +0.60 (≥ 0.50 since the 9 Dec hike), gate BLOCKED, signal OUT.

## Old data source (not used: CME terms forbid automated reading)
- Fed funds futures settles: CME Group "30 Day Federal Funds Futures Settlements" page (free, no login). Its JSON endpoint `/CmeWS/mvc/Settlements/Futures/Settlements/305/FUT?tradeDate=MM/DD/YYYY` works from the built-in browser and keeps the **last 5 trading days**, which is exactly the run of days the gate needs.
- QQQ closes: Robinhood `get_equity_historicals` (or any daily close).

## Evidence (free daily data, next-open execution, 0.10% a switch, NJ tax: gains realised on each switch, 35% short-term)
| | 2000–25 (simulated 3x before 2010) | 2010–25 (real TQQQ) |
|---|---|---|
| Sleeve alone | 37.3%/yr pre-tax, 27.8% after tax, max DD −89% | 58.8%, 43.8%, −43% |
| SPY | 8.0%, 7.2%, −55% | 14.3%, 12.8%, −34% |
| SPY + 10% sleeve, after tax | 9.6%, DD −53% | 16.3%, −32% |
| SPY + 20% sleeve, after tax | 11.9%, −58% | 19.4%, −30% |

At a 10% sleeve the extra ≈ +2.4 to +3.5 pts/yr after tax ≈ **$1.8–2.6k a year on $74k**, *if the history repeats*.

**Head-to-head with S14** (same frame: SPY core + sleeve, yearly rebalance, same tax method; `results/ratetq/h2h_out.txt`):
| After tax / max DD | S15 10% | S14 10% | S15 30% | S14 30% | SPY |
|---|---|---|---|---|---|
| 2000–25 | 9.6 / −53 | 7.4 / −52 | 14.0 / −64 | 7.9 / −45 | 7.2 / −55 |
| 2010–25 | 16.3 / −32 | 13.0 / −32 | 22.4 / −29 | 13.2 / −30 | 12.8 / −34 |
| 2018–25 | 16.7 / −32 | 11.6 / −32 | 24.9 / −29 | 10.8 / −30 | 12.0 / −34 |
S15 wins every period in this test. But S14's rule held up over 75 years (1951–2026) and S15's can only be checked from 2000, on rules fitted to 2003–25. The two overlap (leveraged index, out in bad regimes). **Run only one with real money.** Comparing them on paper is fine.

## Against it
- **The lead over plain TQQQ is 4 years:** 2018, 2020, 2022 and 2026 (2026 not verified, see below). 2010–17 it trailed TQQQ buy-and-hold (47.9% vs 51.7%/yr). Leave out 2020 and 2022 and it trails again (51.1% vs 55.8%).
- **Dot-com depends on one setting:** the 2000–02 drawdown is −44% (10 months ahead), −89% (9, the post's choice; −97% on cleaned data) and −95 to −98% (6–8 months ahead). The 2008 dodge happened for the wrong reason: hikes were priced during the oil scare and the Fed cut instead.
- **Trading a day late costs 12 pts/yr** (46.9% vs 58.8%), so the next-open fill matters.
- **2023-09 to 2026 is untested on the real gate.** Our futures history ends 15 Sep 2023. With the gate open all of 2026 the sleeve made +32%; with it blocked all year, −5% (TQQQ −2%). The futures priced hikes for part of 2026, so the true figure is somewhere in that range.

## Worst case at $74k
- 10% sleeve ($7.4k): a dot-com repeat at the wrong setting ≈ **−$7k** (−97%). The real-TQQQ worst (−43%) ≈ −$3.2k. A one-day −20% Nasdaq crash while IN ≈ −60% of the sleeve in a day (≈ −$4.4k).
- 20% sleeve ($14.8k): ≈ −$14k worst case; account drawdown −58% vs SPY −55% in 2000–02.

## Conflicts to check against the rulebook
- Nasdaq-100 at 3x. The S14 proposal ruled out TQQQ with a 200-day filter (88–94% drawdown). S15 only differs because of the rate gate and the crash rules, so the rulebook would need an exception.
- Needs a daily routine (futures settles + QQQ), with orders at the market open.
- Taxes: 94% of gains are short-term. Wash sales on fast re-entries (1–3 day spells exist) are not modelled.
- Overlaps S14. Pick one for real money.

## Paper-trial suggestion
Scheduled task "S15 paper trial: daily RateTQ signal (cloud)" (weekdays 6:43 pm ET, fully in the cloud) logs the daily signal to the Notion page "S15 paper trial log (RateTQ sleeve)" for 12 months (or at least 4 IN/OUT switches, about a year at 3.8 a year), with the next-open TQQQ/SGOV fill and the after-tax P&L against plain SPY and against S14's log. No real money before the review that follows. Expect the paper trial to say little: one year holds about 4 switches, and the edge lives in rare crashes.
