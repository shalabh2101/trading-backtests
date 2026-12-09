# region imports
from AlgorithmImports import *
import numpy as np
# endregion
"""
Simple trend-following mix across asset classes (long or cash only - fits a cash account).

Idea: hold each asset class only while it is trending up; park that slice in short-term Treasuries otherwise.
It is judged on how it COMBINES with SPY: the hope is low correlation with stocks and gains in crashes
(the way gold helped in lesson 11), not beating SPY on its own.
Who pays: slow-moving investors and institutions that under-react to persistent trends; crash insurance.

ASSETS (ETFs with history back to 2007)
  SPY US stocks | EFA international stocks | IEF 7-10y Treasuries | TLT 20y+ Treasuries | GLD gold | DBC commodities
  Cash slice: SHY (1-3 year Treasuries)

RULES - rebalanced on the first trading day of each month
  Run A (Faber, "10-month average"): each asset gets 1/6 of the account if its last month-end close is above
         its 10-month average of month-end closes; otherwise that 1/6 sits in SHY.
  Run B (12-month momentum + risk weighting): an asset is held if its 12-month return beats SHY's;
         held assets are weighted by 1/volatility (last 60 days) and scaled to the same 1/6 share of risk,
         so calm bonds get more money than volatile commodities. Unused weight sits in SHY.
  Costs: IB commissions + 5 bps slippage. Dividends included.

Paste into main.py of a new Python algorithm and press Backtest. Daily data only, so it is quick.
Send the backtest JSON; I will test it alone and blended with SPY (80/20 etc.).
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY this line, then press Backtest.
#     Run A : RUN_B = False   (10-month average, equal weights)  <- start here
#     Run B : RUN_B = True    (12-month momentum, risk-weighted)
# =====================================================================================
RUN_B = False
# =====================================================================================

ASSETS = ["SPY", "EFA", "IEF", "TLT", "GLD", "DBC"]
CASH = "SHY"


class TrendMix(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2007, 6, 1)
        self.set_end_date(2026, 11, 27)
        self.set_cash(100000)
        self.settings.free_portfolio_value_percentage = 0.01      # keep 1% cash buffer, never use margin
        self.add_security_initializer(lambda s: s.set_slippage_model(ConstantSlippageModel(0.0005)))
        self.syms = [self.add_equity(t, Resolution.DAILY).symbol for t in ASSETS]
        self.cash = self.add_equity(CASH, Resolution.DAILY).symbol
        self.set_benchmark("SPY")
        self.run_name = "B" if RUN_B else "A"
        self.months = 0
        self.held_counts = {t: 0 for t in ASSETS}
        self.schedule.on(self.date_rules.month_start("SPY"), self.time_rules.after_market_open("SPY", 30), self.rebalance)

    def rebalance(self):
        h = self.history(self.syms + [self.cash], 400, Resolution.DAILY)
        if h.empty:
            return
        closes = h["close"].unstack(level=0)
        closes.columns = [str(c.value) if hasattr(c, "value") else str(c).split(" ")[0] for c in closes.columns]
        monthly = closes.resample("ME").last()
        # drop the current (incomplete) month so signals use completed month-ends only
        if monthly.index[-1].month == self.time.month and monthly.index[-1].year == self.time.year:
            monthly = monthly.iloc[:-1]
        weights = {}
        n = len(ASSETS)
        if not RUN_B:
            for t in ASSETS:
                s = monthly[t].dropna() if t in monthly else None
                if s is not None and len(s) >= 10 and s.iloc[-1] > s.iloc[-10:].mean():
                    weights[t] = 1.0 / n
        else:
            if CASH not in monthly or len(monthly[CASH].dropna()) < 13:
                return
            cash_ret = monthly[CASH].iloc[-1] / monthly[CASH].iloc[-13] - 1
            vols = {}
            for t in ASSETS:
                s = monthly[t].dropna() if t in monthly else None
                if s is None or len(s) < 13:
                    continue
                if s.iloc[-1] / s.iloc[-13] - 1 > cash_ret:
                    d = closes[t].dropna().pct_change().dropna().iloc[-60:]
                    if len(d) > 20 and d.std() > 0:
                        vols[t] = d.std() * np.sqrt(252)
            if vols:
                # inverse-vol weights computed over ALL assets' vol so a lone held asset doesn't get 100%
                all_vol = []
                for t in ASSETS:
                    d = closes[t].dropna().pct_change().dropna().iloc[-60:] if t in closes else None
                    if d is not None and len(d) > 20 and d.std() > 0:
                        all_vol.append(d.std() * np.sqrt(252))
                norm = sum(1.0 / v for v in all_vol)
                for t, v in vols.items():
                    weights[t] = (1.0 / v) / norm
        total = sum(weights.values())
        targets = [PortfolioTarget(self.symbol(t), weights.get(t, 0.0)) for t in ASSETS]
        targets.append(PortfolioTarget(self.cash, max(0.0, 1.0 - total)))
        self.set_holdings(targets)
        self.months += 1
        for t in weights:
            self.held_counts[t] += 1
        self.log(f"{self.time.date()} weights " + " ".join(f"{t}:{w:.2f}" for t, w in weights.items()) + f" SHY:{1-total:.2f}")

    def symbol(self, ticker):
        return [s for s in self.syms if s.value == ticker][0]

    def on_end_of_algorithm(self):
        share = {t: round(c / max(self.months, 1), 2) for t, c in self.held_counts.items()}
        self.log(f"===== TREND MIX SUMMARY ===== RUN {self.run_name} months={self.months} share_of_months_held={share}")
