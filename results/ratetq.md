# RateTQ (Reddit r/TQQQ, Dec 2026): fed funds futures gate + QQQ crash rules on TQQQ

**Verdict: the backtest is honest and reproduces exactly, but it is not a proven edge. Don't put Bucket 2 money in it. At most a small sleeve on paper.** (Lesson 35.)

## The rules (as posted)
- Hold TQQQ or a T-bill ETF (BIL, SGOV from 2020-06-02). Signals after the close on QQQ split-adjusted closes, switch at the next open, 0.10% per switch.
- Rate gate: spread = implied rate of the fed funds future 9 months ahead minus the current-month contract. 5 days in a row ≥ +0.50 pt blocks new buys; 5 days in a row ≤ +0.25 pt allows them; a missing quote resets the counts.
- Sell if (buys blocked AND QQQ 10-day SMA < 20-day) OR QQQ day ≤ −4% OR QQQ day ≤ −3 × stdev of the previous 63 daily returns.
- Buy if buys allowed AND 10-day > 20-day AND no 3-sd drop today AND QQQ 5-day return > −3.5%.
- Before 2010-02-11: simulated 3x (3 × QQQ total return − 2 × T-bill − 2%/yr).

## Data (all free, cross-checked)
- QQQ, TQQQ, BIL, SGOV, SPY daily OHLC + adjusted close: `alm0421/alm0421 data/prices/*.csv` (to 2026-12-17). Daily returns checked against `culolom/culolom-backtest` adjusted closes: 0 QQQ days and 1 TQQQ day differ by more than 0.2%.
- Fed funds futures: `ARahimiQuant/pyfedwatch data/contracts/ZQ*.xlsx` (daily settles 1990 – 2023-09-15). **After 15 Sep 2023 there is no futures data, so the gate is left open** (markets priced cuts throughout 2024–25, so this is very likely right for 2023–25; 2026 is unverified).
- 3-month T-bill: FRED DTB3 copy (`Acelogic/Testfol-MarginStresser`).
- The simulated 3x matches real TQQQ almost exactly over 2010–25 (41.7% vs 41.7%/yr).
- Code: `analysis/ratetq/` (`ffspread.py` builds the spread, `ratetq.py` engine, `study.py` variants, `detail.py` yearly/trades/tax, `sleeve.py` SPY core + sleeve). Raw outputs in `results/ratetq/`.

## 1. Reproduction: matches the post
| Period | Ours | Post |
|---|---|---|
| Feb 2010–2025 | 58.81%/yr, DD −42.5%, $15.53M, 31 buys, first buy 16 Jun 2010 | 58.82%, −42.51%, $15.54M, 31 buys, 16 Jun 2010 |
| 2003–2025 (sim) | 50.2%, −42.5% | 50.15%, −42.51% |
| 2000–2025 (sim) | 37.3%, −88.8% | 29.8%, −97.4% |
| Same dates on QQQ, 2010–25 | 20.3% vs hold 19.2%, DD −16% vs −35% | 20.26% vs 19.16%, −15.97% vs −35.12% |
The 2000–02 gap is data: 232 of 536 days in 2000–02 have the same stale 93.425 settle on the far contract (as a commenter found). Dropping them gives 29.8% / −97% — the post's number.

## 2. vs SPY, before and after NJ tax (whole account in RateTQ)
| Period | RateTQ pre / after tax / max DD | SPY pre / after tax / max DD |
|---|---|---|
| 2000–25 (sim to 2010) | 37.3 / 27.8 / −89% | 8.0 / 7.2 / −55% |
| 2007 top–25 | 52.1 / 38.7 / −43% | 10.4 / 9.3 / −55% |
| 2010–25 (real TQQQ) | 58.8 / 43.8 / −43% | 14.3 / 12.8 / −34% |
3.8 switches a year, median spell 84 days, 94% of gains short-term (35%). Tax costs ~15 pts/yr and it still leads by miles **in this history**.

SPY core + RateTQ sleeve, rebalanced yearly, after all tax:
| | 2000–25 | 2010–25 |
|---|---|---|
| SPY only | 7.2%, DD −55% | 12.8%, −34% |
| 10% sleeve | 9.6%, −53% | 16.3%, −32% |
| 20% sleeve | 11.9%, −58% | 19.4%, −30% |
| 30% sleeve | 14.0%, −64% | 22.4%, −29% |

