# trading-backtests

Sam's backtests of trading strategies mined from YouTube (Face2Face episodes) and other sources. Each test is judged against **SPY buy-and-hold after tax**, in a Robinhood cash account (no margin, no naked options, −20% kill switch).

- **Source of each strategy:** the YouTube Strategy Library in Notion, fed by the YouTube pipeline.
- **Why things failed, and the rules that follow:** [`LEARNINGS.md`](LEARNINGS.md). Read this first.

## Results so far

| # | Strategy | What was tested | Engine | Verdict | Key number |
|---|---|---|---|---|---|
| 1 | Weekly CPR + Supertrend credit spread (Vineet Mehra) | Full rules, SPY | QuantConnect, real option prices | **Failed** | −$9.16 ± 9.01 per spread; 57% wins vs 63% needed |
| 2 | Monthly stock momentum, top 15 / out at 30 (Saddam Shaik) | Full rules, point-in-time S&P 500 | Local engine, weekly Robinhood data | **Failed** | 4.0%/yr after tax vs SPY 13.4%; pure momentum 11.8% after tax |
| 3 | Value + insider buying (Aditya Sood) | Not tested | — | Candidate | Needs point-in-time fundamentals |
| 4 | Vol-targeted SPY/GLD/TLT rotation (Souvik Das) | Full rules, unlevered | Local engine, daily ETF data 2007–26 | **Failed** | Best 8.35% after tax vs SPY 11.45% |
| 5 | Volume spike + 50-EMA pullback (Shiv Singh) | Screen + pullback only (harmonic "D" not tested) | Local engine, daily 2021–26 | **Failed** | +0.003R per trade, −1.2%/yr |
| 6 | Stage-2 / tight-base breakout (Leoš Mikulka) | Mechanical proxy | Local engine, daily 2021–26 | **Failed** | −0.115R per trade, −4.7%/yr |
| 7 | 400-DMA switch (Rohit Yadav) | Exposure switch only (strangle not tested) | Local engine, daily SPY 2001–26 | **Failed** | Ties constant exposure; inverts in 2001–08 |
| 8 | 2DTE ATM straddle as SPY iron butterfly (Kirubakaran) | With and without the 100% stop | QuantConnect, real option prices | **Failed** | −$19.61/butterfly with stop; −$40.82 without |
| — | Monthly SPY iron butterfly (Cboe BFLY rules) ± VIX filter / tastytrade management | Added by Claude | QuantConnect, real option prices | **Failed** | −0.15R/trade (Cboe rules); filter ≈ no change; tastytrade −0.28R |
| — | Laddered QQQ short puts as put credit spreads (Naresh Kusunam) | A: 30Δ/30 DTE; B: 15Δ/90 DTE; C: no stop | QuantConnect, real option prices | **Failed** | A 1.1%/yr (24.7% DD); B −0.7%/yr; C −3.2%/yr (55% DD); QQQ 20%/yr |
| — | 52-week-high breakout, 20% trailing stop, max 50 (Navy Ramavat) | A: 20% stop; C: 30% stop; top-1000 survivorship-free universe 2007–26 | QuantConnect, daily stock data | **Failed** (best so far) | A 6.9%/yr, C 8.2%/yr vs SPY 11.0% pre-tax; C ~7.1–7.6% vs ~10% after tax; 48% DD |
| — | High-VIX SPY iron condor (S9 from the premium model test) | Run A: VIX top half of 252-day range, 16Δ, 2% wings, 50%/2x stop/21 DTE | QuantConnect, real option prices | **Failed** | −0.8%/yr, −$381 ± 337 per condor; puts +$5.6k, calls −$16.6k |
| — | Multi-asset trend mix (Faber 10-month rule, 6 ETFs + SHY) | Run A, monthly, 2007–26; judged as a blend with SPY | QuantConnect, daily ETF data | **Risk reducer, not return booster** | 5.3%/yr, 8.8% DD, corr 0.28; 80/20 with SPY 9.9% vs 10.7%, DD 44% vs 55% |
| — | SPY LEAPs sleeve (deep ITM 18-month calls, 2x exposure) | Run A, 2010–26; judged as a blend with SPY | QuantConnect, real option prices | **Beats SPY via leverage, not edge** | 23.1%/yr vs 14.2%, DD 50% vs 32%; 80/20 16.2% vs 14.2% |
| — | Sector / multi-asset rotation (12-1 momentum, yearly or monthly, optional dual momentum) | 4 switch months + wider universe + monthly, 2000–26 | QuantConnect, daily ETF data | **Failed** | Yearly avg 8.7% vs SPY 8.4% with deeper DD; monthly dual 11.3% pre-tax but short-term taxed, −51% in 2008 |
| 2 (rerun) | Pure momentum, S&P 500 members point-in-time (top 15, hold to rank 30) | S&P members 2010–26 (day 1 and day 15) + top-500 2005–26, run by Claude in QC | QuantConnect, daily, survivorship-free | **Candidate (promising, not proven)** | 18.0% / 17.6%/yr vs SPY 14.1% (2010–26); 17.7% vs 10.9% (2005–26); after tax ~+1–5 pts; DD 38–65%; with market filter (2005–26) 16.4%, 2008 −14%, DD 41%, Sharpe 0.90; out-of-sample 1999–2005 16.3% vs 1.9% but all from 1999, DD 55%; top 10 trades ≈ all P&L |
| — | S3 (live) QQQ put spreads + VIX gate (Sanjay Baid overlay) | Rulebook S3 on real QQQ options 2012–26; gates: none / VIX>35 / 85th / 75th percentile | QuantConnect, hourly option quotes | **Gate not adopted; S3 edge tiny** | 85 trades, +0.025R ± 0.039/trade (~$37 at full size), 0.6%/yr at 5% risk; 85th-pct gate +0.038R (noise) |
| 3 | Value + quality basket (Aditya Sood), insider part untested | Small/mid caps, P/E ≤ 15, ROIC ≥ 15%, EPS growth ≥ 10%, 20 stocks, 1-yr+ holds, 2003–26 | QuantConnect, point-in-time Morningstar fundamentals | **Failed** | 12.4%/yr vs SPY 11.5% (≈ tie after tax); 20.4% vs 7.3% in 2003–12 but 6.7% vs 15.0% in 2013–26; DD 55% |
| — | Options With Ravish weekly three-trade system (put spread + broken-wing butterfly + double calendar) | SPY weeklies, Fridays, 2% risk per trade, 2012–26 | QuantConnect, real option quotes | **Failed** | 1,355 trades; spread 94% wins +0.000R, butterfly −0.10R, calendar −0.05R; ≈ −8%/yr with losses capped (raw −85%, incl. a test bug) |

