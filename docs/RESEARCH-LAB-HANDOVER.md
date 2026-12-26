# Strategy Research Lab — handover (2026-12-17)

Moved here from the "Trading & Portfolio Coach" project so research and coaching each have a clean context. The Coach project keeps the rulebook, Trade Journal, positions and quarterly decisions. This project tests ideas and sends the Coach only finished proposals.

## Where everything lives
| What | Where |
|---|---|
| Code, results, trade CSVs, LEARNINGS.md | GitHub **shalabh2101/trading-backtests** (public; raw files readable at `https://raw.githubusercontent.com/shalabh2101/trading-backtests/main/<path>`) |
| QuantConnect algorithms | `quantconnect/*.py` in the repo (each has True/False or string switches at the top) |
| Write-ups per strategy | `results/*.md` (momentum-qc, leaps-sleeve, sector-rotation, s3-vix-gate, value-quality, ravish-weekly3, high52-breakout, qqq-put-ladder, highvix-condor, trend-mix, spx-1256-tax-check, cpr-credit-spread, monthly-iron-butterfly, fly2dte-iron-butterfly, weekly-income-csp-cc-wheel, weekly-regime-hybrid, soxl-put-wheel, premium-seven, tax-light, spmo-vs-s12, batch1-summary) |
| Analysis scripts | `analysis/` — `qc_pull_to_json.py` (convert a pulled QC result), `mom_compare.py`, `qc_parse_stock_trades.py` (stock round trips + tax), `s3_vix_parse.py`, `ravish_parse.py`, `ravish_env.py`, `blend_core_satellite.py`, `sector_rot_summary.py` |
| Why strategies fail | `LEARNINGS.md` (47 lessons; also copied into this project) and the Notion page "Backtest learnings (living)" (id 42b183e3-9e2b-8184-ae6a-db19b151708f) |
| Strategy cards | Notion **YouTube Strategy Library** (collection://429183e3-9e2b-816e-ab95-000ba1e2dbb2). Never change My Verdict, My Notes, Strategy fit, Fit set by. |
| Queue | Notion "Backtest Queue & Handoff Brief" (id 42a183e3-9e2b-8164-a5b5-d3c2506d92ae) |
| Proposals sent to the Coach | `docs/S11-leaps-sleeve-proposal.md`, `docs/S12-momentum-sleeve-proposal.md` (copies live in the Coach project) |

## How to run QuantConnect
- Sam is logged in to quantconnect.com in the Claude desktop app's built-in browser. Drive it with JavaScript `fetch('/api/v2/...', {method:'POST', credentials:'include'})`: `projects/create`, `files/update` (load code from the GitHub raw URL), `compile/create` + `compile/read`, `backtests/create`, `backtests/read`, `backtests/read/log`, `backtests/chart/read` (name, start 0, end 1900000000, count 2000), `backtests/orders/read` (pages of 100; fetch in parallel batches of ≤ 10 and return compact rows).
- **One backtest at a time** (free tier). There is no API to stop a backtest: Sam presses Stop.
- Long runs (option strategies take 1–4 hours): schedule a check-in instead of waiting.
- **Free tier logs are capped at 10 KB per backtest.** To export bulk data, put it in order tags (see `weekly_quote_logger_qc.py`) and read `backtests/orders/read`; analyse in the page with a JS port (e.g. `analysis/weekly_income_sim.js`) rather than moving the raw data out.
- Results larger than the tool limit are saved to a file; convert with `analysis/qc_pull_to_json.py`.
- QC projects: momentum 40961544 (defaults: RUN_REGIME False, UNIVERSE "spy", PERIOD "default"); S3 VIX gate 41036499; value-quality 41038944; Ravish weekly 3 41145721; sector rotation 40372719; weekly quote logger 41165955; TQQQ/UPRO 200-day 41297486; money-flow gauges 41304349; SOXL put wheel 41480682; oversold-day intraday check 41649716; premium seven (funds, single stocks, earnings) 41649857; SPMO vs S12 41662446.
- Known QC traps: option margin model rejects calendars (use the NO_MARGIN_CHECK pattern for defined-risk trades); option filters relative to the current price can drop held legs after big moves (keep strikes wide); set_holdings sells and buys together can reject buys (sell day 1, buy day 2); bad option marks can inflate drawdowns (use weekly closes).

## Scoreboard (47 lessons)
- **Former candidate (see lesson 47: weakened 2026-12-25):** momentum, top 15 of the S&P 500, out at rank 30, market filter on new buys (S12). 2005–26: 16.4%/yr vs SPY 11.0%, after tax ≈ 13.5–14% vs 9.4–10.4%, max drawdown 41%. Out-of-sample 1999–2005: all gains from 1999, then ties SPY with a 55% drawdown. Promising, not proven.
- **Second candidate (narrow):** S13 selloff put-spread overlay on 90% SPY: 17.5%/yr vs 15.0% (2012–26), drawdown 31.5% vs 31.1%, but 2018/2022 much worse than SPY and half the profit from 2020. Paper trial proposed.
- **Overlay, every week (run B, 2026-12-18):** put spread 1%→3% below every Friday, 5% risk on 90% SPY: 17.8%/yr vs 15.0%, drawdown 35–38% vs 32%, about +2 pts after tax, 678 trades +0.027R ± 0.024 (`results/weekly-put-overlay-runB-qc.md`). S13 rerun with the fix (2026-12-18): 18.6%/yr vs 15.0%, drawdown 33.8–34.4%, 73 trades +0.133R ± 0.089, still the better version.
- **Leveraged trend timing (lessons 30–31):** 3x S&P 500 above its 200-day: +6 pts/yr pre-tax 1951–2026 but +0.5 pt after tax from 1971, drawdown 47–63%; walk-forward pick loses to SPY; only interesting in a tax-free account. Sam chose a paper-trial proposal: S14 (70% SPY + 30% UPRO sleeve, 200-day + vol<20%), `docs/S14-leveraged-trend-sleeve-proposal.md`. `results/tqqq-200dma.md`, `results/lev-timing-study.md` (local 75-year engine in `analysis/lev_timing/`; QC project 41297486).
- **Leverage, not an edge:** SPY LEAPs at 1.5x (S11): 18.1%/yr vs 14.2% (2010–26), drawdown 39%; ≈ −55% in a 2008 model.
- **Risk reducer for Bucket 1:** trend mix across asset classes (lower drawdown, lower return).
- **Failed:** CPR credit spread, iron butterflies (2DTE, monthly), QQQ put ladder, high-VIX condor, 52-week-high breakout, sector/global rotation, vol-targeted rotation, 400-DMA switch, VCP and EMA pullback swings, value + quality, S3 VIX gate (S3 itself ≈ +0.025R/trade), Ravish weekly three-trade system, weekly CSP / covered call / wheel / put-spread income with VIX and trend filters (puts have a real edge but trail SPY by ~5 pts/yr after tax; lesson 23). Monthly defined-risk regime playbook (13 structures × SPY/QQQ/IWM, IV-rank/VRP/trend/term/event filters, walk-forward 4,236 combos): no out-of-sample edge; best book +0.3–0.8 pts/yr over T-bills (lesson 25, `results/regime-playbook.md`, QC project 41217189). Routing the SIP through an options account: CSP entry ≈ −$6k on $1.05M, weekly put spreads −$177k, only the S13 trigger added (+$86k from 2012, −$8k from 2019) (lesson 26, `results/sip-options-plan.md`). Iron condor upgrades (13 pre-set variants): base −0.023R; best condor (lopsided, wide wings, calm gate, hold) +0.026R ± 0.020, still below the put spread alone (+0.036R); trend-skewed condor worse than always-bullish (lesson 27, `results/condor-upgrades.md`). Sam's weekly-checked managed SPY condor, six variants incl. put-skewed and RSI/Bollinger: all −0.06R to −0.007R per trade, best overlay 12.6% vs SPY 14.6% (lesson 36, `results/asym-weekly-condor.md`, QC project 41330128). Monthly 20Δ put spread every week as an overlay on 90% SPY: real edge (+0.041R ± 0.015, 719 trades) but only +$1k/yr after tax and drawdown 36–39% vs 32%; combined with S13 it is worse than S13 alone (lesson 29, `results/overlay-compare.md`, QC project 41297340).

- **Money-flow gauges (lesson 33, 2026-12-20):** 8 fixed gauges across US sectors, countries and asset classes, 0–7 risk-off score. Good drawdown-risk gauge, no deployment edge: SIP pacing −0.06 pts/yr, lump-sum staging −0.7% median when staged (43% wins), LEAP gate −0.96 pts/yr vs LEAPs always. Kept as a context dashboard only (`results/money-flow-gauges.md`, chart `results/money-flow/gauge_history.png`). Nov 2026 reading: 5 of 7 risk-off.

- **Earnings drift / PEAD (lesson 34, 2026-12-20):** failed. Event study of 130k earnings reactions 2000–26 and a $74k 20-slot portfolio: 12.8%/yr vs SPY 8.2% overall but a tie since 2013 (≈ −4 pts after tax); signal beats a no-signal control by ~6.6 pts/yr. Analyst revisions untestable on free data. `results/earnings-drift.md`, QC projects 41305273 (event study) and 41306784 (portfolio). QC has free EODHD earnings dates (from 1998) via `add_data(EODHDUpcomingEarnings, "earnings")`.

- **RateTQ, Reddit TQQQ + fed funds futures gate (lesson 35, 2026-12-20):** reproduced exactly (58.8%/yr 2010–25, 43.8% after tax vs SPY 12.8%), but the lead over TQQQ hold is 2018/2020/2022/2026, it was fit on the same data, and 2000–02 drawdown is −44% to −98% depending on the futures month. Not proven; sleeve-sized at most, overlaps S14. Sam chose a paper-trial proposal: S15 (`docs/S15-ratetq-sleeve-proposal.md`, 10% sleeve, live gate from CME settles JSON, signal 18 Dec 2026 OUT). Local engine `analysis/ratetq/` (free data: pyfedwatch ZQ settles to Sep 2023, alm0421 prices), `results/ratetq.md`.

- **SOXL puts 50% below the price + wheel (lesson 37, 2026-12-23):** failed. Eight versions, −1.9% to 4.1%/yr vs SPY 14.3%; full system 0.9%/yr, 37% drawdown. `results/soxl-put-wheel.md`, `quantconnect/soxl_put_wheel_qc.py`. QC SOXL data stops 24 Sep 2026; extended with `analysis/soxl_put_extension.py`. Good-market filters (200-day, 50-day, VIX < 20) all make it worse (lesson 38).

- **Seven premium-income candidates (lessons 39–45, 2026-12-25):** all failed. Oversold-day SPY tilt 12.5–12.7%/yr after tax at 3:45 pm vs SPY 12.7%; RSI<35 S&P put spread failed the free screen (real option prices not tested); SVXY with the VIX-curve signal ties SPY; put spreads on TLT/GLD/SLV/USO/UNG −0.004R; screened single-stock cash-secured puts 4.1%/yr after tax with a 31% drawdown; covered calls on volatile stocks lose on the call leg; earnings calendars −46% of the price paid per trade on real fills (+7% at mid). `results/premium-seven.md`, `results/premium-seven/prereg.md`, `quantconnect/premium_seven_qc.py`, `quantconnect/ibs_tilt_intraday_qc.py`, `analysis/premium_seven/`.

- **Tax-light funds (lesson 46, 2026-12-25):** nothing passes. SPMO held since 2015: 14.95% after tax vs SPY 12.07%, but t 1.0 and behind without its best three years; other momentum funds average zero. SPY + trend funds 11.4% vs 12.3% since 2010; quality, value, low volatility, small value and bond stacking all trail; GDE (gold) is too young and fails the 1975–92 model.

- **SPMO vs S12 (lesson 47, 2026-12-25):** neither passes. After tax since Nov 2015: S12 as proposed about 10.3%, SPMO 14.6%, SPY 11.7% (S12's last 3 months estimated; it fell about 50% from its June high). SPMO's lead is from recent years: none in 2006-16. On S&P 500 members S12 trails SPY after tax from 2010. `results/spmo-vs-s12.md`, `analysis/spmo/`.

## Status of live decisions (owned by the Coach project)
- **S12 momentum:** proposal, **evidence weakened 2026-12-25 (lesson 47): not recommended for real money**; G-10 and G-20 exemptions decided by Sam 2026-12-14; S12-07 stop changed to "45% loss of capital" (pending approval). Paper scheduled task "Momentum S12 monthly signal" runs from 4 Jan 2027 (`live/momentum_signal.py`; checked against QC: same holdings 71 of 75).
- **S11 SPY LEAPs:** proposal; decision at the 9 Jan 2027 quarterly review; entry on a fixed date (11 Jan) if approved.

## What's left to test
- **Selloff put-spread overlay (S13):** confirmed narrowly on fixed rules (17.5% vs 15.0%/yr, same max drawdown, ≈ +1.5 pts after tax; half the profit in 2020). Proposal `docs/S13-selloff-put-overlay-proposal.md` recommends a paper trial. QC project 41195368.
- Breakaway-gap reversal (Mitessh Thakkar) — daily bars, low expectations (swing family has failed every time).
- Momentum run B with alternative stops or sizing only if S12 goes live and raises a real question.
- Intraday Indian-market option ideas (9:20 straddle, ORB, 0DTE) — lowest priority; worst record.
- Insider-buying filter (item 3) — blocked: no point-in-time Form 4 data.
- New ideas arrive as Strategy Library cards from Sam's YouTube pipeline.

## Standing rules
- Commits authored by shalabh2101 <shalabh2101@users.noreply.github.com>, no co-author trailer. Push with `git -c push.negotiate=true push`. Never force-push without asking.
- QC API token never goes in chat; Claude never types passwords.
- No trading a YouTube idea without backtest evidence and Sam's approval.
