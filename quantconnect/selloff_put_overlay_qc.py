# region imports
from AlgorithmImports import *
# endregion
"""
Selloff put-spread overlay - fixed-rule confirmation (lesson 24, approved by Sam 2026-12-17).

RULES (fixed before this run; nothing tuned on it)
  * Core: 90% SPY, rebalanced to 90% on the first trading day of each year. 10% cash reserve.
  * Trigger: on the last trading day of the week (normally Friday), ~15:30 ET, if SPY is more than 2% below its
    price at the same check one week earlier.
  * Trade: sell a weekly index put spread expiring next week (5-9 days): short strike nearest 1% below the index,
    long strike nearest 3% below. Credit only. Held to expiry (European, cash-settled: no assignment, no stops).
  * Size: max loss = 10% of the account, capped by the cash reserve.
  * Instrument: SPXW (Section 1256). The account is $740,000 = 10x Sam's $74,000, so one SPX spread here equals
    ten XSP spreads at his size (XSP = SPX / 10). Fills at bid/ask (combo market order), QC default fees.
Entries are in the order tags (E,...,<id:index close of the previous settled trade>); with a trigger, results are also logged as X<id>,<index close>,<P&L in R>.
"""

# =====================================================================================
#  WHICH RUN?  S13 (selloff overlay): TRIGGER = -0.02, RISK = 0.10.
#  Run B (every week, 2026-12-18): TRIGGER = None, RISK = 0.05 - is the trigger needed at all?
# =====================================================================================
TRIGGER = -0.02
RISK = 0.10
SHORT_M, LONG_M = -0.01, -0.03
CORE = 0.90


class SelloffPutOverlay(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2012, 1, 1)
        self.set_end_date(2026, 12, 1)
        self.set_cash(740000)
        self.add_security_initializer(self.init_sec)
        self.spy = self.add_equity("SPY", Resolution.MINUTE).symbol
        self.spx = self.add_index("SPX", Resolution.MINUTE).symbol
        opt = self.add_index_option(self.spx, "SPXW", Resolution.HOUR)
        opt.set_filter(lambda u: u.include_weeklys().strikes(-80, 5).expiration(4, 10))
        self.opt_sym = opt.symbol
        self.set_benchmark("SPY")
        self.chain, self.chain_day = None, None
        self.last_check_px = None
        self.open = []      # dicts: id, short, long, qty, credit, width, exp
        self.closes = {}
        self.last_settle = ""
        self.n = 0
        self.year = None
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, 30), self.weekly)
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, 1), self.record_close)

    def init_sec(self, sec):
        if sec.type == SecurityType.INDEX_OPTION:
            sec.set_buying_power_model(BuyingPowerModel.NULL)  # defined-risk spread sized by its own max loss
            # SPXW is European and cash-settled: no early assignment. Without this, QC's default model "assigned"
            # the short leg the morning of expiry at the prior close while the long leg settled at the expiry
            # close, giving losses far beyond the spread's max loss (run B 2026-12-18: 5 weeks, -30% in Mar 2020).
            sec.set_option_assignment_model(NullOptionAssignmentModel())

    def on_data(self, data: Slice):
        c = data.option_chains.get(self.opt_sym)
        if c is not None and len(c) > 0:
            self.chain, self.chain_day = c, self.time.date()
        if not self.portfolio[self.spy].invested and self.securities[self.spy].price > 0 and self.securities[self.spy].exchange.exchange_open:
            self.set_holdings(self.spy, CORE, tag="core start")

    def record_close(self):
        d = self.time.date()
        self.closes[d] = self.securities[self.spx].price
        for p in list(self.open):
            if p["exp"] <= d:
                Sx = self.closes[d]
                pay = min(max(p["short"] - Sx, 0), p["width"])
                pnl = (p["credit"] - pay) * 100 * p["qty"]
                R = (p["width"] - p["credit"]) * 100 * p["qty"]
                self.last_settle = f"{p['id']}:{Sx:.1f}"
                if TRIGGER is not None:
                    self.log(f"X{p['id']},{Sx:.1f},{pnl / R:.3f}")  # free tier: 10 KB of logs in all
                self.open.remove(p)
        if self.year is not None and d.year != self.year and self.portfolio[self.spy].invested:
            self.set_holdings(self.spy, CORE, tag="yearly rebalance")
        self.year = d.year

    def weekly(self):
        today = self.time.date()
        nxt = self.securities[self.spy].exchange.hours.get_next_trading_day(self.time).date()
        if nxt.isocalendar()[1] == today.isocalendar()[1]:
            return
        px = self.securities[self.spy].price
        prev, self.last_check_px = self.last_check_px, px
        if prev is None or (TRIGGER is not None and px / prev - 1 >= TRIGGER):
            return
        if self.chain is None or self.chain_day != today:
            self.n_skip = getattr(self, "n_skip", 0) + 1
            return
        S = self.securities[self.spx].price
        exps = sorted({c.expiry.date() for c in self.chain if 5 <= (c.expiry.date() - today).days <= 9})
        if not exps:
            self.log(f"S,{today},noexp")
            return
        e1 = min(exps, key=lambda e: abs((e - today).days - 7))
        puts = [c for c in self.chain if c.expiry.date() == e1 and c.right == OptionRight.PUT and c.ask_price > 0]
        if not puts:
            return
        sc = min(puts, key=lambda c: abs(c.strike - S * (1 + SHORT_M)))
        lc = min(puts, key=lambda c: abs(c.strike - S * (1 + LONG_M)))
        width = sc.strike - lc.strike
        credit = sc.bid_price - lc.ask_price
        if width <= 0 or credit <= 0.05 or credit >= width:
            self.log(f"S,{today},credit {credit:.2f} width {width:.0f}")
            return
        maxloss = (width - credit) * 100
        cash = self.portfolio.cash - sum((p["width"] - p["credit"]) * 100 * p["qty"] for p in self.open)
        qty = int(min(RISK * self.portfolio.total_portfolio_value, cash) // maxloss)
        if qty < 1:
            self.n_size = getattr(self, "n_size", 0) + 1
            return
        self.n += 1
        tag = f"E,{self.n},{today},{e1},{S:.1f},{sc.strike:g},{lc.strike:g},{credit:.2f},{qty},{self.last_settle}"
        self.combo_market_order([Leg.create(sc.symbol, -1), Leg.create(lc.symbol, 1)], qty, tag=tag)
        self.open.append(dict(id=self.n, short=sc.strike, long=lc.strike, qty=qty, credit=credit, width=width, exp=e1))