## Layout

| Folder | Contents |
|---|---|
| `quantconnect/` | Algorithms to paste into QuantConnect (`main.py`). Real SPY minute data and option quotes. Settings in the Parameters panel (variant flags are documented at the top of each file). |
| `local_engine/` | Python backtests run in Claude's workspace on Robinhood data. Daily/weekly bars; options are model-priced (Black-Scholes from VIX). |
| `analysis/` | Parsers that rebuild trade-level P&L from a QuantConnect backtest JSON and reconcile it to account equity. |
| `results/` | Write-ups, trade CSVs from QuantConnect runs, and raw text output of the local runs. |
| `docs/DATA.md` | Where the data came from, and the data traps found. |

## Method rules (apply to every test)

1. A backtest is an admission ticket, not a report card. Prefer structural variants over parameter tuning.
2. Always include costs. Options fill at bid/ask; stocks pay 5–10 bps per side.
3. Judge by expectancy after costs, with win rate shown next to the break-even win rate.
4. Use 100+ trades or 5+ years, a holdout period, and a full bear market where data allows.
5. Monte Carlo the trade sequence; the worst-1% drawdown must survive the −20% kill switch.
6. Compare after-tax: 35% short-term, 21.4% long-term (NJ included). SPX/XSP options are taxed 60/40 under Section 1256.

## How to run a QuantConnect test

1. In QuantConnect, create a new Python algorithm and paste the file into `main.py`.
2. Set parameters (e.g. `start_year`, `use_stop`, `vix_filter`) in the Parameters panel.
3. Run, then download the backtest JSON.
4. Rebuild trades with `analysis/qc_parse_iron_fly.py <backtest.json> <out.csv>` (or `qc_parse_cpr.py`; stock strategies: `qc_parse_stock_trades.py`).
