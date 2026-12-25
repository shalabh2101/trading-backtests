# Seven premium-income candidates, tested in ranked order (started 2026-12-25)

Rules and kill tests were committed first: `results/premium-seven/prereg.md`. Raw outputs are in `results/premium-seven/`, scripts in `analysis/premium_seven/`, the QuantConnect engine in `quantconnect/premium_seven_qc.py` and `quantconnect/ibs_tilt_intraday_qc.py`.
Data for 1-3: daily OHLC and adjusted closes from the public repo alm0421/alm0421, to 24 Dec 2026.

## 1. Oversold-day SPY tilt: real bounce, fails the bar
80% SPY + 20% reserve that goes into UPRO when SPY closes in the bottom 20% of its range, out in the top 20%. After NJ tax:

| | 1993-2026 | 1993-2009 | 2010-2026 | Worst drawdown |
|---|---|---|---|---|
| SPY | 9.9% | 6.7% | 12.3% | -55% |
| Tilt, trade at the same close | 11.2% | 9.0% | 12.9% | -48% |
| Tilt, trade at the next open | 10.6% | 8.6% | 12.3% | -50% |
| Tilt, trade at the next close | 9.9% | 7.1% | 12.2% | -56% |
| Same average leverage held constantly | 9.5% | 6.4% | 11.9% | -55% |

(The 1993-2009 column ends 7 Jan 2010.)
- Not killed by its own tests: it beats the constant-leverage control in both halves, also at the next open, and beats all 500 time-shifted copies of its own pattern.
- The bounce is real: the day after a signal SPY makes +13.0 bp against -0.4 bp on other days (difference 13.5 +/- 5.4), more than half of it overnight.
- But the lead is fading and fill-dependent. Pre-tax excess over SPY since 2010: +1.8 +/- 3.1 points a year at the same close, +0.7 +/- 2.0 without 2020. At the next open it ties SPY after tax since 2010.
- 20 bps per side on UPRO instead of 10 would also remove the after-tax lead since 2010.
- 56-60 trades a year, all short-term. UPRO before June 2009 is synthetic, so 1993-2009 is modelled.
- Without the best 3 years the pre-tax lead over constant leverage falls from 2.8 to 1.1 points a year.
- **Intraday check** (QuantConnect minute data, real UPRO, 4 Jan 2010 to 25 Sep 2026, QC project 41649716), signal read before the close, after tax:

| Signal read at | Pre-tax | After tax | Drawdown | Pre-tax lead over SPY a year | Without best 3 years |
|---|---|---|---|---|---|
| 3:45 pm | 15.0-15.3% | 12.5-12.7% | -32 to -34% | +1.1 | -0.4 |
| 3:55 pm | 16.0% | 13.2% | -29% | +2.1 | +0.2 |
| 3:58 pm | 17.1% | 14.0% | -24% | +3.0 | +0.7 |
| The close itself (not tradable) | 17.2% | 14.0% | -23% | +3.0 | +0.2 |
| SPY | 14.2% | 12.7% | -34% | | |

- At 3:45 pm the signal agrees with the closing signal on only 81% of days (85% at 3:55), and the after-tax lead is gone. The result moves by 1.3-1.5 points a year depending on which of the last 15 minutes is used. By lesson 31's rule that is not a tradable edge.
- 2020 alone supplies about half of it (41% vs 18% at 3:58 pm). Yearly t-statistics are 1.1 to 1.9 before tax.
- **Verdict: fails the bar.** The bounce after a weak close is real, but the after-tax gain needs a trade in the last two minutes of about 58 days a year and leans on 2020.
- Other variants (90/10, plain SPY reserve, 50% borrowed, other thresholds) are in `c1_output.txt`.

## 2. At-the-money S&P put spread when RSI(14) < 35: failed the free screen
S&P 500 up 10 trading days later, one position at a time:

| | After the signal | All windows | Difference |
|---|---|---|---|
| 1951-2026 (343 signals) | 60.1% | 59.0% | +1.1 +/- 5.2 |
| 1951-1988 | 58.5% | 57.6% | +0.9 +/- 6.8 |
| 1989-2026 | 62.3% | 60.3% | +2.0 +/- 8.2 |
| 2012-2026 | 62.5% | 63.8% | -1.3 +/- 13.6 |
| One day late, 1951-2026 | 57.1% | 59.0% | -1.8 +/- 5.2 |

- Judgment call: the point estimates sit 1-2 points above the base rate, so a literal reading of the kill test is not failed. The gap is far inside the noise, disappears a day later and is negative since 2012, so it is treated as no edge.
- After the signal the average move is bigger (+0.59% vs +0.35%), but an at-the-money 10-point spread is paid on direction, not size.
- The video's 49 wins in 54 trades come mostly from the 50% profit target: it needs about 70% wins to break even.
- Added after the screen, not pre-registered: a 5-day hold, because the video holds about a week. Same answer: -1.9 +/- 4.3 points over 1951-2026, -4.2 before 1989, +6.9 +/- 12.0 since 2012. The recent years look better, but not beyond noise (`c2_screen_5day.txt`).
- **Not tested:** real option prices. QuantConnect was not run because the screen failed.

## 3. SVXY only while VIX < VIX3M: failed
Oct 2011 to Dec 2026, 10% sleeve on 90% SPY, half-strength SVXY throughout, after tax:

