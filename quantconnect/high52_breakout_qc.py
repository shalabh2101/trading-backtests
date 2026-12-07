# region imports
from AlgorithmImports import *
from collections import deque
# endregion
"""
52-week-high breakout with a trailing stop (Navy Vijay Ramavat, YouTube Strategy Library) - US version.

RULES
  * Universe: the 1,000 most-traded US stocks by dollar volume (price > $5, real companies, no ETFs),
    refreshed weekly. QuantConnect's universe includes stocks that later went bust or were delisted,
    so there is no survivorship bias.
  * Buy: a stock closes above its highest high of the previous 252 trading days (a new 52-week high).
    Bought at the next day's open. Equal size: 1/50 of the account each. At most 50 stocks.
    If more stocks qualify than there are free slots, the strongest 12-month performers go first.
  * Sell: the close falls 20% below the highest close since entry. Sold at the next day's open.
  * Costs: Interactive Brokers commissions + 5 bps slippage each way. Dividends included (adjusted prices).
  * Cash only: never buys more than the cash available (no margin).

Paste into main.py of a new Python algorithm and press Backtest. Daily data only, so it runs fast.
Send the backtest JSON when it finishes.
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY these lines, then press Backtest.
#     Run A : all False                  (20% trailing stop, no market filter) = the source rules
#     Run B : RUN_STOP_15 = True         (tighter 15% trailing stop)
#     Run C : RUN_STOP_30 = True         (looser 30% trailing stop)
#     Run D : RUN_SPY_FILTER = True      (20% stop, new buys only when SPY is above its 200-day average)
#  Only one of them should be True at a time.
# =====================================================================================
RUN_STOP_15 = False
RUN_STOP_30 = False
RUN_SPY_FILTER = False
# =====================================================================================

START_YEAR = 2007          # includes the 2008 bear market
UNIVERSE_SIZE = 1000
MAX_POSITIONS = 50


class High52Breakout(QCAlgorithm):

    def initialize(self):
        self.stop_pct = 0.15 if RUN_STOP_15 else (0.30 if RUN_STOP_30 else 0.20)
        self.spy_filter = RUN_SPY_FILTER
        self.run_name = "B" if RUN_STOP_15 else ("C" if RUN_STOP_30 else ("D" if RUN_SPY_FILTER else "A"))

        self.set_start_date(START_YEAR, 1, 1)
        self.set_end_date(2026, 11, 27)
        self.set_cash(100000)

        self.add_security_initializer(lambda s: s.set_slippage_model(ConstantSlippageModel(0.0005)))
        self.universe_settings.resolution = Resolution.DAILY
        self.universe_settings.schedule.on(self.date_rules.week_start())
        self.add_universe(self.select_universe)

        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.spy_sma = self.sma(self.spy, 200, Resolution.DAILY)
        self.warm_up_indicator(self.spy, self.spy_sma, Resolution.DAILY)
        self.set_benchmark("SPY")

        self.hist = {}       # symbol -> {"highs": last 252 highs, "closes": last 253 closes}
        self.pos = {}        # symbol -> {"id", "peak", "entry_time", "closing"}
        self.next_id = 1
        self.counts = {"entries": 0, "stop_exits": 0, "vanished": 0, "no_slot": 0, "no_cash": 0, "spy_filter_days": 0}

    # ---------- universe ----------
    def select_universe(self, fundamental):
        f = [x for x in fundamental if x.has_fundamental_data and x.price > 5 and x.dollar_volume > 0]
        f.sort(key=lambda x: x.dollar_volume, reverse=True)
        return [x.symbol for x in f[:UNIVERSE_SIZE]]

    def on_securities_changed(self, changes):
        added = [s.symbol for s in changes.added_securities if s.symbol != self.spy and s.symbol not in self.hist]
        if added:
            h = self.history(added, 253, Resolution.DAILY)
            for sym in added:
                d = {"highs": deque(maxlen=252), "closes": deque(maxlen=253), "hmax": 0.0}
                try:
                    df = h.loc[sym]
                    for hi, cl in zip(df["high"].values, df["close"].values):
                        d["highs"].append(float(hi)); d["closes"].append(float(cl))
                    d["hmax"] = max(d["highs"]) if d["highs"] else 0.0
                except Exception:
                    pass
                self.hist[sym] = d
        for s in changes.removed_securities:
            if s.symbol in self.hist and s.symbol not in self.pos:
                del self.hist[s.symbol]

    # ---------- daily logic ----------
    def on_data(self, data: Slice):
        if self.is_warming_up:
            return
        candidates = []
        for sym, d in self.hist.items():
            bar = data.bars.get(sym)
            if bar is None:
                continue
            close = float(bar.close)
            prior_high = d["hmax"] if len(d["highs"]) == 252 else None

            p = self.pos.get(sym)
            if p is not None:
                if self.portfolio[sym].invested and not p["closing"]:
                    p["peak"] = max(p["peak"], close)
                    if close <= (1 - self.stop_pct) * p["peak"]:
                        self.market_on_open_order(sym, -self.portfolio[sym].quantity, tag=f"T{p['id']} close stop")
                        p["closing"] = True
                        self.counts["stop_exits"] += 1
            elif prior_high is not None and close > prior_high and len(d["closes"]) == 253:
                candidates.append((close / d["closes"][0], sym, close))

            self.push_high(d, float(bar.high))
            d["closes"].append(close)

        self.clean_up()
        if not candidates:
            return
        if self.spy_filter and self.spy_sma.is_ready and self.securities[self.spy].price < self.spy_sma.current.value:
            self.counts["spy_filter_days"] += 1
            return

        slots = MAX_POSITIONS - len(self.pos)
        candidates.sort(reverse=True)
        if len(candidates) > slots:
            self.counts["no_slot"] += len(candidates) - max(slots, 0)
        if slots <= 0:
            return
        target = self.portfolio.total_portfolio_value / MAX_POSITIONS
        cash = self.portfolio.cash - self.pending_buys()
        for ret12, sym, close in candidates[:slots]:
            spend = min(target, cash * 0.98)
            qty = int(spend / close)
            if qty < 1:
                self.counts["no_cash"] += 1
                continue
            tid = self.next_id; self.next_id += 1
            self.market_on_open_order(sym, qty, tag=f"T{tid} open")
            self.pos[sym] = {"id": tid, "peak": close, "entry_time": self.time, "closing": False}
            cash -= qty * close
            self.counts["entries"] += 1

    def push_high(self, d, hi):
        # keep a running 252-day max without recomputing it every day (1,000 stocks x 20 years is slow otherwise)
        oldest = d["highs"][0] if len(d["highs"]) == 252 else None
        d["highs"].append(hi)
        if hi >= d["hmax"]:
            d["hmax"] = hi
        elif oldest is not None and oldest >= d["hmax"]:
            d["hmax"] = max(d["highs"])

    def pending_buys(self):
        total = 0.0
        for t in self.transactions.get_open_orders():
            if t.quantity > 0:
                total += t.quantity * self.securities[t.symbol].price
        return total

    def clean_up(self):
        # positions that disappeared without a stop (delisted, acquired) or whose buy never filled
        for sym, p in list(self.pos.items()):
            if not self.portfolio[sym].invested and (self.time - p["entry_time"]).days > 5:
                if not p["closing"]:
                    self.counts["vanished"] += 1
                del self.pos[sym]
                if sym in self.hist and not self.securities[sym].is_tradable:
                    del self.hist[sym]

    def on_order_event(self, e: OrderEvent):
        if e.status == OrderStatus.FILLED:
            o = self.transactions.get_order_by_id(e.order_id)
            if o.tag and " close" in o.tag and e.symbol in self.pos and not self.portfolio[e.symbol].invested:
                del self.pos[e.symbol]

    # ---------- summary ----------
    def on_end_of_algorithm(self):
        self.log(f"===== 52-WEEK-HIGH BREAKOUT SUMMARY ===== RUN {self.run_name} stop={self.stop_pct} "
                 f"spy_filter={self.spy_filter} universe={UNIVERSE_SIZE} max_pos={MAX_POSITIONS} start={START_YEAR}")
        self.log(f"open_at_end={len(self.pos)} counts={self.counts}")
        self.log("Per-trade P&L and holding periods are rebuilt from the orders in the backtest JSON - send that file.")
