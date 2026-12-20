# Weekly-checked SPY condor, symmetric vs put-skewed (Sam's variants A–F), real prices

*2026-12-20, asked by Sam (his script, built on `highvix_condor_qc.py`). QC project 41330128, backtest 85f4480014290593d54bbe9d6119d964, code `quantconnect/asym_condor_qc.py` (commit 64c41b0). An earlier run (c8e042cf…) had a bookkeeping bug (end-of-day mark ran twice a day, doubling years and T-bill interest); trade results were identical, only CAGR/overlay figures changed. Period Mar 2010 – Dec 2026, ~16.4 years.*

**Verdict: FAILED. Every variant loses money per trade; none comes close to SPY.** The symmetric condor (A) and the put-skewed ones (B, C) lose about 0.06R a trade, which at 5% risk is −4%/yr with a ~50% drawdown. The best two are the put spread only in an uptrend (E, −0.007R) and B's put leg alone (−0.008R): break-even. RSI/Bollinger skew (F) adds nothing. VIX-high filter (D) leaves 25 trades, too few to judge, still negative.

## Rules (Sam's, unchanged except hourly checks)
Entry check every Monday (first trading day of the week), one position per variant; standard monthly expiry nearest 35 DTE (25–50); short strikes by Black-Scholes delta from quote mids; $5 wings; exits at 50% of credit, at 3× credit to close, or 21 DTE; max loss 5% of equity; sell at bid / buy at ask on open and close, $0.65 per contract. **Deviation:** hourly bars, so exits are checked hourly instead of every 30 minutes. All variants run side by side as virtual books in one backtest (one QC run instead of six; logs only aggregates).

## Results (R per trade ± 95% CI; CAGR; drawdown)
SPY total return: **14.58%/yr, DD 33.7%**. 90% SPY + 10% T-bills (the overlay's baseline): 13.35%/yr, DD 30.5%.

| Book | Trades | R/trade ± CI | Win % | 1st half / 2nd half | Without best 3 yrs | Alone, cash at 0% | Alone, cash in T-bills (DD) | Overlay on 90% SPY (DD) |
|---|---|---|---|---|---|---|---|---|
| A 16/16 every week | 246 | **−0.058 ± 0.025** | 55 | −0.017 / −0.100 | −0.073 | −4.06% | −2.65% (38%) | 9.07% (35.6%) |
| B 25Δ put / 8Δ call | 263 | **−0.060 ± 0.028** | 58 | −0.009 / −0.116 | −0.079 | −4.54% | −3.17% (43%) | 8.40% (37.7%) |
| C B, skip downtrend | 239 | −0.061 ± 0.029 | 59 | −0.010 / −0.121 | −0.081 | −4.15% | −2.84% (40%) | 8.65% (37.4%) |
| D C + VIX top half | 25 | −0.071 ± 0.100 | 60 | −0.045 / −0.118 | −0.115 | −0.53% | 1.01% (6%) | 12.86% (35.0%) |
| E put spread, uptrend only | 274 | −0.007 ± 0.018 | 72 | +0.006 / −0.021 | −0.016 | −0.58% | 0.92% (8%) | 12.57% (34.4%) |
| F RSI/%B skew, uptrend | 209 | −0.050 ± 0.027 | 57 | −0.019 / −0.091 | −0.069 | −3.00% | −1.63% (26%) | 9.87% (34.7%) |

### Checks
- **Wednesday entries** (same rules, day shifted): Aw −0.075, Bw −0.052, Cw −0.050, Dw −0.059 (16 trades), Ew −0.006, Fw −0.041. Same ranking, same sign.
- **Each leg of B alone:** 25Δ put spread −0.008 ± 0.017 (356 trades, break-even); 8Δ call spread **−0.032 ± 0.014** (171 trades, reliably negative; 529 weeks skipped because the 8Δ call paid < 5% of width). The call side is pure drag (lessons 2, 15, 27).
- **Halves:** every condor is near zero in 2010–18 and clearly negative in 2018–26.
- **Test-bug checks:** no trade lost more than its defined risk (worst −1.00R), no trade beat its max gain, 0 exits on missing quotes, ≤ 4 exits per book capped at the wing width.

### Yearly R (sum per year)
| | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 | 25 | 26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | −0.5 | +0.2 | +0.4 | −0.4 | −0.0 | −0.6 | −0.2 | −0.1 | −2.9 | −1.0 | −1.8 | −1.0 | −1.2 | −1.8 | −1.8 | −0.5 | −1.0 |
| B | −0.8 | +0.2 | +0.4 | +0.3 | −0.5 | −0.6 | +0.5 | +0.5 | −2.2 | −0.4 | −2.3 | −0.9 | −2.4 | −2.5 | −1.3 | −1.5 | −2.4 |
| E | −0.4 | +0.1 | +0.4 | +0.3 | +0.0 | −0.1 | +0.2 | +0.8 | −0.5 | +0.5 | −1.4 | +0.4 | −0.7 | −0.5 | −0.2 | +0.4 | −1.2 |
| F | −1.4 | +0.1 | +0.4 | +0.1 | −0.3 | −0.6 | −0.0 | +0.1 | −1.1 | +0.1 | −2.4 | −0.1 | −1.5 | −0.6 | −1.1 | −0.9 | −1.2 |

## In dollars at Bucket 2 size ($74k)
- Variant B alone: about −$3,400 a year, with a ~55% drawdown at 5% risk per trade.
- Best variant (E) as an add-on to 90% SPY: 12.6%/yr vs SPY 14.6% → about −$1,500 a year before tax versus just holding SPY, and −$600 a year versus 90% SPY + T-bills. SPY after tax is about 12.6%; E is below that before tax.

## Why it fails, and what differs from lesson 27
- Lesson 27 (same 16Δ condor, SPY/QQQ/IWM, held or managed at end of day) found managed condors slightly negative and a held 20Δ put spread positive (+0.036R). Here the put spread is break-even: the managed exits (2× credit stop checked intraday, 21-DTE exit) cut the put side's edge, the same finding as lessons 3, 24 and 27. The ranking Sam's model screen found (put-skewed least bad, RSI adds nothing) holds, but on real fills the whole ladder is below zero.
- With one position at a time and ~15 trades a year at 5% risk, even the +0.036R best case from lesson 27 would make ~2.7%/yr. The structure cannot reach SPY in a cash account.
