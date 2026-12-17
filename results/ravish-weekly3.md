# Options With Ravish — weekly three-trade income system (SPY) — QuantConnect, 2012–2026 (2026-12-17)

Algorithm: `quantconnect/ravish_weekly3_qc.py` (QC project "Claude - Ravish weekly 3", run by Claude). Parser: `analysis/ravish_parse.py`. Trades: `qc_ravish_weekly3_trades.csv` (1,355 trades, 9,370 orders).

**Rules used** (the source gives structure, not numbers; simple defaults from the card's backtest spec). All three trades open every Friday 10:30 ET on SPY weeklies, 2% of the account at risk on each:
- **A. Put credit spread:** ~18-delta short put, 7 DTE, long put 1% lower; exit at 50% of credit or expiry.
- **B. Put broken-wing butterfly:** center 1% below SPY, narrow wing 0.5% above, wide wing 1% below (his 25/50 SPX points scaled); credit only; exit at 50% of max profit or expiry.
- **C. Double calendar:** put and call calendars one expected weekly move out; sell 7-day, buy 14-day; exit at +25% of debit or the day before the short options expire.
- Fills at bid/ask (the card's "half the bid-ask on every leg"), IB fees.

**Two problems found in the run, and how the numbers below handle them:**
1. One Feb 2020 butterfly lost 32x its max: after the crash one leg fell outside the option strikes the test followed and could not be closed with the others (a test bug; the filter is now widened in the code).
2. Losing trades were closed on expiry day at bid/ask, which sometimes cost more than the trade's defined max loss (53 trades). Settling at expiry would cost exactly the max.
3. **Margin rejections (seen by Sam during the run):** 155 trades never opened because QuantConnect's margin model rejected them: 132 double calendars (it charges the short weekly like a naked option and doesn't credit the longer-dated long), 18 butterflies, 5 spreads. 6 closing orders on open trades were also rejected, which led to expiry exercise, stock positions and 65 forced 'Margin Call' liquidations. In a Robinhood account with spread approval these are defined-risk trades and would not be rejected. Effect: the per-trade numbers below use only trades that opened and closed normally (about 24% of calendars are missing, for reasons unrelated to market direction); the raw account result is distorted by the margin calls and is not used.
→ The table caps every loss at its defined maximum (−1R): the **most favourable fair reading**. The raw account result was −85% (−12%/yr).

| Leg (loss capped at −1R) | Trades | Win rate | Per trade (95% CI) | 2012–18 | 2019–26 |
|---|---|---|---|---|---|
| A. Credit spread | 540 | **94%** | **+0.000R ± 0.016** | −0.004R | +0.007R |
| B. Broken-wing butterfly | 389 | 59% | **−0.101R ± 0.041** | −0.117R | −0.089R |
| C. Double calendar | 426 | 37% | −0.051R ± 0.062 | −0.109R | −0.010R |
| **All three** | 1,355 | 66% | **−0.045R ± 0.024** | | |

- **At 2% risk per trade the system loses about 8% of the account a year** even with the loss cap, and lost money in 13 of 15 years (only 2020 and 2026 positive).
- **A 94% win rate with zero edge.** The credit spread wins almost every week and gives it all back in the losing weeks: exactly what its price implies (lessons 13 and 20).
- **The butterfly is the clear loser** (significantly negative in both halves). It rarely reaches its profit target (8 of 389) and mostly runs to expiry.
- **The calendar works only in a sudden crash:** +12.6R in 2020, negative in almost every other year (−0.09R per trade excluding 2020). It is crash insurance, and it costs money in normal weeks.
- **Bid/ask matters as much as the edge:** four-leg weekly structures pay the spread on 6–8 fills a week. At mid prices B and C might be near zero, but nothing here turns positive at a realistic fill.
- Worst week: 24–28 Feb 2020. The legs did not offset in the crash week; the calendar only paid off later in March.
- The credit-spread stop variant was not run: with A at exactly zero over 540 trades, a stop changes how the losses arrive, not the edge (S3 and QQQ ladder tests). SPX's 60/40 tax treatment only helps a strategy that makes money before tax.

**Verdict: Failed.** No leg beats T-bills, let alone SPY. The ">80% win rate" claim is true for the credit spread (94%) and meaningless: the trade is priced to break even.

**Fixed rerun (2026-12-17), stopped early at Sam's call:** margin model off and the strike filter widened, so all trades could open. By Oct 2013 the account was at $83,334 (−16.7% in under two years, $8,060 of fees), the same path as the first run at that date. The fixes didn't change the early result, so the rerun was stopped rather than spend another ~3 hours confirming it.

## When does each leg work? (analysis/ravish_env.py, 2026-12-17)
Trades joined with market conditions (Robinhood VIX and SPY daily data). Mean R per trade, losses capped at −1R.

| What happened during the trade week | Credit spread | Butterfly | Calendar |
|---|---|---|---|
| SPY fell more than 2% | −0.25R | **−0.80R** | **+0.17R** |
| SPY flat or up | +0.04 to +0.05R | +0.05 to +0.08R | −0.08 to −0.13R |
| VIX rose more than 2 points | −0.18R | −0.62R | +0.18R |
| VIX fell | +0.04 to +0.05R | +0.04 to +0.05R | −0.14 to −0.15R |

| Known at entry | Credit spread | Butterfly | Calendar |
|---|---|---|---|
| VIX < 15 / 15–20 / 20–25 / 25+ | −0.01 / +0.01 / −0.02 / +0.04R | all −0.07 to −0.14R | −0.10 / +0.03 / −0.11 / −0.01R |
| VIX ÷ realized vol ≤ 1 / 1–1.25 / 1.25–1.5 / > 1.5 | +0.02 / +0.01 / −0.00 / −0.02R | all negative | −0.10 / +0.04 / −0.08 / −0.09R |
| SPY above its 200-day | +0.00R | −0.09R | −0.05R |
| Above 200-day and VIX > 1.25x realized (a PS-01-style filter) | −0.01R ± 0.02 (293 trades) | | |

- **Nothing known at entry picks the good weeks.** VIX level, implied-vs-realized vol and trend all leave the legs at about zero or negative.
- **What decides the result is what happens after entry:** the spread and butterfly win in calm or rising weeks (about 7 in 10) and give it back in sharp drops; the calendar is the mirror image. The legs are opposite bets that cancel each other's profits while each pays the bid/ask.
