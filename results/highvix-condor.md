# High-VIX SPY iron condor (S9) — QuantConnect results

Algorithm: `quantconnect/highvix_condor_qc.py`. Parser: `analysis/qc_parse_condor.py`. Real SPY minute option quotes, 2010-03 to 2026-09.
Rules (run A = S9 from the model test): Monday check; VIX in the top half of its 252-day range; ~35-day monthly expiry; 16-delta short put and call, wings 2% beyond; take profit at 50% of credit, stop at 3x credit (lose 2x), else close at 21 days to expiry; one condor at a time; max loss 5% of equity.

## Run A — S9 rules

QC backtest: *Logical Light Brown Armadillo*. Trades CSV: `qc_condor_A_trades.csv`.

| Metric | Run A | S9 model test (2020–26) |
|---|---|---|
| Annual return | **−0.8%** (net −13.0% over 16.5 yrs) | — |
| Trades | 34 | 20 |
| Win rate / break-even | 50% / 75% | 73% / 36% |
| Mean per condor | **−$381 ± $337** (−32% of the credit) | +$28 per 1-lot |
| Max drawdown | 17.8% | — |

- Exits: 10 profit takes (+$483 avg), 2 stops (−$2,203), 22 time exits at 21 days (−$608 avg, −$13.4k total).
- **The loss is all on the call side:** put spreads +$5.6k (82% winners), call spreads −$16.6k (53% winners).
- Why: entries come right after volatility spikes, which is often near a bottom (Dec 2012, Oct 2014, Nov 2016, 23 Mar 2020). The market then rebounds hard and runs through the short call; at the 21-day exit the call spread is deep in loss. This is lesson 2 again — short calls on an up-drifting index lose — made worse by timing them after selloffs.
- The model test missed this because its 2020–26 sample was mostly one regime and it priced calls off VIX x 0.9 with no real skew/term structure.
- Only 34 trades in 16 years: the "top half of the 252-day range" filter rarely triggers after a big spike sets a high range maximum.
- Minor rule quirk: with monthly expiries only, an entry can land at 25 days to expiry and hit the 21-day exit within days (e.g. 23–27 Mar 2020).

**Verdict: Failed.** Negative per trade, with the confidence interval below zero.

## Not run
- B (hold to expiry) and C (no VIX filter): A already fails, and the failure comes from the call side, not the exit or the filter.
- Possible follow-up (data-mined from this run, so it would need its own clean test): **put credit spreads only after volatility spikes**, with weekly entries while VIX is high (several open at once) to reach 100+ trades. The put side made +$165 per trade before fees here (34 trades, ~0.3%/yr on the account) — directionally consistent with the condition map, but small.
