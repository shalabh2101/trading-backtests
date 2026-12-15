# region imports
from AlgorithmImports import *
import numpy as np
# endregion
"""
Queue item 2 - Saddam Shaik momentum, rerun in QuantConnect (survivorship-free).

Why rerun: Claude's own engine found "pure momentum" beat SPY before tax (16.2% vs 13.7%, 2017-2026), but that
engine was missing ~140 delisted S&P names. QuantConnect's universe includes companies that later failed or were
bought, so this run checks whether the pre-tax edge was real.

RULES (Run A = "pure", the version that looked best)
  * Universe: S&P 500 members on each date (SPY's holdings, point-in-time) - or, with UNIVERSE = "top500",
    the 500 largest US companies by market cap (lets the test start in 2005 and include 2008).
  * Score: average of the 1-, 3-, 6- and 12-month returns.
  * First trading day of each month: sell any holding that ranks below 30 (or has left the index);
    buy the top-ranked names not held until 15 are held. Each new buy = 1/15 of the account (or the cash left).
    Sells happen on day 1, buys on day 2 (so buys never wait on unsettled sales); rejected orders are retried.
  * Run B adds the regime filter: new buys only when SPY is above its 200-day average AND no more than half the
    universe is below its own 50-day average.
  * Run C = the guest's full rules: B + entry filters (price above its 200-day average, monthly RSI(14) 50-70,
    within 20% of its 52-week high) + stops (15% below entry, or 20% below the highest price since entry).
  * Costs: IB commissions + 10 bps slippage. Dividends included (adjusted prices).

Paste into main.py of a new Python algorithm and press Backtest.
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY these lines, then press Backtest.
#     Run A : RUN_REGIME = False, RUN_FULL = False   ("pure" momentum: top 15, hold until rank > 30)
#     Run B : RUN_REGIME = True                      (+ regime/breadth filter on new buys)
#     Run C : RUN_FULL = True                        (the guest's full rules: regime + entry filters + stops)
# =====================================================================================
RUN_REGIME = False
RUN_FULL = False
UNIVERSE = "spy"      # "spy" = S&P 500 members (from 2010) | "top500" = 500 largest by market cap (from 2005, includes 2008)
REBALANCE_DAY = 1     # 1 = first trading day of the month | 15 = first trading day on/after the 15th (robustness check)
PERIOD = "default"    # "default" = 2005 (top500) or 2010 (spy) to Nov 2026 | "dotcom" = 1999-2005, top500 only (out-of-sample stress test)
# =====================================================================================

TOP = 15
OUT_RANK = 30


class MomentumQC(QCAlgorithm):

    def initialize(self):
        self.regime = RUN_REGIME or RUN_FULL
        self.full = RUN_FULL
        self.run_name = "C" if RUN_FULL else ("B" if RUN_REGIME else "A")
        if PERIOD == "dotcom":
            self.set_start_date(1999, 1, 1)
            self.set_end_date(2005, 12, 31)
        else:
            self.set_start_date(2005 if UNIVERSE == "top500" else 2010, 1, 1)
            self.set_end_date(2026, 11, 27)
        self.set_cash(100000)
        self.settings.free_portfolio_value_percentage = 0.01
        self.add_security_initializer(lambda s: s.set_slippage_model(ConstantSlippageModel(0.001)))
        self.universe_settings.resolution = Resolution.DAILY
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        if UNIVERSE == "top500":
            self.universe_settings.schedule.on(self.date_rules.month_start())
            self.add_universe(self.top500)
        else:
            self.add_universe(self.universe.etf(self.spy, self.universe_settings, self.etf_members))
        self.set_benchmark("SPY")
        self.members = set()
        self.pos = {}          # symbol -> dict(id, entry, peak)
        self.pending = []      # symbols to buy on the next day
        self.next_id = 1
        self.month_done = None
        self.rejected = 0
        self.counts = {"buys": 0, "rank_exits": 0, "stop_exits": 0, "regime_blocked_months": 0, "filter_skips": 0}
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.after_market_open(self.spy, 30), self.daily)

    # ---------- universe ----------
    def etf_members(self, constituents):
        syms = [c.symbol for c in constituents if c.symbol is not None]
        self.members = set(syms)
        return syms

    def top500(self, fundamental):
        f = [x for x in fundamental if x.has_fundamental_data and x.market_cap > 0 and x.price > 1]
        f.sort(key=lambda x: x.market_cap, reverse=True)
        syms = [x.symbol for x in f[:500]]
        self.members = set(syms)
        return syms

    # ---------- daily ----------
    def daily(self):
        if self.pending:
            self.buy_pending()
        if self.full:
            self.check_stops()
        if self.month_done != (self.time.year, self.time.month) and self.time.day >= REBALANCE_DAY and self.members:
            self.month_done = (self.time.year, self.time.month)
            self.rebalance()

    def tag(self, sym, kind):
        p = self.pos.get(sym)
        return f"T{p['id'] if p else 0} {kind}"

    def check_stops(self):
        for sym, p in list(self.pos.items()):
            if not self.portfolio[sym].invested:
                continue
            px = self.securities[sym].price
            p["peak"] = max(p["peak"], px)
            if px <= max(0.85 * p["entry"], 0.80 * p["peak"]):
                self.liquidate(sym, tag=self.tag(sym, "close stop"))
                del self.pos[sym]
                self.counts["stop_exits"] += 1

    def rebalance(self):
        syms = list(self.members)
        h = self.history(syms + [self.spy], 420 if self.full else 260, Resolution.DAILY)
        if h.empty:
            return
        closes = h["close"].unstack(level=0)
        closes = closes.ffill()
        if len(closes) < 253:
            return
        last = closes.iloc[-1]
        score = {}
        for s in syms:
            if s not in closes:
                continue
            c = closes[s]
            if np.isnan(c.iloc[-1]) or np.isnan(c.iloc[-253]):
                continue
            score[s] = np.mean([c.iloc[-1] / c.iloc[-1 - k] - 1 for k in (21, 63, 126, 252)])
        ranked = sorted(score, key=score.get, reverse=True)
        rank = {s: i + 1 for i, s in enumerate(ranked)}

        # day 1: rank-buffer exits (also exits names that left the universe)
        for sym in list(self.pos):
            if rank.get(sym, 10 ** 6) > OUT_RANK:
                if self.portfolio[sym].invested:
                    self.liquidate(sym, tag=self.tag(sym, "close rank"))
                del self.pos[sym]
                self.counts["rank_exits"] += 1

        # regime / breadth filter on new buys
        if self.regime:
            spy = closes[self.spy] if self.spy in closes else None
            ma50 = closes[[s for s in syms if s in closes]].iloc[-50:].mean()
            below = (last[ma50.index] < ma50).mean()
            if spy is None or spy.iloc[-1] < spy.iloc[-200:].mean() or below > 0.5:
                self.counts["regime_blocked_months"] += 1
                return

        slots = TOP - len(self.pos)
        picks = []
        for s in ranked[:TOP]:
            if len(picks) >= slots:
                break
            if s in self.pos:
                continue
            if self.full and not self.entry_ok(closes[s]):
                self.counts["filter_skips"] += 1
                continue
            picks.append(s)
        self.pending = picks

    def entry_ok(self, c):
        c = c.dropna()
        if len(c) < 260:
            return False
        px = c.iloc[-1]
        if px <= c.iloc[-200:].mean() or px < 0.8 * c.iloc[-252:].max():
            return False
        m = c.resample("ME").last()
        if m.index[-1].month == self.time.month and m.index[-1].year == self.time.year:
            m = m.iloc[:-1]
        d = m.diff().dropna()
        if len(d) < 14:
            return False
        up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean().iloc[-1]
        dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean().iloc[-1]
        rsi = 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)
        return 50 <= rsi <= 70

    def buy_pending(self):
        nav = self.portfolio.total_portfolio_value
        cash = self.portfolio.cash
        still = []
        for s in self.pending:
            if s in self.pos or not self.securities.contains_key(s):
                continue
            px = self.securities[s].price
            alloc = min(nav / TOP, cash * 0.99)
            qty = int(alloc / px) if px > 0 else 0
            if qty < 1:
                continue
            self.pos[s] = dict(id=self.next_id, entry=px, peak=px)
            self.next_id += 1
            self.market_order(s, qty, tag=self.tag(s, "open"))
            cash -= qty * px
            self.counts["buys"] += 1
        self.pending = still

    def on_order_event(self, e: OrderEvent):
        if e.status == OrderStatus.INVALID:
            self.rejected += 1
            self.log(f"REJECTED {self.time.date()} {e.symbol.value}: {e.message}")
            if e.symbol in self.pos and not self.portfolio[e.symbol].invested and e.direction == OrderDirection.BUY:
                del self.pos[e.symbol]
                self.pending.append(e.symbol)       # retry tomorrow

    def on_end_of_algorithm(self):
        self.log(f"===== MOMENTUM SUMMARY ===== RUN {self.run_name} universe={UNIVERSE} top={TOP} out_rank={OUT_RANK} "
                 f"regime={self.regime} full={self.full} rebalance_day={REBALANCE_DAY} counts={self.counts} rejected={self.rejected} open={len(self.pos)}")
