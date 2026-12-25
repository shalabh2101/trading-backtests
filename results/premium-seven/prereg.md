# Seven premium-income candidates: rules and kill tests, fixed before any run (2026-12-25)

Source: the premium strategy survey (Dec 25). Sam chose "all seven, in ranked order". This file was committed before the first result was computed. Any later change is listed at the bottom with its reason.

Common: SPY total return is the benchmark. NJ tax: 35% short-term, 21.4% long-term, 26.8% on SPX 60/40; losses carried forward; everything liquidated at the end. T-bill interest taxed at 35%. Dividend tax and wash sales ignored for everyone. Costs: 5 bps per side on SPY, 10 bps on leveraged and volatility funds; options sell at bid, buy at ask, $0.65 a contract. Splits: two halves, without the best 3 years, one-day delay, and a no-signal control.

## 1. Oversold-day SPY tilt
- IBS = (close - low) / (high - low) of SPY. Add extra when IBS < 0.2, remove when IBS > 0.8.
- **Primary (no margin):** 80% SPY + 20% reserve; the reserve goes into UPRO on the signal, T-bills otherwise. UPRO before June 2009 is synthetic, calibrated to the real fund.
- Variants: 90/10 UPRO, 80/20 plain SPY, and the literal "100% SPY + 50% borrowed" at T-bill + 1% (needs margin, so for information only). Thresholds 0.1/0.7, 0.2/0.8, 0.3/0.9.
- Fill: same close (primary, optimistic: IBS has to be read minutes before the close), next open, next close.
- Controls: the same average leverage held constantly; the same holding pattern shifted to random days (500 shuffles).
- **Kill if** the after-tax result is below the constant-leverage control, or either half of 1993-2026 is below it, or the next-open fill removes the edge.

## 2. At-the-money S&P put spread when RSI(14) < 35
- **Free screen:** S&P 500 daily closes from 1951. Wilder RSI(14) < 35 at a close. Is the S&P higher 10 trading days later more often than in all 10-day windows? One position at a time; also every signal day. Split 1951-88 and 1989-2026, and 2012-26 alone. **Kill if** the up-rate is not above the base rate, judged on the full sample and both halves.
- **QuantConnect only if it survives:** SPXW, 10-point spread, short strike nearest the index, 14 days left (10-18), bid/ask. 50% profit target, no stop, else held to expiry. One position at a time. Variant: no profit target. Controls: same spread every two weeks with no signal; S13's trigger (> 2% down week) with the same spread. Overlay: 10% of equity at risk on 90% SPY.
- **Kill if** the no-signal spread does as well, or it adds nothing beyond S13.

## 3. SVXY only when VIX < VIX3M
- 90% SPY + 10% sleeve. Sleeve in SVXY at the close when VIX < VIX3M, else T-bills. SVXY before 28 Feb 2018 is rebuilt at today's half strength (0.5 x its daily return). Rebalanced to 10% each January and at every entry.
- Variants: 5% and 20% sleeves, SPY instead of T-bills when off, next-close fill, VIX/VIX3M < 0.95 and < 0.90. Controls: always in SVXY; the opposite signal.
- **Kill if** the 10% sleeve does not beat the same 10% left in SPY after tax, February 2018 included.

## 4. Bond, gold, silver, oil and gas funds (TLT, GLD, SLV, USO, UNG)
- Each month, the standard monthly closest to 40 days (30-50). Put spread: short 20-delta put, long 10-delta put. Condor: the same plus short 20-delta and long 10-delta calls. Held to expiry; assignment risk ignored. The call side is also scored alone.
- **Trend removal:** subtract entry net delta x the fund's move from each trade.
- **Kill if** the pooled put spread or condor is not above zero after bid/ask, or the trend-removed result is not above zero. Control: SPY, same structure.

## 5. Single-stock cash-secured puts
- First trading day of each month. US stocks above $1B and $10, top 500 by dollar volume, delisted names included. Put nearest 25 delta (20-30), 28-60 days, annualized yield (bid / strike x 365 / days) at least 24%. Held to expiry.
- **Kill if** the puts earn less than holding the same stocks at the same delta, or less than SPY puts of equal risk. Control: the same puts with no yield screen.

## 6. Covered calls on high-volatility stocks
- Same universe and dates. Calls nearest 27.5 delta (25-30 target), one week (5-9 days) and one month (28-45). Score the call alone, as % of the stock price, by realized-volatility group.
- **Kill if** the call leg loses money after bid/ask on the most volatile group.

## 7. Earnings calendars
- Last close before the report. Sell the at-the-money call in the first expiry after the report (within 9 days), buy the same strike about 30 days later (20-45). Close the next morning after the report, all four fills at bid/ask. Stocks above $2B and $20, top 500 by dollar volume.
- Filter: front IV at least 1.3 x back IV, and the implied move at least 1.2 x the average of the last 4+ earnings moves. Control: every event, unfiltered.
- **Kill if** the average trade after four fills is not above zero, or the filtered trades are no better than the unfiltered ones.

## Changes after this file was committed
- 1: added a QuantConnect check that reads the signal at 3:45, 3:55 and 3:58 pm.
- 2: added a 5-day hold to the free screen. The kill test was applied as a judgment call: the difference is slightly positive but far inside the noise.
- 4: data starts in January 2012 on QuantConnect, not 2010.
- 5 and 6: about 100 names a month drawn at random from the top 500, with more weight on volatile names. Weekly calls were sampled once a month.
- 7: capped at 40 events a day. Added a noon exit, each filter alone, a stricter IV ratio (1.6x) and a tight-quotes group.