| | CAGR after tax | Worst drawdown |
|---|---|---|
| SPY | 13.59% | -33.7% |
| Sleeve with the signal | 13.61% | -31.9% |
| Same, one day late | 13.23% | -32.2% |
| Always in SVXY | 13.80% | -35.8% |
| Opposite signal (control) | 11.84% | -35.0% |

- Since the February 2018 redesign: 11.72% vs SPY 11.94%. The second half is 12.75% vs 12.78%.
- The signal added nothing over simply always holding SVXY. SVXY alone all the time fell 76%.
- February 2018 is flattering here: VIX closed 1.6% above VIX3M on Friday 2 February, one trading day before the crash, and the sleeve stepped out. The half-strength fund would have lost 51% over the next two days.
- 2008 is not covered: SVXY data starts in October 2011.

## 4. Premium on TLT, GLD, SLV, USO and UNG: failed
Standard monthlies about 40 days out, 20/10-delta, held to expiry, bid/ask fills, Jan 2012 to Sep 2026 (QC project 41649857). R = profit / maximum loss. "Trend removed" subtracts entry delta times the fund's move.

| | Trades | Net R | Trend removed | At mid prices | Halves (to 2018 / from 2019) |
|---|---|---|---|---|---|
| Put spreads, 5 funds | 814 | -0.004 +/- 0.027 | -0.022 +/- 0.021 | +0.022 | -0.036 / +0.025 |
| Call spreads, 5 funds | 824 | -0.050 +/- 0.024 | -0.038 +/- 0.018 | -0.030 | -0.034 / -0.064 |
| Condors, 5 funds | 785 | -0.053 +/- 0.032 | -0.054 +/- 0.032 | -0.013 | -0.065 / -0.042 |
| SPY put spreads (control) | 193 | +0.044 +/- 0.031 | +0.014 +/- 0.021 | +0.047 | +0.044 / +0.044 |

- Put spreads by fund: GLD +0.039 +/- 0.043 (-0.011 once gold's rise is removed), TLT 0.000, SLV -0.010, USO -0.014, UNG -0.046. No fund is reliably above zero, and none beats SPY.
- Every call side and every condor is negative.
- Both kill tests are failed, so no portfolio was built. Diversifying across these funds spreads a zero edge.
- Data starts January 2012 on QuantConnect, not 2010. 46 put trades in UNG were lost to missing strikes or no credit.

## 5. Cash-secured puts on single stocks: failed
First trading day of each month, Jan 2012 to Aug 2026 entries, 25-delta puts, 28-60 days, held to expiry, bid/ask. Universe: top 500 US stocks by dollar volume above $1B and $10, delisted names included, about 100 a month drawn at random with more weight on volatile names. Result per put, % of the cash used:

| | Puts | Net | Minus the same stock at the same delta | Wins | Halves (to 2018 / from 2019) |
|---|---|---|---|---|---|
| YouTube screen (yield 24%+) | 4,323 | +1.17 +/- 0.78 | +0.23 +/- 0.43 | 79% | +0.59 / +1.38 |
| Below the screen | 13,134 | +0.14 +/- 0.45 | -0.13 +/- 0.29 | 83% | +0.30 / -0.04 |
| No screen (control) | 17,457 | +0.40 +/- 0.46 | -0.04 +/- 0.27 | 82% | +0.34 / +0.45 |
| SPY puts | 176 | +0.58 +/- 0.34 | +0.15 +/- 0.24 | 91% | +0.58 / +0.59 |

The per-put averages are weighted by trade, so they lean on 2020-22, when many stocks pass the screen. As a cash-secured portfolio with equal money each month and T-bill interest (`c5_portfolio.txt`):

| Feb 2012 to Aug 2026 | Pre-tax | After NJ tax | Worst drawdown |
|---|---|---|---|
| Screened stock puts | 6.3% | 4.1% | -31% (monthly results only) |
| SPY puts, same delta | 6.4% | 4.1% | -16% (monthly results only) |
| SPY held | 14.7% | 13.1% | -34% (daily) |

- The screen earns the same as SPY puts with twice the drawdown. At equal risk it is 0.59 points a trade worse (+/- 0.59). That fails the second kill test.
- The first kill test is passed only within noise (+0.23 +/- 0.43). The 90% win rate claimed is 79% here, on puts held to expiry.
- **Not tested:** early profit-taking, rolling, or picking stocks by judgment. Drawdowns are understated because open puts are not marked between months.

## 6. Covered calls on high-volatility stocks: failed
Same stocks and dates, 27.5-delta calls. Call leg alone, % of the stock price per trade:

| | Weekly (5-9 days) | Monthly (28-45 days) |
|---|---|---|
| Most volatile fifth | -0.57 +/- 0.46 (1,650) | -0.99 +/- 0.61 (4,475) |
| Same, entry delta removed | -0.20 +/- 0.30 | -0.44 +/- 0.31 |
| Most volatile fifth at mid prices | -0.38 | -0.57 |
| Least volatile fifth | -0.14 +/- 0.13 (306) | -0.51 +/- 0.26 (949) |
| SPY | -0.21 +/- 0.15 (140) | -0.32 +/- 0.25 (168) |

- The call leg loses money in every volatility group, at both expiries, in both halves, even at mid prices. The most volatile stocks are the worst place to sell calls, not the best.
- 79% of calls on the most volatile fifth finished as winners, and they still lost: the worst single call cost 344% of the stock price.
- Weekly calls were sampled once a month, not every week. Only names with a listed weekly could be tested.
- The published edge needs daily hedging. Hedging only at entry was tested; daily hedging was not.

## 7. Earnings calendars
Running on QuantConnect.
