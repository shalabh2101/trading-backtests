# Defined-risk options regime playbook (QC, 2010–2026)

*2026-12-18. Brief: find which defined-risk structures and regime filters maximize risk-adjusted profit, critique the sample regime map, give today's call. Research only; no orders.*

**Bottom line: nothing clears the bar.** After testing 13 structures (82 parameter/exit versions) on SPY, QQQ and IWM with real QuantConnect bid/ask, 2010–2026, plus 15 regime filters and a walk-forward search of 4,236 combinations, no regime-and-structure rule has an expectancy that is reliably above zero after costs on the 2017–26 test years. Under the brief's caps (1% max loss per trade, 5% open), even the best book adds about **+0.3 to +0.7%/yr over T-bills** (≈ $150–350/yr on $50k, $220–520 on $74k, before tax), while SPY buy-and-hold made **14.0%/yr (12.1% after tax)**. Today: **sit out.**

Code: `quantconnect/regime_playbook_qc.py` + `quantconnect/playbook_lib.py` (commit 719e83b). QC project 41217189, clean backtests c9848a6a9db423881e51a8fd4972d820 (sections A, W) and 96d4646bc1b434ed72c5ef74e666df4b (F, P). Raw text: project files `regime-playbook/run5.txt`, `run6.txt`.

## How it was tested
- **Underlyings:** SPY, QQQ, IWM; standard monthly options (no weeklies), 0–100 DTE, daily end-of-day bid/ask. SPY 872 weeks with chains; QQQ/IWM 767–768 (about 105 weeks each without a chain).
- **Entry:** every week (last trading day), every structure whose own trigger holds, all versions in parallel as virtual trades (150,695 trades). Regime tags known at entry only: trend (close vs 200-day), IV rank of 30-day ATM IV (52-week min–max; bands 0–30 / 30–60 / 60+), VRP = IV30 − RV20, term structure (IV30 vs IV90, plus VIX vs VIX3M), put skew rank, FOMC inside the holding period, VIX level.
- **Management:** weekly at the close: profit target, stop at 2× credit, exit at 21 DTE, or hold to expiry (each tested). Early assignment modelled (ITM with < $0.05 time value; calls before ex-dividend). Assignment → closed at that close.
- **Costs:** P&L at mid minus a fraction φ of the bid/ask on every leg, both sides, plus $0.67/contract. φ 0.5 = natural fill (project standard, used in all headline numbers), φ 0.25 = mid-way, φ 0.075 = the brief's "mid minus 10–20% of the spread", φ 0.625 = the brief's +25% slippage test.
- **R** = max loss at the fill, from the expiry payoff (diagonals/calendars: the debit).
- **Walk-forward:** pick the best (version, exit, filter) using entries 2010–16 only (≥ 30 trades), then score it untouched on 2017–26.
- **Portfolio:** $50k, 1% risk per trade, 5% total open, 2% per symbol, fractional contracts, idle cash in T-bills; NJ tax 35% on option gains yearly, 21.4% on SPY.
- **Sanity checks (and two bugs found):** QC daily option quotes sometimes show bid > ask. They produced impossible trades (a SPY condor at +42R in 2011; diagonals at +0.9R average at φ 0.075). Fixed by dropping crossed quotes, skipping entries whose opening spread exceeds the max loss, and excluding trades whose profit exceeds the structure's own max gain (73 excluded, 161 entries skipped). After the fix: 419 trades lost slightly more than R (early-assignment path, within 1.6R), none won more than max gain.

