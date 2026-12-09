# Multi-asset trend mix (long or cash only) — QuantConnect results

Algorithm: `quantconnect/trend_mix_qc.py`. Blend test: `analysis/blend_core_satellite.py`.
Assets: SPY, EFA, IEF, TLT, GLD, DBC; cash slice SHY. Monthly rebalance. Daily data 2007-06 to 2026-09, IB fees + 5 bps slippage, dividends included.

## Run A — Faber rule: each asset 1/6 if above its 10-month average, else SHY

QC backtest: *Measured Light Brown Chimpanzee*.

| Metric | Trend mix | SPY |
|---|---|---|
| Annual return, pre-tax | **5.3%** | 10.7% |
| Max drawdown | **8.8%** (Mar 2023) | 55.2% (Mar 2009) |
| Sharpe | 0.80 (daily, our calc) / 0.32 (QC) | 0.61 |
| 2008 | **+12.3%** | −38.3% |
| 2022 | −6.4% | −18.4% |
| Daily correlation with SPY | **0.28** | 1 |

Worst years: 2022 −6.4%, 2015 −4.1%, 2012 −2.9%, 2018 −2.0%. Best: 2025 +17.4%, 2008 +12.3%, 2020 +11.2%.

### Blended with SPY (rebalanced yearly)

| Trend share | Return/yr | Max drawdown | Sharpe | 2008 |
|---|---|---|---|---|
| 0% (SPY) | 10.66% | 55.2% | 0.61 | −38.3% |
| 10% | 10.29% | 49.6% | 0.64 | −33.3% |
| 20% | 9.87% | 43.8% | 0.67 | −28.2% |
| 30% | 9.41% | 37.9% | 0.71 | −23.2% |
| 50% | 8.38% | 26.1% | 0.80 | −13.1% |
| 100% | 5.25% | 8.8% | 0.80 | +12.3% |

- 80/20 vs SPY over rolling 5-year windows: −1.6 pts/yr at the median (range −3.5 to +2.2).
- Unlike the breakout sleeve (correlation 0.78), this one genuinely diversifies: each 10% moved in costs ~0.4 pt/yr of return but cuts ~6 pts off the worst drawdown.
- Tax: monthly switching realises mostly short-term gains and bond income is taxed as ordinary income, so in a taxable account the after-tax return is well below 5.3%. It belongs in a tax-advantaged account if anywhere.

**Verdict: not a return booster, but a real risk reducer.** It does not add profit to SPY (fails the goal of the 20% sleeve). It is the first strategy that clearly lowers drawdown per unit of return given up, so it is a Bucket 1 allocation question (like SPY + gold, lesson 11), for the quarterly review with the advisor — not a Bucket 2 trading strategy.

## Open check
- Is the trend rule doing the work, or just owning six asset classes? Needs a static 1/6 control (always hold all six, rebalance monthly). Lesson 6 predicts the rule mainly cuts drawdown.
- Run B (12-month momentum, risk-weighted) not run yet.
