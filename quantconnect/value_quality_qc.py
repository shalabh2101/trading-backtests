# region imports
from AlgorithmImports import *
import numpy as np
# endregion
"""
Queue item 3 - Aditya Sood value + quality basket (US version, WITHOUT the insider-buying part:
no point-in-time Form 4 data on QuantConnect's free tier).

Source idea: cheap P/E, high EPS growth, high ROIC, small/mid caps, hold 3-5 years.

RULES (Run A)
  * Universe (point-in-time Morningstar fundamentals, monthly): US-listed common stocks, price > $5,
    average daily dollar volume > $2M, market cap $300M-$20B ("smallmid") or > $2B ("large"),
    excluding Financial Services (ROIC isn't meaningful for banks/insurers).
  * Screen: 0 < P/E <= 15, ROIC (1 yr) >= 15%, diluted EPS growth (3-yr, else 1-yr) >= 10%.
  * Score: average of three percentile ranks (cheaper P/E, higher ROIC, higher EPS growth).
  * Hold 20 stocks, equal weight (1/20 of the account each).
  * Monthly check: a holding is sold only if it has been held at least 367 days (so every gain is
    long-term) AND it has dropped out of the top 60 (or out of the screen / universe). Freed slots are
    filled the next day with the best-ranked names not held. Delisted names are closed by QC.
  * IB fees + 10 bps slippage. Dividends included.

Switch below: SIZE = "smallmid" (the source idea) or "large".
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY these lines, then press Backtest.
# =====================================================================================
SIZE = "smallmid"     # "smallmid" = $300M-$20B market cap | "large" = above $2B
HOLD = 20
OUT_RANK = 60
MIN_HOLD_DAYS = 367
# =====================================================================================


class ValueQualityQC(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2003, 1, 1)
        self.set_end_date(2026, 11, 27)
        self.set_cash(100000)
        self.settings.free_portfolio_value_percentage = 0.01
        self.add_security_initializer(lambda s: s.set_slippage_model(ConstantSlippageModel(0.001)))
        self.universe_settings.resolution = Resolution.DAILY
        self.universe_settings.schedule.on(self.date_rules.month_start())
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.ijs = self.add_equity("IJS", Resolution.DAILY).symbol     # small-cap value ETF, for comparison
        self.set_benchmark("SPY")
        self.add_universe(self.select)
        self.rank = {}
        self.bought = {}          # symbol -> buy date
        self.pending = []
        self.month_done = None
        self.next_id = 1
        self.ids = {}
        self.counts = {"buys": 0, "sells": 0, "screened_avg": 0.0, "months": 0, "held_back_short_term": 0}
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.after_market_open(self.spy, 30), self.daily)
        self.schedule.on(self.date_rules.month_start(self.spy), self.time_rules.after_market_open(self.spy, 120), self.plot_ijs)

    def plot_ijs(self):
        if self.securities[self.ijs].price > 0:
            self.plot("Compare", "IJS", self.securities[self.ijs].price)
            self.plot("Compare", "SPY", self.securities[self.spy].price)

    # ---------- universe ----------
    def select(self, fundamental):
        lo, hi = (3e8, 2e10) if SIZE == "smallmid" else (2e9, 1e15)
        rows = []
        for f in fundamental:
            if not f.has_fundamental_data or f.price <= 5 or f.dollar_volume < 2e6:
                continue
            if not (lo <= f.market_cap <= hi):
                continue
            if f.asset_classification.morningstar_sector_code == MorningstarSectorCode.FINANCIAL_SERVICES:
                continue
            pe = f.valuation_ratios.pe_ratio
            roic = f.operation_ratios.roic.one_year
            g3 = f.earning_ratios.diluted_eps_growth.three_years
            g = g3 if g3 and not np.isnan(g3) and g3 != 0 else f.earning_ratios.diluted_eps_growth.one_year
            if not pe or np.isnan(pe) or not (0 < pe <= 15):
                continue
            if not roic or np.isnan(roic) or roic < 0.15:
                continue
            if not g or np.isnan(g) or g < 0.10:
                continue
            rows.append((f.symbol, pe, roic, g))
        self.counts["months"] += 1
        self.counts["screened_avg"] += len(rows)
        if not rows:
            self.rank = {}
            return list(self.bought.keys())
        n = len(rows)
        def pct(vals, reverse):
            order = sorted(range(n), key=lambda i: vals[i], reverse=reverse)
            r = [0.0] * n
            for k, i in enumerate(order):
                r[i] = k / max(n - 1, 1)
            return r
        p_pe = pct([x[1] for x in rows], False)     # cheapest first -> rank 0
        p_roic = pct([x[2] for x in rows], True)
        p_g = pct([x[3] for x in rows], True)
        score = {rows[i][0]: (p_pe[i] + p_roic[i] + p_g[i]) / 3 for i in range(n)}
        ranked = sorted(score, key=score.get)
        self.rank = {s: k + 1 for k, s in enumerate(ranked)}
        self.ranked = ranked
        keep = set(ranked[:OUT_RANK]) | set(self.bought.keys())
        return list(keep)

    # ---------- trading ----------
    def daily(self):
        if self.pending:
            self.buy_pending()
        if self.month_done != (self.time.year, self.time.month) and self.rank:
            self.month_done = (self.time.year, self.time.month)
            self.rebalance()

    def rebalance(self):
        for sym, d in list(self.bought.items()):
            if not self.portfolio[sym].invested:          # delisted / closed by QC
                del self.bought[sym]
                continue
            out = self.rank.get(sym, 10 ** 6) > OUT_RANK
            if out:
                if (self.time.date() - d).days >= MIN_HOLD_DAYS:
                    self.liquidate(sym, tag=f"T{self.ids[sym]} close rank")
                    del self.bought[sym]
                    self.counts["sells"] += 1
                else:
                    self.counts["held_back_short_term"] += 1
        slots = HOLD - len(self.bought)
        self.pending = [s for s in self.ranked if s not in self.bought][:max(slots, 0)]

    def buy_pending(self):
        nav = self.portfolio.total_portfolio_value
        cash = self.portfolio.cash
        for s in self.pending:
            if s in self.bought or not self.securities.contains_key(s):
                continue
            px = self.securities[s].price
            if px <= 0:
                continue
            qty = int(min(nav / HOLD, cash * 0.99) / px)
            if qty < 1:
                continue
            self.ids[s] = self.next_id; self.next_id += 1
            self.market_order(s, qty, tag=f"T{self.ids[s]} open")
            self.bought[s] = self.time.date()
            cash -= qty * px
            self.counts["buys"] += 1
        self.pending = []

    def on_order_event(self, e: OrderEvent):
        if e.status == OrderStatus.INVALID and e.direction == OrderDirection.BUY and e.symbol in self.bought:
            if not self.portfolio[e.symbol].invested:
                del self.bought[e.symbol]
                self.log(f"REJECTED {self.time.date()} {e.symbol.value}: {e.message}")

    def on_end_of_algorithm(self):
        c = dict(self.counts)
        c["screened_avg"] = round(c["screened_avg"] / max(c["months"], 1), 1)
        self.log(f"===== VALUE QUALITY SUMMARY ===== size={SIZE} hold={HOLD} out_rank={OUT_RANK} min_hold={MIN_HOLD_DAYS} counts={c} open={len(self.bought)}")