## 1. Verdict on each row of the sample map
| Map row | Brief's regime | Verdict | Evidence (r per trade at natural fill, ± 95% CI) |
|---|---|---|---|
| Bull put spread | high IV, VRP > 0, uptrend | **Disagree** — no edge; IV doesn't matter | SPY +0.041 ± 0.072 (26 trades, 2017–26 −0.009). Unfiltered +0.007 (2,105). By IV band SPY +0.014 / −0.002 / +0.004. Walk-forward OOS −0.014 to +0.017. |
| Bear call spread | high IV, downtrend | **Disagree** — loses in every regime | All filters negative (−0.02 to −0.25); worst at high IV (−0.087) and in uptrends. |
| Iron condor | high IV, VRP > 0 | **Disagree** — high IV is the worst condition | SPY −0.088 ± 0.096; by IV band +0.004 / −0.036 / −0.083. Best walk-forward (IWM, trend+VRP+contango) OOS +0.045 ± 0.098. |
| Iron butterfly | IV rank > 70 | **Disagree, drop it** | −0.09 to −0.31 at the brief's rule; −0.29 at high IV on SPY; negative in every filter. |
| Broken-wing condor | put skew rich | **Disagree** — skew adds nothing | SPY −0.021 ± 0.029 (261). Best walk-forward OOS +0.025 ± 0.055 (SPY), +0.041 ± 0.079 (IWM). |
| Put spread after a selloff | SPY week < −2% | **Not on monthlies** | 30-DTE version −0.084 to −0.098 with targets/stops; too few 2010–16 trades for walk-forward. The weekly SPXW version (S13, lesson 24) is a different trade. |
| Bull call spread | low IV, uptrend | **Disagree on IV** — if anything it works better at high IV | SPY +0.041 ± 0.093, QQQ +0.081 ± 0.112, IWM −0.092. By IV band SPY +0.043 / +0.017 / +0.119; IWM −0.076 / +0.032 / +0.180. None significant. |
| Bear put spread | low IV, downtrend | **Disagree, drop it** | −0.18 pooled; every filter negative. |
| Diagonal (PMCC) | uptrend | **Agree it's positive, but it's beta** | QQQ +0.131 ± 0.100 (533), both halves +; SPY +0.069 ± 0.087. It is a leveraged long call: the gain is the 2010–26 bull market, not a regime edge. |
| Calendar | low IV | **Agree on direction**, no edge | SPY by IV band +0.025 / −0.013 / −0.247 (the one clear IV effect); still ≈ 0 at low IV. |
| FOMC strangle | event | **Disagree** — loses | −0.05 to −0.12; 2020 the only big year. |
| Volatility breakout straddle | RV < IV-min | **Disagree** — loses | −0.04 to −0.07, CIs exclude zero for SPY/QQQ. |
| Long-vol hedge overlay | always | **Expensive insurance** | −0.25 to −0.49R per trade; −8.5%/yr alone; pays in 2020 and 2025 only. |

**The critique's points, answered by data:**
- **(a) IV direction, tested both ways.** The textbook "sell premium when IV is high" is **not supported** for 30–60 DTE index spreads 2010–26: credit structures are flat (bull put) or worse (condor, fly, bear call) at high IV rank and at VIX > 25. The map's "buy debit spreads when IV is low" is **not supported** either: bull calls did better after IV spikes (mean reversion of price, not of IV). Only calendars behave as theory says. So the critique was right that the map's logic was unproven, but its own fix (flip to selling high IV) also fails here. High IV usually means a selloff, and what matters is the price path, not the premium.
- **(b) Bull call below the 200-day.** Against-trend bull calls: +0.064 (422) vs with-trend +0.032 (1,641). Not worse; difference inside the CI. Neither the map nor the critique is supported. Treat trend as irrelevant for this structure.
- **(c) Priority and conflicts.** Settled in the rule table below: the blackouts first, then "no positive expectancy → no trade".
- **(d) Missing specs.** Given in full in section 4 for every structure tested.
- **VIX vs IV rank.** Same answer from both (VIX bands and IV-rank bands point the same way in every structure). Governance: **IV rank of the underlying decides; VIX is only a market-wide crash flag** (VIX > 30 or VIX/VIX3M > 1 = backwardation → no new short-premium trades). Backwardation is the one filter with a large effect: condors −0.057, flies −0.231 pooled vs −0.015 / −0.095 in contango.
- **IV vs RV (VRP) and events.** VRP > 0 vs < 0 changes bull puts by +0.012R and condors by −0.001R: far inside the CIs, so by the lab rule it is **not added as a filter**. FOMC blackout: bull puts +0.016 vs +0.007 unfiltered, also inside the CI. Kept as a risk rule (it costs nothing), not as an edge.

