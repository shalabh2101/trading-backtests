# Backtest learnings (living doc)

*Started 2026-12-02. Updated after every batch of results. Pulls together the YouTube-strategy backtests (batch 1, items 1–8), the QuantConnect real-price confirmations, and the earlier tests (CAR/DMA, ETF trend, S3/S8/S9 premium, condition map). The per-strategy numbers live on each Strategy Library card. This doc is about **why** they failed and **what changes because of it**.*

## Scoreboard so far
- **One candidate has beaten SPY after tax:** pure momentum (queue item 2, QuantConnect rerun 2026-12-13, lesson 19) — promising, not proven. Everything else (21 strategies and overlays, incl. value + quality, the S3 VIX gate, Ravish's weekly three-trade system and weekly CSP / covered call / wheel income, regime-switching option hybrids, a monthly defined-risk regime playbook) failed. Second candidate: weekly put spreads as an overlay on 90% SPY (lesson 24): after a >2% down week (S13, fixed rerun: 18.6% vs 15.0%/yr, drawdown 34% vs 32%) or every week (run B: 17.8% vs 15.0%/yr, drawdown 35–38% vs 32%) — thin but real, part of it is leverage.
- **Earnings drift / PEAD swing (lesson 34, 2026-12-20):** failed. Beats random earnings trades by ~6.6 pts/yr but only ties SPY since 2013 before tax, ~4 pts behind after tax.
- **Asymmetric weekly SPY condor (Sam, lesson 36, 2026-12-20):** failed. Six variants (16/16, 25Δ/8Δ, trend, VIX, RSI/Bollinger, put-only) all lose or break even per trade on real fills (−0.06R to −0.007R); best as an overlay trails SPY by 2 pts/yr.
- **RateTQ (Reddit, lesson 35, 2026-12-20):** reproduced exactly (58.8%/yr 2010–25, 43.8% after tax vs SPY 12.8%), but the lead over plain TQQQ is 4 crash years, it was designed on the same data, and 2000–02 survival depends on one setting (−44% to −98%). Not proven; sleeve-sized at most.
- **SOXL puts 50% below the price (UP Vibe, lesson 37, 2026-12-23):** failed. 99% wins, 0.9%/yr with a 37% drawdown vs T-bills 1.6% and SPY 14.3%.
- **SOXL puts in a "good market" only (lesson 38, 2026-12-23):** failed. All six filters do worse than no filter; both crashes began with every light green.
- **Seven premium-income candidates (lessons 39–45, 2026-12-25):** all failed. Oversold-day SPY tilt (12.5–12.7%/yr after tax at 3:45 pm vs SPY 12.7%), RSI<35 S&P put spread (free screen only), SVXY with a VIX-curve signal (ties SPY), put spreads and condors on TLT/GLD/SLV/USO/UNG (no edge), single-stock cash-secured puts (4.1%/yr after tax vs 13.1%), covered calls on volatile stocks (the call leg loses), earnings calendars (−46% per trade on real fills).
- **Tax-light funds (lesson 46, 2026-12-25):** nothing passes. SPMO held since 2015: 14.95% after tax vs SPY 12.07%, but t 1.0 and behind without its best three years; other momentum funds average zero. SPY + trend funds 11.4% vs 12.3% since 2010; quality, value, low volatility, small value and bond stacking all trail; GDE (gold) is too young and fails the 1975–92 model.
- **Leveraged trend timing (lessons 30–31):** 3x S&P 500 above its 200-day: +6 pts/yr pre-tax over 1951–2026 but only +0.5 pt after tax from 1971, 47–63% drawdowns, and a walk-forward pick loses to SPY. Not a Bucket 2 trade; possibly a tax-free-account idea. The guest's TQQQ version failed (94% drawdown).
- **Closest calls:**
  - Pure momentum, local engine (superseded by the QC rerun): beat SPY before tax (16.2% vs 13.7%), lost after tax (11.8%), with a 52% drawdown.
  - ~~High-VIX iron condors (S9)~~: positive in the model, **negative on real prices** (lesson 15).
  - SPY + gold at equal risk: better return per unit of risk than SPY, but a lower return.

## The lessons

**1. If you can't name who pays you, there's probably no edge.**
The indicator-first ideas (CPR + Supertrend, 50-EMA pullback, VCP proxy, 400-DMA, CAR/DMA) all failed. Only ideas with a known payer came close: momentum (crash-risk premium) and selling premium after VIX spikes (volatility risk premium).
→ *Rule:* every queued strategy must state its counterparty and why they keep paying before it's tested.

**2. Bearish premium on SPY/QQQ loses in an up-drifting market.**
Bear-call side of CPR: −$21 per spread on real prices (puts −$3). S8 call spreads: negative in every variant. The condition map found QQQ call spreads lose in almost every condition since 2017.
→ *Rule:* no standalone directional short calls or call spreads on indexes. Call wings only inside a neutral structure.

**3. A stop can't be judged by splitting trades into "stopped" and "not stopped". (Corrected 2026-12-03.)**
First reading: in the 2DTE butterfly, trades with no stop hit averaged +$185 and stopped ones lost, so I blamed the stop. That was **hindsight selection**: the trades where no stop fired were, by definition, the calm weeks.
The real test, rerunning **without** the stop, was worse:
- No stop: **−$40.82 ± $35.08 per butterfly** (48.1% wins vs 55.7% needed).
- With stop: −$19.61.
The 2-day ATM structure itself has negative expectancy on SPY. The stop was cutting losers short, not causing them.
→ *Rules:*
- Test a stop only by rerunning with and without it, never by comparing stopped and unstopped trades.
- Prefer wings for defined risk, but they don't create an edge.

**3b. Early management can destroy a premium structure. (Added 2026-12-06.)**
Monthly SPY iron butterfly with tastytrade management (in at ~45 days, out at 21 days or 25% profit): **−0.278R ± 0.091 per trade**, 29% wins against 68% needed, losses in every year. Holding the same structure to expiry: −0.15R (minute data).
An at-the-money butterfly's time decay comes in the last weeks; exiting at 21 days keeps the movement risk, gives up the decay, and pays the bid/ask on 8 legs instead of 4.
→ *Rule:* a management rule (profit target, time exit) is a structural change and must be backtested on its own, never assumed to "reduce risk".

**4. Win rate means nothing without the break-even win rate.**
Every credit strategy "won" 57–67% of the time and still lost, because it needed 63–70%. The guests quote win rates; the payoff ratio decides.
→ *Rule:* always report win rate next to break-even win rate.

**5. Tax and turnover are the biggest single hurdle.**
Momentum: 99% of gains short-term; 16.2% before tax became 11.8% after. Swing strategies hold 26–76 days, so everything is taxed at the short-term rate.
→ *Rules:*
- An active stock strategy needs roughly a 4–5 pt/yr pre-tax edge over SPY to break even after tax.
- For options, check Section 1256 (SPX/XSP options: 60% long-term) before SPY.

**6. Trend and regime filters reduce risk; they don't add return.**
- Momentum regime filter: cut drawdown, cost about 3 pt/yr.
- Vol-target trend rule: cost 1–3 pt/yr.
- 400-DMA switch: tied constant exposure.
- Earlier ETF trend test: same pattern.
→ *Rule:* judge a regime filter only on drawdown and kill-switch survival, never as a source of return.

**7. A signal must survive a real bear market.**
The 400-DMA "buy near the average" signal was excellent in 2009–26 and inverted in 2001–08 (−6.5% over the next 12 months, negative 62% of the time).
→ *Rule:* test across at least 2000–02 or 2008 wherever data allows. A post-2009-only result is "unproven", not "passed".

**8. Strategies built on Indian options don't transfer to SPY.**
Indian weekly index options had richer premiums and more retail buyers. SPY options are the world's deepest and most efficiently priced market. CPR and the 2DTE straddle both failed in the US.
→ *Rule:* Indian options-selling strategies get Low prior unless they state a mechanism that also exists in US markets.

**9. Discretionary methods can't be backtested, only their mechanical skeleton.**
VCP and harmonic/demand-zone setups lose as mechanical proxies. That proves the skeleton has no edge, not that the trader has none.
→ *Rule:* a strategy with judgment steps is "not testable" for the automated system until the judgment is written as rules.

**10. Model-priced options tests screen; real prices decide.**
- CPR: the proxy said −$11.8; real prices −$9.2. Close.
- 2DTE: the proxy said −$79; real prices −$19.5. Right sign, 4× too pessimistic; short-dated IV is richer than VIX × 0.85.
→ *Rule:* the proxy can reject an idea. Any option strategy that might be adopted, or that's near break-even, must be confirmed in QuantConnect.

**11. Diversification is the one "free lunch" found.**
SPY + GLD at equal risk with no trend rule: 8.4% after tax with a ~20% max drawdown, against SPY's 11.5% and 46%.
→ This is a Bucket 1 allocation question for the quarterly portfolio review, not a trading strategy.

**12. Claimed results need a haircut.**
Every guest claim tested has come in far below its claim (CPR claimed ~70% profitable weeks; real prices gave 57% winning trades and a loss). Published edges also decay (McLean & Pontiff: 58% lower after publication).
→ *Rule:* halve claimed returns before comparing them with SPY, and treat unverified claims as hypotheses.

**13. Mechanical index put-selling (naked-put-style) has no edge after costs, with or without a stop.**
Laddered QQQ put credit spreads (Naresh Kusunam), real prices 2018–2026:
- 30Δ/30 DTE with a 2x-credit stop: 1.1%/yr, +$1 ± 20 per spread, 24.7% drawdown.
- 15Δ/90 DTE with the stop: −0.7%/yr, −$17 ± 13 per spread.
- 30Δ/30 DTE with no stop: −3.2%/yr, 55% drawdown (kill switch would have fired Dec 2018).
The stop doesn't create an edge (it fills at 1.3–1.5x the credit, not 1x), but removing it turns a flat strategy into a large-drawdown one. Laddering spreads the entries; it can't fix a negative per-trade edge.
→ *Rule:* stop testing variants of "sell index puts on a schedule." Any new premium-selling idea must bring a *condition* that changes the odds (a volatility spike, an event, a specific stock), not a new delta, DTE or ladder.
→ *Rule:* a 2x-credit stop on credit spreads realistically costs about 1.3x the credit in calm markets and more in fast ones; size with that, not 1x.

**14. A real per-trade edge isn't enough: it has to beat the index it replaces.**
52-week-high breakout (Navy Ramavat), survivorship-free top-1,000 US stocks, 2007–2026:
- 20% trailing stop: 6.9%/yr; 30% stop: 8.2%/yr; SPY 11.0%/yr. After tax ~7.1–7.6% (30% stop) vs ~10%.
- Mean trade +16.5% ± 7% with the 30% stop (wins 43% vs 24% needed): the first statistically clear positive edge in the queue.
- Why it still lags: an equal-weighted 50-stock book is also a bet on the average stock, which trailed the mega-caps that drove SPY (2019–21, 2023–25). The top 10 trades made 61% of P&L.
- Looser stop = longer holds = more long-term gains: trend-following can be tax-efficient, unlike premium selling.
→ *Rule:* judge a stock-selection strategy against SPY at the portfolio level, not by its win rate or mean trade.
→ *Rule:* for trend/breakout ideas, test wider stops first; tight stops cut the few big winners the edge depends on.
→ *Tested (core + satellite):* 80% SPY + 20% breakouts gave 10.45%/yr vs SPY 10.96%, drawdown 53.5% vs 55.2%, same Sharpe. Correlation with SPY is 0.78, so a weaker strategy in the same market just dilutes the index.
→ *Rule:* a satellite only earns its place if it beats the core on its own, or has low correlation (below ~0.5) with it.

**15. After a volatility spike, the call side is the danger, not the put side.**
High-VIX SPY iron condor (S9), real prices 2010–2026: −0.8%/yr, −$381 ± $337 per condor, 50% wins vs 75% needed, 34 trades.
- Put spreads: +$5.6k (82% winners). Call spreads: −$16.6k (53% winners).
- Volatility spikes often mark bottoms (Dec 2012, Oct 2014, Nov 2016, Mar 2020); the rebound runs through the short calls.
- The model test said +$28/trade with 73% wins; real prices reversed it. Lesson 10 again: proxies screen, real prices decide.
→ *Rule:* no "neutral" call wings sold right after selloffs; after a spike, the only side with support is the put side.
→ *Rule:* a pattern found inside one backtest (here, put-side-only) is a new hypothesis and needs its own test with enough trades.

**16. Low correlation is what makes an add-on useful, and it buys safety, not profit.**
Multi-asset trend mix (SPY, EFA, IEF, TLT, GLD, DBC; each held only above its 10-month average), 2007–2026: 5.3%/yr, 8.8% max drawdown, +12.3% in 2008, correlation with SPY 0.28.
- Blends: 80/20 SPY/trend 9.87%/yr with 43.8% drawdown; 50/50 8.38% with 26.1% (SPY alone 10.66% with 55.2%). Sharpe rises from 0.61 to 0.80.
- Each 10% moved in costs ~0.4 pt/yr but cuts ~6 pts off the worst drawdown — the opposite of the breakout sleeve (correlation 0.78), which cost return and saved almost no drawdown.
- Monthly switching is tax-inefficient (short-term gains, bond income).
→ *Rule:* no long-only strategy found so far adds return to SPY; the useful add-ons trade return for much smaller drawdowns. Treat them as Bucket 1 allocation decisions (with the advisor, ideally in tax-advantaged accounts), not Bucket 2 income.

**17. Leverage raises return in a bull market; it is not an edge.**
SPY LEAPs sleeve (deep ITM ~18-month calls, 2x exposure), real prices 2010–2026: 23.1%/yr vs SPY 14.2%, drawdown 50% vs 32%, 2022 −43% vs −17%, weekly correlation 0.99, Sharpe 0.81 vs 0.90.
- 80% SPY + 20% sleeve: 16.2%/yr vs 14.2%, drawdown 34.9% vs 31.8% — behaves like ~120% SPY.
- It's the only test that beat SPY, and it did it by carrying more market risk in one of the best bull markets on record; 2008 isn't in the data.
- Tax detail matters: rolls held 363–364 days were all short-term. Roll after 367 days.
- 1x control: holding SPY through calls costs ~2.2 pts/yr. 2008 model estimate: the 2x sleeve loses ~55% in calendar 2008 and ~69% peak to trough (median start; up to ~80%); the 80/20 portfolio's worst drop goes from ~55% to ~57–60%. The model is optimistic vs real prices.
- Variants (real prices): 1.5x 18.1%/yr, drawdown 39%, same Sharpe as 2x. A 10-month-average "crash brake" (2x, cut to 1x below the average) gave 17.8%/yr with a 47.9% drawdown: it whipsawed 15 times, helped in 2020, not in 2022. The 2008 model had flattered it (one long clean downtrend).
→ *Rule:* a trend brake that sells and rebuys leverage monthly whipsaws in V-shaped markets; to cut leverage risk, lower the leverage instead.
→ *Rule:* separate "more exposure" from "edge". Leverage is a sizing decision for the whole portfolio, judged on worst-case loss (2008, 2022), not on bull-market returns.
→ *Rule:* QC equity curves can contain bad option marks; measure drawdowns on weekly closes and check spikes.

**18. One big yearly bet is a calendar lottery; check the switch date before believing it.**
Sector rotation (12-1 momentum, hold the #1 of 10 US sectors for a year), 2000–2026: January 8.8%, April 6.1%, July 10.1%, October 9.7% vs SPY ~8.4% — average +0.3 pts/yr, every version with a deeper drawdown (58–71% vs 54%), and no edge without its three best years. Adding countries, bonds, gold and a T-bill switch ("dual momentum"): yearly 8.0%, monthly 11.3% pre-tax but almost all short-term gains and −51% in 2008 (the 12-1 signal was too slow to step aside).
- A first January run showed 11.3%; most of that came from a bug (rejected buys left it in cash at lucky moments). Always check for rejected orders.
→ *Rule:* any strategy that makes a few large decisions must be rerun with shifted decision dates; if the result moves by several points, it's noise.
→ *Rule:* check every QC run for orders with status other than Filled before reading the result.

**19. Momentum is the first edge that survives every check — and it lives in the right tail.**
Pure momentum (top 15 by average 1/3/6/12-month return, hold until rank > 30), QuantConnect, survivorship-free:
- S&P 500 members 2010–26: 18.0%/yr (rebalance day 1), 17.6% (day 15) vs SPY 14.1–14.2%; after tax ~14.2–15.2% vs ~12.4–13.8%.
- 500 largest companies 2005–26: 17.7% vs 10.9%; after tax ~14.7–15.2% vs ~9.4–10.4%; but −52% in 2008 and a 65% max drawdown.
- The top 10 trades make ~85–104% of all profit (APP, PLTR, NVDA ×2, HOOD, SPOT, MRNA, TSLA…). Without the best three years it trails SPY; t-stats 0.8–1.5.
- My local engine was not inflated by missing delisted stocks (QC 20.5% vs local 16.2% for 2017–26).
- Adding a market filter to new buys (SPY above its 200-day average, breadth ≥ 50%), 2005–26: 16.4%/yr vs 17.5% unfiltered; 2008 −14% instead of −52%; max drawdown 41% instead of 65%; Sharpe 0.90 vs 0.70 (SPY 0.73). The cost was missing the 2009 rebound and 2023. Lesson 6 confirmed: the filter trades about 1 pt/yr for a survivable worst case. It does not protect against momentum's own slumps (the 41% drop was 2021–23).
→ *Rule:* a strategy whose edge is a few huge winners must never be cut short by tight stops or frequent filters (consistent with lesson 14), and must be judged over a decade, not a year.
- Out-of-sample 1999–2005 (dot-com), with the filter: 16.3%/yr vs SPY 1.9%, but entirely from 1999 (+196%). 2000–05 tied SPY (≈ −1%/yr each) with a 55% drawdown vs 46%. The filter missed the first leg of the tech crash (SPY stayed above its 200-day in 2000) and then blocked buys in 2001–02.
→ *Rule:* a market filter protects against broad bear markets, not against the collapse of the theme a momentum book is riding. Size for a 55% drawdown.
→ *Rule:* never put a drawdown stop measured from the peak on a right-tail strategy; it fires after the best years, near the bottom. Measure from the money put in.
→ *Rule:* if the live version uses a market filter, filter only **new buys**, never force sells; that keeps the right tail and still drains to cash in a broad crash.
→ *Rule:* "beats SPY in every version" is necessary, not sufficient; trial it small and live before sizing up.

**20. A filter has to beat its own noise, and a tiny edge confirmed is still tiny.**
S3 (Sam's live QQQ put spreads) on real QQQ option prices 2012–26: 85 trades, 87% wins, +0.025R per trade ± 0.039 (about +$37 a trade at full size), 0.6%/yr on the account at 5% risk per trade. A VIX-percentile gate (skip above the 85th) moved that to +0.038R by dropping 12 trades, well inside the noise; PS-04 (VIX > 35) fired twice in 15 years. The credit floor (15% of width) blocked 3 of 4 oversold days on real quotes.
→ *Rule:* don't add a filter whose improvement is smaller than its own confidence interval; fewer trades with the same edge is not an improvement.
→ *Rule:* judge a live strategy in dollars per year at real size, not win rate: 87% wins can still mean ~$150 a year.

**21. A factor that wins one decade and loses the next is a regime bet, not an edge.**
Value + quality screen (cheap P/E, high ROIC, EPS growth, small/mid caps, 1-year+ holds), point-in-time fundamentals 2003–26: 12.4%/yr vs SPY 11.5%, ≈ tie after tax. But 20.4% vs 7.3% in 2003–12 and 6.7% vs 15.0% in 2013–26. The 1-year minimum hold made almost all gains long-term, which fixed the tax problem and still left no edge.
→ *Rule:* split every long backtest into halves; if the sign of the excess return flips, there is no edge to trade, only a factor to tilt toward (a Bucket 1 decision).

**22. Stacking zero-edge trades doesn't make an edge, and weekly multi-leg trades are eaten by the spread.**
Ravish's weekly three-trade system on SPY (2012–26, 1,355 trades): credit spread 94% wins, +0.000R; broken-wing butterfly −0.10R; double calendar −0.05R (positive only in 2020). Together ≈ −8%/yr of the account at 2% risk per trade, even with every loss capped at its defined maximum. Paying bid/ask on 6–8 option fills a week costs about as much as any edge these structures could have.
→ *Rule:* test every leg of a "system" alone; if no leg is positive, the combination can't be.
→ *Rule:* for weekly multi-leg option trades, compare the entry credit/debit with the round-trip bid/ask cost before anything else.

**23. The put premium is real, but a cash account can't turn it into more than SPY. (Added 2026-12-17.)**
Weekly SPY cash-secured puts, covered calls, the wheel and put spreads, real bid/ask 2010–2026 (852 weeks, 31 variants, `results/weekly-income-csp-cc-wheel.md`):
- ATM cash-secured puts: +0.195% of collateral a week ± 0.088, the first clearly positive per-trade options edge in the lab. But 10.8%/yr vs SPY 14.1%; after NJ tax 7.0% (7.8% on XSP) vs 12.4%. Drawdown 19.5% vs 31.8%, Sharpe 1.23 vs 0.90.
- Further OTM: higher win rate (91% at 2% OTM, 95% at 3%), smaller drawdown, lower return (8.4%, 7.0%).
- Covered calls lose on the option leg at every strike (−0.02 to −0.07% a week): weekly calls are not overpriced in an up-drifting market. The wheel inherits both: ~10.5%/yr, 6.5–6.8% after tax.
- Put spreads at 2% risk: +0.03R ± 0.02, about T-bills.
- VIX > 20 and SPY > 200-day filters halve drawdowns and cost 2–5 pts/yr (lessons 6 and 20 again).
→ *Rule:* a fully cash-secured short put is a lower-risk equity substitute (about half of SPY's upside, most of its crash weeks), not an income edge over SPY. Judge it as a Bucket 1 risk choice, never as Bucket 2 alpha.
→ *Rule:* premium income is short-term income every year while SPY's gain is deferred and long-term; an income strategy needs about 4 pts/yr more pre-tax return just to tie.
→ *Rule:* weekly call selling on an index needs no more testing: no strike, filter or structure has made it positive.

**24. Regime-switching between option structures doesn't create an edge; one put-side pattern survives. (Added 2026-12-17.)**
30 weekly SPY structures x 6 entry-time features (VIX level, trend, last week's move, VIX rising, IV rank, VIX vs realized), real bid/ask 2010–2026 (`results/weekly-regime-hybrid.md`):
- Across ~500 regime cells, long options and call-side structures lose almost everywhere; only put credit spreads are positive (+0.02–0.03R unconditionally, held to expiry).
- 20 walk-forward hybrids (pick the structure with the best past record in the current regime, sit out otherwise): every CI includes zero; the best (IV rank) made 6.1%/yr, 4.8% after tax. Cells that looked strong in the full table faded when the choice had to be made from past data (VIX-level hybrids: +0.05R in 2010–17, −0.05R after).
- Selling a put spread only after SPY fell > 2% in a week: +0.10R ± 0.08 (1%→3% spread, 108 trades), positive in both halves. As an overlay on 90% SPY + 10% cash at 10% risk: 16.6%/yr, 14.1% after tax vs SPY 14.0%/12.4%, drawdown 33% vs 32%. All 16 trigger/spread variants positive; 18 of 32 runs beat SPY after tax (7 of 8 with the −2% trigger, 0 of 8 with −3%).
→ *Rule:* with hundreds of regime x structure cells, judge a hybrid only by its walk-forward result; a cell table finds about 5% false positives by construction.
→ *Rule:* weekly credit spreads should be held to expiry from the Friday close; early profit-taking (lesson 22's +0.000R) gave up the small edge that exists.
→ *Confirmed (fixed rules, real SPXW fills, 2012–26):* 17.5%/yr vs SPY 15.0%, drawdown 31.5% vs 31.1%, ≈ +1.5 pts/yr after tax; 64 trades +0.114R ± 0.099. But half the profit is 2020, and the overlay makes SPY's bad years worse (2018 −28% vs −11%, 2022 −27% vs −19%). Proposal S13 for a paper trial (`results/selloff-put-overlay-qc.md`).
→ *Rule:* an overlay that sells puts after drops adds risk exactly when the core is losing; judge it on its worst years, not only on max drawdown.
→ *Rerun with the early-assignment fix (2026-12-18):* S13 makes 18.6%/yr vs 15.0%, drawdown 33.8–34.4% vs 31.8%, ≈ +2.3 pts/yr after tax; 73 trades +0.133R ± 0.089; 2020 = 3.5R of 9.7R; 2022 −27.8% vs −18.5%. Still the better overlay version. The every-week version is fragile: on SPY weeklies with end-of-day natural fills it was −0.019R ± 0.022 (SIP-plan thread), while S13's trigger stayed positive (+0.047R).
→ *Rule:* when trade results ride on the next trade's tag, back-to-back trades lose their settlements, and those are the losers. Count matched vs entered trades before reading a win rate.
→ *Every week, no trigger (run B, QC SPXW 2012–26, fixed):* put spread 1%→3% below each Friday, 5% risk on 90% SPY: 17.8%/yr vs SPY 15.0%, max drawdown 34.8% (daily) / 37.8% (QC) vs 31.8%; ≈ +2 pts/yr after tax (estimate). 678 trades +0.027R ± 0.024, both halves positive (+0.021 / +0.031); 1.22R/yr, 0.50R/yr without the best 3 years. Bad years get worse: 2018 −13.8% vs −5.4%, 2022 −26.7% vs −18.5%. Equal-drawdown leveraged SPY (1.2x) makes ~16.3%, so about 1.5 pts/yr is more than leverage. Thin but real; `results/weekly-put-overlay-runB-qc.md`.

**25. A regime map for monthly defined-risk structures has no edge to switch between. (Added 2026-12-18.)**
13 structures (82 versions: bull put, bear call, condor, iron fly, broken-wing condor, selloff put, bull call, bear put, PMCC diagonal, calendar, FOMC strangle, vol-breakout straddle, long-vol hedge) on SPY/QQQ/IWM monthlies, real QC bid/ask 2010–2026, 150k virtual trades, 15 regime filters, 4,236-combination walk-forward (`results/regime-playbook.md`):
- No out-of-sample pick has a CI above zero; in-sample winners shrank 70–100%. Best: IWM broken-wing/regular condor in trend + VRP > 0 + contango, +0.04R ± 0.08–0.10.
- IV direction, tested both ways: credit structures are flat (bull put) or worse (condor −0.08R, fly −0.29R on SPY) at high IV rank; bull calls do better after IV spikes. Only calendars follow theory (better at low IV). VIX bands say the same as IV rank.
- VRP > 0, FOMC blackout and trend move expectancy by ≤ 0.015R, far inside the CIs. VIX backwardation is the one filter with a big effect, and it is harmful to short premium.
- Under 1% risk / 5% open the best book adds +0.3–0.8 pts/yr over T-bills; SPY made 14.0%/yr. The PMCC diagonal (+0.13R on QQQ) is leveraged beta, not a regime edge.
→ *Rule:* "sell premium when IV is high" is not a usable rule for 30–60 DTE index spreads: high IV comes with the selloffs that hurt them. Don't build IV-rank regime maps again without a new mechanism.
→ *Rule:* a 1%-risk options book can't beat SPY even with a real edge of +0.1R/trade; options belong as an overlay on the core or not at all.

**26. Routing the SIP through an options account costs money unless the trade itself has an edge. (Added 2026-12-18.)**
$1k biweekly into SPY 2012–26 ($384k in), SPY weekly-option end-of-day bid/ask, NJ tax (`results/sip-options-plan.md`):
- Plain SIP: $1.051M after tax (IRR 12.7%). SIP entered via weekly cash-secured puts (ATM or 2% OTM): −$6k. The premium offsets buying later and higher.
- Holding 10% as an options reserve with no trades: −$86k (cash drag). Plus a put spread every week: −$177k (−0.019R ± 0.022); run B's thin SPXW edge doesn't survive SPY end-of-day fills.
- Put spread only after a > 2% down week (S13 rule): +$86k (IRR +0.9 pts), but −$8k for a 2019 start, +0.047R ± 0.081, 2018 and 2022 worse than plain SIP.
→ *Rule:* never park SIP money as option collateral to "earn first, invest later". Collateral earns T-bills while SPY compounds. Options can only sit on top of a fully invested core.

**27. An iron condor is a put spread with a losing call spread attached. (Added 2026-12-18.)**
13 pre-set condor variants on SPY/QQQ/IWM monthlies, real QC bid/ask 2010–2026, ~2,100 trades each (`results/condor-upgrades.md`):
- Base 16Δ/16Δ condor, managed: −0.023R ± 0.011. Holding to expiry, moving risk to the put side, half-size calls and 10% wings each help by 0.01–0.05R. The all-upgrades combo (20Δ put / 8Δ call, 10% wings, skip backwardation, hold) is +0.026R ± 0.020, both halves positive.
- The 20Δ put spread alone, held: +0.036R ± 0.026, better than every condor.
- Leaning bearish below the 200-day (Sam's trend-skewed condor) is worse than always leaning bullish: +0.014R vs +0.025R held, −0.015R managed. Bounces in downtrends run over the close call.
→ *Rule:* on an up-drifting index, every unit of call-side risk costs expectancy. If premium is sold, sell puts; a call wing is a hedge you pay for, not income.
→ *Rule:* managed exits (2× stop, 21-DTE close, breach close) hurt defined-risk credit structures on monthlies too; hold to expiry unless a test shows otherwise.

**28. Long vol plus weekly put calendars is two losing trades, and "defined risk" breaks when the shorts are re-centred. (Added 2026-12-18.)**
Chirag Jain's Nifty system ported to SPY (buy 1 call + 4 puts ~50 DTE at the money, sell 3 weekly puts at ATM and ±1.2%, roll weekly; QC end-of-day bid/ask, `results/calendar-straddle-qc.md`):
- Every version loses per cycle: base −0.080R ± 0.092 (88 cycles, 28% wins), with his 15% target −0.067R, fixed strikes −0.29R, ~80 DTE longs −0.079R. Both halves negative in all of them.
- The legs alone: long straddle −0.077R, three put calendars −0.100R. Lesson 22 again.
- All-in sizing, as the guest does, wiped out the account in every version by 2015–2021.
- Re-centring the weekly shorts after a rally puts them above the long strike: collateral needs rise beyond what was reserved, and single cycles lost up to 1.44x their capital.
- Full 2010–26 rerun at 25% of equity per cycle: −20% to −33%/yr in every version (base −0.065R ± 0.054, 229 cycles). Positive only in 2018 (+55%), 2020 (+25%), 2022 (+11%): it is a long-volatility tail hedge with heavy carry, not income.
→ *Rule:* a "no-loss" multi-leg structure has defined risk only if every short strike stays covered by a long one at the same or a better strike; check the payoff after the adjustments, not only at entry.
→ *Rule:* an Indian calendar/straddle claim needs no new SPY test unless it names a mechanism beyond theta-vs-vega (lessons 8, 22, 25 and 28 all agree).

**29. A small, steady edge on a small risk budget is worth almost nothing in dollars. (Added 2026-12-19.)**
S13 (put spread after a >2% down week) vs a monthly 20Δ put spread opened every week, both as overlays on 90% SPY, SPY options with real QC bid/ask 2012–26, after NJ tax (`results/overlay-compare.md`):
- Monthly 20Δ every week: +0.041R ± 0.015 over 719 trades (a real edge), but +$1.0k/yr after tax at 1% risk from 2012, −$0.1k/yr from 2019, and the worst drawdown 35.7% vs SPY 31.8% (38.6% at 2% risk).
- S13: +$7.7k/yr after tax from 2012 ($565,564 vs $449,443 on $74k), drawdown 29.6%; but from 2019 only +$1.6k/yr and +0.031R ± 0.104. Most of its lead comes from 2014, 2015 and 2020.
- Running both is worse than S13 alone in all three scenarios.
- The Saturday-expiry fix changes the SIP + S13 result by −$4k on $1.13M: lesson 26 stands.
→ *Rule:* judge an option overlay by dollars per year and drawdown, not by whether its CI clears zero: an edge of +0.04R on 1% risk is about 0.04% of equity per trade.
→ *Rule:* don't stack a second premium overlay on S13; it shares the open-risk budget and adds drawdown without adding dollars.

**30. A trend filter on a leveraged index fund avoids volatility drag; it doesn't pick a better market. (Added 2026-12-19.)**
Implied Edge's "TQQQ above QQQ's 200-day average, else T-bills", QC daily closes 1999–2026 with leverage calibrated to the real funds, NJ tax (`results/tqqq-200dma.md`):
- Guest rule 2000–26: 12.1%/yr (10.1% after tax) vs SPY 8.3% (7.5%), but a 94% drawdown; 2000–13 −8.7%/yr vs SPY +2.8% (sign flip); without its best 3 years 2.5% vs 5.9%; 94 spells +10.4% ± 11.6%, the top 5 make all the profit. Real TQQQ 2010–26 (31%/yr, 56% drawdown) is leverage in a bull market.
- 3x S&P 500 (UPRO) above SPY's 200-day: 13.8%/yr (11.2% after tax), drawdown 56% vs SPY 55%, both halves ahead, survives trading a day late. But the 100- and 50-day versions collapse (6.7% and 2.3%/yr, ~90% drawdowns), without the best 3 years it only ties SPY, and with real UPRO since 2009 the drawdown was 52% vs SPY's 34% (2022 −40% vs −18%). Promising, not proven.
- A naive synthetic 3x fund (3 × return − financing − fee) overstated real TQQQ by 4.3 pts/yr and UPRO by ~4; real funds carry ~3%/yr more drag.
- The guest compared with 3x buy-and-hold (which went to zero in 2000–02), not with SPY, and started in 1986, so 13 bull years cushioned the crash.
→ *Rule:* calibrate any synthetic leveraged series to the real fund before using it outside the fund's life.
→ *Rule:* a parameter that works at one value and fails at its neighbours (200-day yes, 100-day no) is luck until shown otherwise; test the neighbours before believing the winner.
→ *Rule:* judge a leveraged strategy against SPY over a window that starts at a market top (2000 or 2007), never against the leveraged fund's own buy-and-hold.

**31. Leveraged trend timing has a pre-tax edge that taxes and implementation noise mostly erase. (Added 2026-12-20.)**
75 years of S&P 500 daily data (1951–2026), ~90 timing rules on 1x/2x/3x calibrated funds, NJ tax, walk-forward (`results/lev-timing-study.md`):
- 3x S&P 500 above its 200-day average: 17.2%/yr vs SPY 11.2% pre-tax, but 13.7% vs 10.8% after tax with a 63% drawdown; from 1971 only 11.0% vs 10.5% after tax. Adding "20-day volatility < 20%" cuts the drawdown to 47% at the same after-tax return.
- Picking the best rule from past data every 5 years made 9.4–9.9% after tax vs SPY 10.5% (1971–2026). The rules that looked best in 1971 (150-day, 100-day EMA) were not the ones that worked later.
- 16 implementation versions of the same rule (price or total-return signal, trade same day or next, 0–3% band) spread 5.9–12.4% after tax over 2000–26. Whipsaw timing, not the idea, decides any one decade.
- Dip-buying the 3x fund in uptrends fails (2.7–8.5%/yr). Nasdaq-100 at 3x has an 88% drawdown even with the filter.
→ *Rule:* a timing rule that switches ~6 times a year needs about a 3-pt pre-tax edge just to tie SPY in a taxable account; the edge here is real but mostly belongs in a tax-free account.
→ *Rule:* before trusting a switching rule, rerun it with small implementation changes (signal on price vs total return, one-day delay, a small band); if the result moves by more than its edge, the edge is not tradable.
→ *Rule:* when a study tests many rules, judge it by the walk-forward pick, not by the best row.

**32. Sector "dual momentum" is a drawdown filter, not a return edge; one SPY-or-T-bills switch does the same job. (Added 2026-12-20.)**
Sam's ETF Rotation Runbook v2 (top 3 of 11 SPDR sectors by 3/6/12-month average, 12m return must beat T-bills, buffer at rank 4, monthly), QuantConnect daily total-return data 2000–2026 (`results/etf-rotation-v2.md`):
- 8.6%/yr vs SPY 8.3% and equal-weight sectors 8.7%, max drawdown −32% (daily; −25.5% month-end) vs −55%. Passed all 7 of its own pre-set bars (MAR vs EW sectors, random-3 at the 97th percentile, 91% of 260 grid cells).
- No return edge: yearly excess vs EW −0.7 pts (t −0.4); since 2009 11.3%/yr vs SPY 16.6%; after tax ~5.6% vs SPY 7.1%. All of the benefit is 2000–02 and 2008; the worst drawdown (Covid 2020) came too fast for a month-end filter.
- The 12m-vs-T-bills filter is the whole effect (no filter: MAR ≈ EW). SPY-or-T-bills on the same rule: 8.4%/yr, −34%, MAR 0.25 vs the sleeve's 0.27.
- The 20% war chest (buy SPY at −10/−20/−30%) lowered portfolio return by ~1 pt/yr without reducing the drawdown.
→ *Rule:* a strategy judged against equal-weight sectors on MAR can "pass" with no edge, because any absolute-momentum filter beats a fully invested benchmark on drawdown. Always add the one-ticker version of the same filter as a benchmark.
→ *Rule:* a monthly rotation needs ~2 pts/yr pre-tax over SPY to tie it after NJ tax; a drawdown reducer belongs in a tax-free account or not at all.

**33. Money-flow gauges measure risk, not timing: acting on a risk-off reading lowers after-tax returns. (Added 2026-12-20.)**
Eight fixed "where is money flowing" gauges (US trend, sector breadth, cyclical vs defensive, credit, global breadth, safe havens, VIX term + yield curve; US vs world as context) summed into a 0–7 risk-off score, QC daily total-return data 2000–2026, NJ tax (`results/money-flow-gauges.md`, QC project 41304349):
- The score predicts **drawdown risk** well (chance of a >15% SPY drop within a year: 15% at score 0–1, 33% at 2–4, 41% at 5+) but not return: the 5+ months had the **best** average next-year return (+12.9% over T-bills), because high scores cluster near bottoms.
- SIP pacing (150/100/50% by score): −0.06 pts/yr after tax, worse than all 100 random shuffles of the same scores; 0 of ~30 variants reach +0.5.
- Lump-sum staging while the score is ≥ 3: median −0.7% of the sum after 3 years when it staged, won 43% of start months, −3.7% median in 2013–26. It did beat a blind 12-month DCA by a median +4.2%.
- LEAP gate (S11 sleeve only when score ≤ 2): −0.96 pts/yr vs LEAPs always, drawdown −59% vs −66%; gauge 1 alone did better than the composite.
→ *Rule:* a risk gauge that is right about drawdowns can still lose money as a deployment signal, because the same readings sit at the cheapest entry points. Test the money decision, not the forecast.
→ *Rule:* adding gauges to a count did not beat the simple trend gauge; before building a composite, show that it beats its best single input.
→ *Rule:* if money must be staged for comfort, stage it by a signal rather than a fixed 12-month schedule, but "all in now" is still the better default.

**34. Earnings drift (PEAD) is a real relative signal but no Bucket 2 edge: it sits on equal-weighted mid caps, which lag SPY since 2013. (Added 2026-12-20.)**
130k earnings events, top 1,500 US stocks, 2000–26 (QC, EODHD report dates, `results/earnings-drift.md`).
- Event study: the top 10% of earnings reactions beat SPY by only ~0.8% over the next 60 days after costs, CI includes zero; mid caps flip sign after 2012; ~0 without the best 3 years. Matches Martineau (2022): PEAD outside microcaps has been gone since ~2006.
- Portfolio ($74k, 20 slots, 60-day hold): 12.8%/yr vs SPY 8.2%, drawdown 45% vs 55%, ~8.7% vs 7.0–7.8% after tax. But 2013–26: 14.8% vs 14.9% pre-tax, ~9.9% vs ~14.2% after tax (≈ −$3k/yr at $74k). All of the lead is from 2000–12.
- A no-signal control (middle 10% of reactions, same mechanics) made 7.1%/yr: the signal adds ~6.6 pts/yr over random earnings trades in both halves, but the base (equal-weighted mid caps held 60 days) is far below SPY.
- SPY core + trades only when the reaction AND the EPS surprise are both extreme (~20 trades/yr): 9.9% vs 8.2% pre-tax, 17.9% vs 14.9% in 2013–26, but the lead is 2020 and 2026; without the best 3 years 9.9% vs 10.3%, after tax 6.8–8.0% vs SPY 7.0–7.8%.
- Exits instead of 60 days (15%/25% trailing, breakeven-then-trail; a plain 10% stop was worst at 7.7% after tax): after tax 8.9–9.3% vs SPY 7.0–7.8% overall and drawdown down to 36.5%, because trailing stops turn most gains long-term. But every exit trails SPY in 2013–26 by 3–7 pts after tax. The exit changes the tax and the drawdown, not the edge.
- Analyst estimate revisions could not be tested: no free point-in-time data (EODHD keeps only 7 days of consensus, backfilled; Estimize is paid).
→ *Rule:* always run a no-signal control with the same mechanics. A strategy can beat SPY over 25 years only because its base (small/mid, equal weight) did, and the signal's own value is the gap to the control, not to SPY.
→ *Rule:* a pre-2013 lead with a tie since is a size/style effect, not an edge; judge stock-picking strategies on 2013–26 separately.

**35. A leveraged fund that sidesteps a few crashes looks unbeatable in 2010–25; that is the bull market plus three or four lucky exits, not a proven edge. (Added 2026-12-20.)**
Reddit r/TQQQ "RateTQ": TQQQ or T-bills; new buys blocked when fed funds futures 9 months out price ≥ 50 bp of hikes, sell on QQQ 10/20 SMA cross while blocked, a −4% day or a −3-sd day. Rebuilt from free data (pyfedwatch ZQ settles to Sep 2023, alm0421 prices; `results/ratetq.md`, `analysis/ratetq/`).
- Reproduced exactly: 58.8%/yr, −42.5% DD, 31 buys 2010–25 (post: 58.82%, −42.51%, 31). After NJ tax 43.8% vs SPY 12.8%; 2000–25 (sim 3x) 27.8% vs 7.2% but an 89% drawdown (97% on clean futures data).
- Its lead over plain TQQQ is 2018, 2020, 2022 and 2026 alone. 2010–17 it trailed TQQQ hold (47.9% vs 51.7%); excluding 2020 and 2022 it trails (51.1% vs 55.8%). On 1x QQQ it beats QQQ by only 1.1 pts/yr.
- Neighbours hold in 2010–25 (most variants 45–62%/yr), but in 2000–02 the futures month alone swings the drawdown from −44% (10 months) to −98% (6–7 months). 2008 was dodged for the wrong reason. One day late: −12 pts/yr.
- The only unseen year, 2026, is unknown: +32% if the gate stayed open, −5% if blocked (TQQQ −2%). CME settles show it blocked in Dec 2026. Sam chose a paper-trial proposal anyway: S15 (`docs/S15-ratetq-sleeve-proposal.md`, 10% sleeve).
- As a 20% sleeve on SPY: 19.4% vs 12.8% after tax (2010–25), 11.9% vs 7.2% (2000–25) with DD −58% vs −55%.
→ *Rule:* for any timing rule on a leveraged fund, report its edge over the leveraged fund's own buy-and-hold year by year; if a handful of crash years make all of it, the rule is a crash bet with a sample of three or four.
→ *Rule:* a rule designed on 2003–25 must be shown surviving 2000–02 across its neighbouring settings, not at one; if survival depends on the setting, size it as if it will go to zero.

**36. Managing a condor with stops and a 21-day exit turns the put side's small edge into zero, and the call side is a steady loss. Skewing the strikes only picks how much you lose. (Added 2026-12-20.)**
Sam's weekly-checked SPY condor (monthly ~35 DTE, $5 wings, 50% profit / 3× credit stop / 21 DTE, 5% risk), six variants side by side on real bid/ask, Mar 2010 – Dec 2026 (`results/asym-weekly-condor.md`, QC project 41330128):
- Symmetric 16/16: −0.058R ± 0.025 (246 trades). Put-skewed 25Δ/8Δ: −0.060R; skip downtrend −0.061R; RSI/Bollinger skew −0.050R; VIX-high filter −0.071R (25 trades). Alone at 5% risk: −3% to −4.5%/yr with 40–55% drawdowns.
- Best: put spread only in an uptrend, −0.007R ± 0.018, and B's put leg alone, −0.008R. B's 8Δ call leg alone: −0.032R ± 0.014. Wednesday entries give the same ranking; every condor is near zero in 2010–18 and clearly negative after.
- As an add-on to 90% SPY the best variant makes 12.6%/yr vs SPY 14.6% (−$1.5k/yr at $74k) and trails 90% SPY + T-bills (13.35%).
- The model screen's ranking (put-skewed least bad, RSI adds nothing) held; its level did not. Real fills and intraday stops moved every variant below zero.
→ *Rule:* no managed SPY condors in Bucket 2, symmetric or skewed. If a put-premium trade is ever used, it is the held put spread (lessons 24, 27, 29), not a condor with stops.
→ *Rule:* a strike-skew or indicator filter can't rescue a structure whose legs lose on their own; test the legs first.

**37. Selling puts 50% below a 3x fund wins 99% of the time and still earns less than T-bills. (Added 2026-12-23.)**
UP Vibe's SOXL system (cash-secured puts 50% below the price on red days, ~30 days, three tiers, 50% profit exit, wheel with at-the-money calls), $74k, real bid/ask Jan 2012 to 24 Sep 2026 plus a modelled extension to 21 Dec 2026 because QC's SOXL data stops there (`results/soxl-put-wheel.md`, QC project 41480682):
- Full system 0.9%/yr with a 37% drawdown vs T-bills 1.6% and SPY 14.3%. To September, before the autumn 2026 crash, it was still only 2.9%/yr, and nearly half of that was interest on the cash.
- 180 puts, 99% wins, +0.32% of collateral ± 0.54%, worst −48%. One put on every red day: +0.16% ± 0.73% over 823 entries, about zero once autumn 2026 is added.
- All eight versions fail (−1.9% to 4.1%/yr). Strikes 30–40% below earn more until the crash and then lose a third or more; the protective puts cost more than the premium earned.
- Which version survived autumn 2026 (−40% to +16%) turned on one entry date.
→ *Rule:* for far-out puts, count crashes from every possible entry day, not by calendar month; SOXL halved within 21 trading days from red days in 8 different months, not 3.
→ *Rule:* always show interest separately. If a cash-secured strategy's return is mostly the T-bill rate, there is no strategy.
→ *Rule:* check the date of the last price bar in every QC run; data that ends before a crash makes a put seller look safe.

**38. A "good market" filter makes far-out put selling worse, because crashes start in good markets. (Added 2026-12-23.)**
Sam's follow-up to lesson 37: sell SOXL puts only when SOXX or SPY is above its 200-day, SOXX above its 50-day, VIX under 20, or combinations; six filters fixed in advance, real bid/ask 2012 to Sep 2026 plus the autumn 2026 estimate (`results/soxl-put-wheel.md`):
- No filter: +0.16% of the cash used per put. Every good-market filter: −0.02% to −0.27% to September, −0.30% to −0.58% with autumn 2026. SPY made +0.5% to +1.05% over the same days.
- All four lights were green on every red day from 14 to 21 February 2020 (VIX 14–17) and on 6 October 2026 (VIX 15), the entries behind the two worst losses.
- The filters removed the well-paid puts sold after falls and kept the poorly paid ones sold before them. The bad-market control (SOXX below its 200-day) made +1.34% ± 0.42%, but on 31 entry months, with no 2008, and below SPY after tax.
→ *Rule:* trend and VIX filters don't protect a put seller from the first leg of a crash; that leg starts while they are green.
→ *Rule:* always run the opposite of a filter as a control. If the "bad" half does better, the filter is removing the pay, not the risk.

**39. Buying SPY after a weak close works on paper and dies in the last fifteen minutes. (Added 2026-12-25.)**
80% SPY + 20% reserve that goes into UPRO after SPY closes in the bottom 20% of its day's range (`results/premium-seven.md`, section 1; QC project 41649716):
- The bounce is real: +13.0 bp the next day against -0.4 bp after other days, 1993-2026, in both halves. After tax 11.2%/yr vs SPY 9.9%, but that reads the signal and trades at the same close.
- With the signal read before the close (2010-26, real UPRO, after tax): 3:45 pm 12.5-12.7%, 3:55 pm 13.2%, 3:58 pm 14.0%, SPY 12.7%. 2020 supplies about half the lead, and at 3:45 or 3:55 pm nothing is left without the best 3 years.
- A trailing stop of 2-15% on the UPRO part made it worse in all 48 versions: 3% gave 6.5-11.2% after tax against 12.9% without a stop (2010-26, same close).
→ *Rule:* don't put a tight stop on a trade that buys weakness; it sells before the bounce it was bought for.
→ *Rule:* a signal that uses the closing price must be rerun with the signal read 15 minutes earlier and with a next-open fill. If the after-tax lead disappears, there is no edge to trade.

**40. An "oversold" S&P is not reliably likelier to rise in the next two weeks. (Added 2026-12-25.)**
RSI(14) < 35, S&P 500 daily closes 1951-2026, one position at a time (`results/premium-seven.md`, section 2): up 10 days later 60.1% of the time vs 59.0% for all windows (+1.1 ± 5.2 points), 57.1% if entered a day late, 62.5% vs 63.8% since 2012. The video's 49 wins in 54 trades is mostly its 50% profit target, which needs about 70% wins to break even. Failed on the free screen; real option prices were not tested.
→ *Rule:* before pricing an option trade that is a bet on direction, compare the signal's up-rate with the base rate on 50+ years of free daily data.

**41. Selling volatility only when the VIX curve is calm earns SPY's return, not more. (Added 2026-12-25.)**
10% SVXY sleeve while VIX < VIX3M, today's half-strength fund rebuilt back to Oct 2011 (`results/premium-seven.md`, section 3): 13.61% after tax vs SPY 13.59%; 13.23% with a one-day delay; behind SPY since the 2018 redesign (11.7% vs 11.9%). Always holding SVXY did slightly better than the signal. The February 2018 crash was dodged by one trading day and 1.6% on the ratio. 2008 is not covered.
→ *Rule:* for a crash-exposed sleeve, look at the signal on the days just before each crash; if it stepped aside by a hair, count the crash as a full hit when sizing.

**42. Other asset classes don't pay put sellers more than SPY does. (Added 2026-12-25.)**
Monthly 20Δ/10Δ spreads on TLT, GLD, SLV, USO and UNG, held to expiry, real bid/ask 2012-26 (`results/premium-seven.md`, section 4; QC project 41649857): put spreads -0.004R ± 0.027 (814 trades), call spreads -0.050R ± 0.024, condors -0.053R ± 0.032. SPY put spreads on the same dates: +0.044R ± 0.031. GLD's +0.039R is gold's own rise (-0.011R once removed).
→ *Rule:* diversify only edges that exist; five zero-edge markets make a smoother zero. Always subtract entry delta times the underlying's move before crediting a premium.

**43. A yield screen on single-stock puts buys more risk, not more pay. (Added 2026-12-25.)**
25Δ cash-secured puts, 28-60 days, top 500 US stocks incl. delisted, 17,457 puts 2012-26 (`results/premium-seven.md`, section 5): the YouTube screen (24%+ annualized) made +1.17% ± 0.78% of the cash used per put, of which only +0.23% ± 0.43% is left after subtracting the same stock at the same delta. As a portfolio with T-bill interest: 4.1%/yr after tax with a 31% drawdown. SPY puts made the same 4.1% with a 16% drawdown; SPY itself made 13.1%. Wins 79%, not the claimed 90%.
→ *Rule:* a high-yield put screen selects volatile stocks. Compare it with SPY puts at equal risk and with the shares at the same delta before calling the yield income.

**44. Covered calls on volatile stocks lose the most, not the least. (Added 2026-12-25.)**
27.5Δ calls, same stocks and dates (`results/premium-seven.md`, section 6): the call leg on the most volatile fifth lost 0.57% ± 0.46% of the stock price per weekly call and 0.99% ± 0.61% per monthly call; every volatility group and SPY were negative too, in both halves, also at mid prices. 79% of the monthly calls on the most volatile stocks won; the worst cost 344% of the stock price.
→ *Rule:* with lesson 23, call selling is closed for indexes and single stocks. A call sold against a stock Sam wants to keep is a cost, not income.

**45. The earnings-calendar premium exists at mid prices and the bid/ask eats it many times over. (Added 2026-12-25.)**
At-the-money call calendars the day before earnings, closed the next morning, top 500 US stocks, 14,154 events 2012-26 (`results/premium-seven.md`, section 7): +6.7% ± 1.0% of the price paid at mid prices, -45.5% ± 1.3% at real bid/ask, 11% wins, negative in every year. The filter (rich front IV, implied move above past moves) made -46.5%, no better. The tightest quotes still lost 25%; waiting until noon lost 35%.
→ *Rule:* before testing an idea with four fills on single-stock options, add up the half-spreads. If they exceed the mid-price edge, stop there.
→ *Rule:* never accept an options result quoted at mid prices.

**46. A fund wrapper fixes the tax problem, not the missing edge. (Added 2026-12-25.)**
19 factor and stacked funds bought once and held, after NJ tax (`results/tax-light.md`): only SPMO clearly led SPY over a long enough life (14.95% vs 12.07% a year since Oct 2015), and it kept nearly all of its pre-tax lead. But seven momentum funds average about zero, SPMO trails without its best three years, and a 99-year momentum model shows most of the edge before 1993 and little since 2010.
- SPY + trend-following looked best in a model (+4.2 points a year after tax since 1975). Built from real funds (50% SSO + 50% average trend fund) it made 11.4% vs SPY 12.3% since 2010.
→ *Rule:* a model of a strategy must be checked against every real fund that runs it, not the best one.
→ *Rule:* for momentum in a taxable account, compare the stock-picking version (S12) with simply holding a momentum fund.

**47. Momentum's lead over SPY is recent, and S12's was measured on the wrong universe. (Added 2026-12-25.)**
SPMO vs S12 vs SPY, same dates, after NJ tax (`results/spmo-vs-s12.md`, QC project 41662446). SPMO since Oct 2015: 14.9% vs SPY 12.0%, but level with SPY in the first half and behind without its best 3 years. S&P's own index history shows 7.2% vs 7.4% a year for 2006-16; a rebuild from S&P's rules agrees (4.6%). S12 as proposed: about 10.3% vs SPMO 14.6% and SPY 11.7% since Nov 2015, after falling about 32% from 25 Sep to 24 Dec 2026 and about 50% from its June high (last 3 months estimated).
- S12's headline numbers came from the 500 largest companies. On S&P 500 members, its actual universe, it trailed SPY after tax from 2010 (12.1% vs 12.4%) even before the fall.
→ *Rule:* test a proposal on the exact universe, day and filter it will trade. Change one of them and the evidence no longer applies.
→ *Rule:* before trusting a fund's lead, split the index provider's published 5/10/15/20-year returns into separate periods. It takes a minute and shows when the lead was earned.
→ *Rule:* QuantConnect hides the last 90 days. Extend any momentum result to today before reporting it.

## Screen for new YouTube strategies (before they enter the queue)
Score each card. **Any "no" on questions 1–3 puts it at Low priority.**
1. Counterparty named (risk premium, behavioural, or forced flow)?
2. The mechanism exists in US markets, not just India?
3. Fully rule-based (no "price-action common sense")?
4. Holds over a year, or uses 1256 contracts? If not, it needs a 4–5 pt pre-tax edge.
5. Not a directional short call on an index?
6. If it sells short-dated premium, risk is defined by wings rather than tight stops?
7. Testable across a bear market with available data?

## Data and engine traps (process)
- **Robinhood:**
  - Dividend-adjusted series is wrong (AAPL +13%/yr); use split-adjusted plus known yields.
  - Hourly history goes back less than a year.
  - About 140 delisted S&P names are missing.
  - About 40k bars per response.
- **QuantConnect:**
  - Send spreads as one combo order (separate legs get naked-margin errors).
  - Turn off early assignment **on every contract** with `add_security_initializer`. Setting it on the canonical option doesn't reach individual contracts. **This applies to European index options too (SPXW):** missed in the 2026-12-18 overlay runs, where the short leg was "assigned" at the prior close on expiry morning and one spread lost $0.9M against a $119k max loss. Check every run for "Simulated option assignment" orders.
  - Since 2026-12-18 QC's compiler rejects quote loggers (raw bid/asks in order tags) as a Terms of Service violation. Simulate inside the algorithm and log only trades and aggregates.
  - QC daily option quotes sometimes have bid > ask. They create impossible trades (a condor at +42R). Drop crossed quotes, skip entries whose opening spread exceeds the max loss, and check that no trade makes more than its own max gain (2026-12-18).
  - `TOTAL_RETURN` prices add dividends without reinvesting them; use `ADJUSTED` for a buy-and-hold benchmark (2026-12-25).
  - A daily bar's `end_time` is the next midnight; use the bar's start date for expiry-day settlement (2026-12-25).
  - Fast single-stock option runs: read the chain with `option_chain()` and ask history for hourly quotes on only the contracts picked. About an hour for 500 stocks, 2012–26 (2026-12-25).
  - Exercise records carry the strike as "price".
  - The free tier can't write to the Object Store.
  - The last 90 days are held back.
  - Rebuild trades from the orders and reconcile to account equity.
  - Combo closes on expiry day can be rejected (status Invalid); the spread is then exercised and the exercise rows can't be tied to a tranche when tranches overlap. Trust account-level P&L in that case.

## Open questions (update as results arrive)
- ~~2DTE butterfly without stops~~ **Answered:** worse (−$40.82 per butterfly). Item 8 is closed as Failed.
- ~~Monthly SPY iron butterfly~~ **Answered:** no edge in any variant (Cboe rules −0.15R, VIX filter no change, tastytrade management −0.28R). Closed as Failed.
- ~~Laddered QQQ short puts~~ **Answered:** no edge in any variant (lesson 13). Closed as Failed.
- ~~52-week-high breakout~~ **Answered:** positive per-trade edge, but 3 points/yr behind SPY after tax (lesson 14). Closed as Failed.
- ~~Momentum in QuantConnect with delisted stocks~~ **Answered:** yes — 17.6–18.0%/yr vs SPY 14.1% (2010–26), 17.7% vs 10.9% (2005–26), robust to rebalance day; edge concentrated in a few giant winners (lesson 19). Next: regime-filter run B and a small live trial decision.
- Value + insider buying with point-in-time fundamentals in QuantConnect.
