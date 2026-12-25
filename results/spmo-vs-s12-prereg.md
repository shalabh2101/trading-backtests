# SPMO vs S12 vs SPY: rules fixed before running (2026-12-25)
Question: does holding SPMO (S&P 500 momentum fund) beat SPY after NJ tax, and does it do S12's job with less work and tax?

**Known before writing this** (lesson 46): SPMO 14.95% vs SPY 12.07% after tax since Oct 2015, but 0.30 points a year behind SPY without its best 3 years (pre-tax), alpha t 1.0. So SPMO already fails check 3 below; the new evidence is S12 on the same dates and a rebuild of the fund before 2015.

**Data and method**
- QuantConnect daily prices, S&P 500 members on each date incl. delisted (from 2010), or the 500 largest US companies (from 1999).
- S12 exactly as proposed: average of 1/3/6/12-month returns, top 15, out below rank 30, market filter on new buys, sells on day 1 and buys on day 2 at the close, 10 bps a side. Rebalance on the 1st and on the 15th; also without the filter.
- S12 tax: 35% on gains held a year or less, 21.4% longer, losses netted and carried forward, paid each January out of the account; everything sold at the end.
- SPMO/SPY tax: bought once, dividends taxed yearly at 21.4%, sold at the end at 21.4%.
- SPMO rebuild ("clone"): S&P's published method. 12-month return ending one month before the reference date, divided by daily volatility, z-scored; top 100 with a 20% buffer; weight = market value x score, capped at 9% and 3x market weight; March and September. 0.13% yearly fee, 5 bps trading cost. Trusted only if it tracks SPMO on the overlap (correlation above 0.95, gap below 2 points a year).

**SPMO passes the bar only if** 1) ahead of SPY after tax over its life; 2) ahead in both halves; 3) ahead without its best 3 years; 4) worst drawdown no more than 5 points deeper; 5) ahead for at least 70% of start months held 5 years; 6) the clone is ahead of SPY after tax from 2000 to Oct 2015.

**S12 earns its extra work over SPMO only if** it is at least 1 point a year ahead of SPMO after tax on the same dates, for both rebalance days, in both halves, and without its best 3 years against SPMO.
All variants are reported.