## 2. Today's regime (as of Thu 17 Dec 2026 close)
| Measure | Value | Source |
|---|---|---|
| SPY close | 719.14 (+3.2% on the day, Nvidia rally); after hours 713.8 | Robinhood quotes/historicals |
| SPY vs 200-day MA | 735.65 → **2.2% below** (50-day 742.93) | Robinhood historicals |
| SPY 5-day change | +2.2% (from 703.50 on 10 Dec) | Robinhood |
| VIX | 20.38 (1 month ago 25.46; peak 35.89 on 20 Nov) — falling | Robinhood index quotes |
| VIX IV rank / percentile (1y) | 30.8 / 77.3 | computed from Robinhood VIX history |
| VIX vs VIX3M | 23.77 vs 24.51 on 16 Dec (ratio 0.97, mild contango); 17 Dec VIX3M **not verified** | Cboe/Robinhood |
| SPY realized vol | RV10 27.1%, RV20 30.4%, RV30 29.7% | computed from Robinhood daily closes |
| SPY implied vol | ~17% (Jan 29 2027 ATM: call 15.8%, put 18.2%) | Robinhood option quotes |
| VRP (IV − RV20) | **≈ −13 pts (negative)** | above |
| Events next 30 days | Fed hiked 25bp on 9 Dec to 4.00–4.25%; jobs 8 Jan, CPI 13 Jan, PPI 14 Jan; bank earnings 14–15 Jan; FOMC 26–27 Jan 2027 | federalreserve.gov, BLS, company calendars |
| SPY IV rank (own options) | **not verified** (no IV history for SPY options from Robinhood) | — |

## 3. Today's trades: **sit out**
- No structure has a positive walk-forward expectancy in this regime (downtrend, VIX mid-band and falling, VRP negative).
- Negative VRP means realized moves are bigger than option prices: the worst setup for selling premium, and debit spreads have no measured edge either.
- The S13 selloff trigger (SPY week < −2%) is off: SPY is up ~2% on the week.
- CPI/jobs/FOMC all fall inside a 30–45 DTE trade opened now.

## 4. Final rule table
Because nothing survives, this is a **risk table, not a profit table**: the only "trade" rows are paper-only candidates. Order = priority; a higher row overrides every lower one.

| Priority | Regime / condition | Action | Structure & legs | DTE | Width | Target | Stop | Other exit | Size |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Any planned trade would exceed 1% max loss, 5% total open, or 2% per underlying | **No trade** | — | — | — | — | — | — | — |
| 2 | VIX > 30, or VIX/VIX3M > 1 (backwardation) | **No new short-premium trades** (condor, fly, bull put, bear call) | — | — | — | — | — | Existing: close at 21 DTE as normal | — |
| 3 | FOMC, CPI or jobs report before the planned exit | **No new trades** (risk rule; no measured edge either way) | — | — | — | — | — | — | — |
| 4 | Default, every other regime | **Sit out: hold SPY (Bucket 1) / T-bills** | — | — | — | — | — | — | — |
| 5 (paper only) | QQQ above its 200-day | PMCC diagonal = leveraged long QQQ, *not an edge* | Buy 75Δ call ~95 DTE, sell 30Δ call ~30 DTE; roll the short each month | 95 / 30 | strikes by delta | none | none | close if trend breaks | ≤ 1% per trade = debit |
| 6 (paper only) | IWM or SPY above 200-day, VRP > 0, contango | Broken-wing iron condor (best walk-forward, +0.025 to +0.041R ± 0.06–0.08) | Sell 16Δ put / buy 6%-lower put; sell 16Δ call / buy 3%-higher call | 45 | put 6%, call 3% of spot | 50% of credit | 2× credit | 21 DTE | max loss ≤ 1% |
| — | Iron fly, bear call, bear put, FOMC strangle, vol-breakout straddle, monthly selloff put, standing long-vol hedge | **Never** (negative in every regime tested) | | | | | | | |