## 3. Why it is not proven
1. **Its edge over plain TQQQ is three or four crashes.** 2010–17 it trailed TQQQ buy-and-hold (47.9% vs 51.7%/yr). All the lead is 2018 (+1.7% vs −19.8%), 2020 (+413% vs +110%), 2022 (−6% vs −79%) and 2026 (+36% vs −2%). Excluding 2020 and 2022 it trails TQQQ hold (51.1% vs 55.8%). 31 spells: mean +34.7% ± 21.0%, but the top 5 spells make most of the compounding.
2. **What beats SPY is 3x leverage on the best Nasdaq run in history.** The 1x QQQ version only beats QQQ by 1.1 pts/yr (it does cut the drawdown from 35% to 16%).
3. **Dot-com: survival is a coin flip on the settings.** 2000–02 cumulative −92% (sim). The contract month decides it: 6–8 months ahead → −95 to −98% drawdown from 2000; 9 → −89% (−97% on clean data); 10 → −44%. The post's 2008 save was for the wrong reason (hikes priced during the oil scare; the Fed cut instead) and at 7 months ahead it lost 79%.
4. **Designed on the same history it is tested on** (the author says so). The only unseen period is 2026, and the gate there is unknown: we have no futures data after Sep 2023. With the gate open all year it made +32%; blocked all year, −5% (TQQQ −2%). On 14–18 Dec 2026 CME settles put the spread at +0.56 to +0.65, so the gate is BLOCKED now and was blocked for at least part of 2026.
5. **One day late costs 12 pts/yr** (46.9% vs 58.8%, DD −51%). A live run needs the next-open fill and a daily fed funds futures quote.

## 4. Neighbour test (2010–25 CAGR / max DD; full grid in `results/ratetq/study_out.txt`)
Every variant tried is listed there. In 2010–25 almost all land at 45–62%/yr with −43 to −55% DD, so it is not one lucky setting **in this period**. Crash rules: 2.5 sd drops to 48.8%; no 3-sd rule → 55.6% / −53% (and 2026 only +11%). Gate removed → 47.3% / −76%. Gate + trend without crash rules → 55.5% / −70%. Plain 10/20 trend without the gate: 20%/yr, −70%. The 2000–02 column is where variants scatter (−44% to −98%).

## 5. Today and the live data source
- CME's free settlements page (JSON `/CmeWS/mvc/Settlements/Futures/Settlements/305/FUT?tradeDate=MM/DD/YYYY`, last 5 trading days) works from the built-in browser. On 18 Dec 2026 the spread (Sep 27 vs Dec 26) was +0.65 and ≥ +0.50 for 5 days, so buys are blocked. QQQ 10-day < 20-day, so the signal is **OUT**.
- Head-to-head with S14 on the same sleeve frame: `results/ratetq/h2h_out.txt` (S15 ahead in every period, in-sample). Proposal: `docs/S15-ratetq-sleeve-proposal.md`.

## 6. Live rate gate (changed 20 Dec 2026)
CME blocks automated reading of its site (cloud IPs get "blocked due to suspected web scraping", and its terms ban scripts), so the live gate uses a stand-in from official government feeds: **gap = 1-year Treasury yield (Treasury daily par yield curve, "1 Yr") − effective fed funds rate (NY Fed EFFR)**, same 0.50 / 0.25 thresholds and 5-day runs, no refitting. Backtest (`analysis/ratetq/proxy.py`, `results/ratetq/proxy_out.txt`):
| CAGR / max DD | 2000–25 | 2003–25 | 2010–25 |
|---|---|---|---|
| Futures gate | 37.3 / −89 | 50.2 / −43 | 58.8 / −43 |
| Treasury gap, 1-day data lag | 22.3 / −99 | 47.3 / −72 | 59.4 / −43 |
The gap agrees with the futures gate on 83% of days (correlation 0.59). It matches 2010–25 but did not block in 2001 and blocked late in 2008, so the dot-com and 2008 protection is gone: size it as if it can go to zero. It also blocked spuriously in 2016–17. 18 Dec 2026: 4.74 − 4.14 = +0.60 (≥ 0.50 since the 9 Dec hike), gate BLOCKED, signal OUT.

## 7. What would be needed to use it
- A sleeve size where a −97% dot-com repeat is survivable: 10–20% of Bucket 2 ($7–15k), worst case ≈ the whole sleeve.
- It overlaps with S14 (3x S&P trend sleeve): both are "leveraged index, out in bad regimes". Pick one, not both.