**Size at $50k:** 1% = $500 max loss. A single SPY 5%-wide spread (~$36 wide) risks ≈ $3,000+, so it doesn't fit. You'd need $5-wide SPY spreads, XSP (1/10 SPX, also 60/40 taxed), or IWM. The backtest used fractional contracts, which flatters small accounts. At $74k cash (Bucket 2): $740 max loss per trade, $3,700 open; no margin needed since every structure is defined risk.

## 5. Backtest tables
### Brief defaults (variant 0, the brief's regime), r per trade at φ 0.5 | 0.25 | 0.075 ± 95% CI
| Strategy | SPY | QQQ | IWM |
|---|---|---|---|
| Bull put 30Δ/5% 45 DTE, high IV + VRP + trend | +0.041 ± 0.072 (26) | −0.071 ± 0.178 (27) | +0.063 ± 0.078 (24) |
| Bear call | −0.076 ± 0.157 (28) | −0.091 ± 0.208 (21) | −0.054 ± 0.122 (35) |
| Iron condor 16Δ/5% | −0.088 ± 0.096 (54) | −0.057 ± 0.115 (47) | −0.056 ± 0.083 (59) |
| Iron fly ±5%, IVR > 70 | −0.308 ± 0.225 (69) | −0.094 ± 0.230 (75) | −0.148 ± 0.208 (55) |
| Broken-wing condor, skew | −0.021 ± 0.029 (261) | −0.035 ± 0.031 (244) | −0.010 ± 0.027 (228) |
| Selloff put spread 1%→2%, 30 DTE | −0.084 ± 0.129 (71) | −0.098 ± 0.096 (76) | −0.095 ± 0.105 (86) |
| Bull call 57.5Δ/30Δ 52 DTE, low IV + trend | +0.041 ± 0.093 (442) | +0.081 ± 0.112 (338) | −0.092 ± 0.126 (310) |
| Bear put | −0.045 ± 1.389 (5) | −0.282 ± 0.578 (11) | −0.156 ± 0.504 (38) |
| Diagonal (PMCC), uptrend | +0.069 ± 0.087 (564) | **+0.131 ± 0.100 (533)** | +0.018 ± 0.114 (461) |
| Calendar ATM 30/60, low IV | +0.025 ± 0.092 (333) | −0.021 ± 0.104 (260) | −0.057 ± 0.097 (256) |
| FOMC 20Δ strangle | −0.058 ± 0.219 (238) | −0.054 ± 0.203 (213) | −0.121 ± 0.204 (214) |
| Vol-breakout straddle | −0.066 ± 0.064 (250) | −0.073 ± 0.064 (198) | −0.039 ± 0.075 (182) |
| Hedge: 5%→15% OTM put spread, 60 DTE, monthly | −0.436 ± 0.883 (186) | −0.493 ± 0.748 (158) | −0.247 ± 0.975 (168) |

Cheaper fills (φ 0.075, the brief's assumption) add only +0.01 to +0.03R to most rows; the iron fly gains the most (+0.14 to +0.18R) and still stays negative on SPY. The +25% slippage test moves walk-forward results by ≤ 0.02R. **Slippage is not what kills these; the lack of edge is.**

### Halves, crisis years, best-3 removed (SPY, brief default)
- Diagonal QQQ: first half +0.145, second +0.123; +4.7R/yr, +2.5R/yr without the best 3 years; 2015 −8.6R, 2020 +6.6R, 2022 −0.8R.
- Bull call SPY: 2010–16 −0.011, 2017–26 +0.068; yearly sums swing −5.5R (2026) to +7.5R (2017).
- Condor SPY: negative in 2011, 2018, 2020, 2022.
- Hedge SPY: +11.7R in 2020, +5.6R in 2025; −9 to −12R in most other years.

### Walk-forward (fit 2010–16, test 2017–26 untouched; 4,236 combinations searched)
| Structure | Best OOS pick | OOS r ± CI (n) |
|---|---|---|
| Bull put | QQQ, IV rank mid, hold to expiry | +0.017 ± 0.174 (135) |
| Bear call | all IV low | −0.010 to −0.037 |
| Iron condor | IWM, trend + VRP + contango, hold | +0.045 ± 0.098 (205) |
| Iron fly | — | −0.04 to −0.51 |
| Broken-wing condor | IWM, trend + VRP + contango | +0.041 ± 0.079 (205) |
| Bull call | IWM, IV rank high | +0.157 ± 0.649 (60) |
| Diagonal | QQQ, VRP negative | +0.124 ± 0.210 (155) |
| FOMC strangle | SPY, VRP negative | +0.210 ± 0.707 (51) |
| Bear put / Calendar / Vol breakout / Hedge | — | all CIs straddle zero or negative |
| Selloff put (monthly) | none had 30 trades in 2010–16 | — |

No out-of-sample pick has a CI above zero. In-sample winners shrank by 70–100% out of sample (e.g. bull call SPY +0.56 → +0.04; iron fly IWM +0.25 → −0.51).

### Portfolios ($50k, 1%/5%/2% caps, natural fills)
| Book | CAGR | Max DD | After tax | Note |
|---|---|---|---|---|
| SPY buy & hold 2010–26 | 14.02% | 31.8% | 12.11% | dividends reinvested |
| Bull put alone (+T-bills) | 1.59% | 2.4% | 1.10% | T-bills alone ≈ 1.5% |
| Condor alone | 0.92% | 4.3% | 0.47% | below T-bills |
| Selloff put alone | 0.22% | 14.5% | −0.26% | |
| Bull call alone | 2.12% | 14.0% | 1.42% | |
| Hedge alone | −8.51% | 79.6% | −9.23% | |
| Same books on 100% SPY (margin) | 12.6–13.2% (hedge 8.1%) | 30.5–32.8% | 11.1–11.6% | understates by ~1.3–1.5 pts: SPY dividends left in cash in this mode |
| Same books on 90% SPY + 10% cash | 11.4–12.6% | 29.5–33.6% | 9.9–11.1% | same caveat |
| All 22 walk-forward picks, 2017–26 only | 1.27% alone (DD 12.1%) | | 0.51% | T-bills 2017–26 ≈ 2.6%; SPY 15.08% / 12.61% AT |
| Best single picks 2017–26 alone | BW condor IWM 2.97% (DD 1.3%), Diagonal SPY 3.38% (DD 2.4%) | | ≈ 2.1–2.4% | ≈ +0.3–0.8 pts over T-bills |

Correlation of monthly R between picks: mean +0.16; condor and broken-wing condor on SPY +0.98 (the same trade); iron fly vs bull call on IWM −0.41. Combining them doesn't help because none has an edge to diversify.

**Against the bar:** the $74k cash account would make ≈ $220–590/yr more than T-bills from the best book (before 35% tax), versus ≈ $10,400/yr from SPY at 14%. Nothing comes close.

## 6. Survivors and rejects
**Survivors (beat SPY after tax): none.**
Watch list (paper only, not a proposal):
1. **QQQ PMCC diagonal:** +0.131R ± 0.100, both halves positive. But it is long QQQ with leverage, so its edge is 2010–26 tech beta. As an overlay it adds equity risk you already hold. It isn't a reason to trade.
2. **Broken-wing / regular condor on IWM or SPY in trend + VRP > 0 + contango:** +0.03 to +0.05R out of sample, CI ±0.06–0.10. It might be real but too small to matter at 1% risk.

**Rejected, with reasons:**
- Iron fly: negative everywhere; worst at high IV.
- Bear call, bear put: negative in every regime; shorting an up-drifting index.
- Monthly selloff put: negative with targets/stops. The weekly hold-to-expiry version is S13.
- FOMC strangle, vol-breakout straddle: long premium loses on average; profits come from one year (2020).
- Calendar: ≈ 0 at low IV, −0.25 at high IV.
- Standing long-vol hedge: −8.5%/yr alone; costs ~4–5 pts/yr on top of SPY.
- Bull put with the brief's regime: too few trades (24–28), and the 2017–26 half is ≈ 0.
- Bull call: +0.04 to +0.08 on SPY/QQQ, −0.09 on IWM, CIs ±0.1; it's directional beta.
- Every regime filter: no filter moved expectancy by more than its own CI except backwardation (harmful to short premium). Lab rule: don't add a filter smaller than its CI.

## 7. Failure modes
- **Price path beats premium:** high IV arrives with selloffs, and short-premium structures lose on the move before they collect the "rich" premium (2011, 2015, 2018, 2020, 2022).
- **Gap risk inside 1% sizing:** defined risk caps the loss per trade, but the 5% cap fills up exactly when every short-premium trade loses together (correlation → 1 in a crash).
- **Overfitting:** 4,236 walk-forward combinations; about 5% will look significant by chance. In-sample stars shrank 70–100% out of sample.
- **Tax:** every option gain is short-term (35%), so an option book needs ≈ 4 pts/yr more pre-tax than SPY just to tie (lesson 23).
- **Integer contracts at $50k:** most SPY spreads can't fit 1% risk; real results would be lumpier than the fractional backtest.
- **Early assignment:** 7,576 simulated assignments; American ETF options get assigned around dividends and on deep-ITM shorts.

## 8. Data gaps and limits
- **Not tested:** DIA, the 14 sector/other ETFs, and the 50 most liquid stocks. One free-tier QC node runs ~20 minutes per pass for 3 symbols. Index ETFs showed no edge, so single names (with earnings gaps) are unlikely to rescue it, but that is a guess.
- **2008 not covered:** QC option data starts 2010. 2011, 2015, 2018, 2020 and 2022 are in.
- **Daily end-of-day quotes, weekly management:** intraday stops and targets aren't modelled; fills at the close.
- **QC quote quality:** bid > ask on some days (fixed by dropping them); 2,675 position-weeks had no mark; 3,762 synthetic quotes for strikes that left the chain.
- **FOMC dates 2010–20 typed from memory** (2021–26 verified from federalreserve.gov).
- **IV rank** uses our own 30-day ATM IV from the chain (52-week min–max), not a vendor series. SPY's current IV rank is not verified.
- **Portfolio "margin" and "90% SPY" modes leave SPY dividends in cash**, so they understate by ~1.3–1.5 pts/yr against the reinvested benchmark. The "alone" numbers (options + T-bills) are the clean comparison.
- **The brief's φ 0.075 fill** (mid minus 10–20% of the spread) is optimistic for 4-leg orders on IWM/QQQ monthlies; all headline numbers use the natural fill.
- **QC ToS:** exporting raw quotes from QC is no longer allowed, so everything was simulated inside the algorithm and only aggregates came out. Individual trades can't be re-examined outside QC.

## Every variant tried
13 structures × their versions (5 bull put, 5 bear call, 3 condor, 2 fly, 2 BW condor, 2 selloff, 3 bull call, 3 bear put, 1 diagonal, 1 calendar, 1 FOMC, 1 breakout, 1 hedge) × 1–3 exits = 82 instances × 3 symbols. Filters: 15 single and combined filters, 13 IV/VIX bands. Walk-forward search: 4,236 (version, exit, filter) combinations. Portfolios: 5 books × 3 modes + 22-pick combo + 22 single picks. Runs 1 and 3 (backtests 10bfcf16…, 53414e64…) were discarded: crossed-quote bug.
