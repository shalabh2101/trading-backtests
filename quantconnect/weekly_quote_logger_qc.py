# region imports
from AlgorithmImports import *
# endregion
"""
Weekly SPY option quote logger (2026-12-17, "weekly options income" research).

Places NO trades. On the last trading day of every week (normally Friday) it logs the real bid/ask of SPY
options expiring the following week (5-9 days out) on a moneyness grid, plus SPY's daily close, VIX and
dividends. Every weekly premium strategy (cash-secured put, covered call, wheel, put credit spread, iron
condor, with any VIX / trend filter) is then simulated offline from the same quotes with
analysis/weekly_income_sim.py, so one backtest covers every variant and every variant is reported.

Output: QuantConnect's free tier allows only 10 KB of logs per backtest, so each week's data rides in the TAG of a
1-share SPY order (buy one week, sell the next; P&L irrelevant). Read them with backtests/orders/read. Tag format:
  W,<date>,<expiry>,<S at quote time>,<VIX>,<SPY 200-day avg>,<close on the previous expiry>,<dividends since last week>,
  P:<k>/<bid>/<ask>;...|C:<k>/<bid>/<ask>;...
"""

PUT_GRID = [0.01, 0.005, 0.0, -0.005, -0.01, -0.015, -0.02, -0.025, -0.03, -0.035, -0.04, -0.045, -0.05, -0.06, -0.07, -0.08]
CALL_GRID = [-0.01, -0.005, 0.0, 0.005, 0.01, 0.015, 0.02, 0.025, 0.03, 0.035, 0.04, 0.05]


class WeeklyQuoteLogger(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2010, 1, 1)
        self.set_end_date(2026, 12, 1)
        self.set_cash(100000)
        eq = self.add_equity("SPY", Resolution.MINUTE)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        opt = self.add_option("SPY", Resolution.HOUR)
        opt.set_filter(lambda u: u.include_weeklys().strikes(-45, 30).expiration(4, 10))
        self.opt_sym = opt.symbol
        self.chain, self.chain_day = None, None
        self.closes = RollingWindow[float](200)
        self.close_by_day = {}
        self.prev_exp = None
        self.div_acc = 0.0
        self.n_w = 0
        self.n_skip = 0
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, 1), self.daily)

    def on_data(self, data: Slice):
        c = data.option_chains.get(self.opt_sym)
        if c is not None and len(c) > 0:
            self.chain, self.chain_day = c, self.time.date()
        if data.dividends.contains_key(self.spy):
            self.div_acc += float(data.dividends[self.spy].distribution)

    def daily(self):
        today = self.time.date()
        px = self.securities[self.spy].price
        self.closes.add(px)
        self.close_by_day[today] = px
        nxt = self.securities[self.spy].exchange.hours.get_next_trading_day(self.time).date()
        if nxt.isocalendar()[1] == today.isocalendar()[1]:
            return  # not the last trading day of the week
        if self.chain is None or self.chain_day != today:
            self.n_skip += 1
            return
        S = self.chain.underlying.price if self.chain.underlying is not None else self.securities[self.spy].price
        exps = sorted({c.expiry.date() for c in self.chain})
        near = [e for e in exps if 5 <= (e - today).days <= 9]
        if not near:
            self.n_skip += 1
            return
        e1 = min(near, key=lambda e: abs((e - today).days - 7))
        puts = [c for c in self.chain if c.expiry.date() == e1 and c.right == OptionRight.PUT and c.ask_price > 0]
        calls = [c for c in self.chain if c.expiry.date() == e1 and c.right == OptionRight.CALL and c.ask_price > 0]
        ps = self.grid(puts, S, PUT_GRID)
        cs = self.grid(calls, S, CALL_GRID)
        vix = self.securities[self.vix].price
        sma = sum(self.closes) / self.closes.count if self.closes.is_ready else 0.0
        prev = ""
        if self.prev_exp is not None:
            ds = [d for d in self.close_by_day if d <= self.prev_exp]
            if ds:
                prev = f"{self.close_by_day[max(ds)]:.2f}"
        tag = f"W,{today},{e1},{S:.2f},{vix:.2f},{sma:.2f},{prev},{self.div_acc:.4f},P:{ps}|C:{cs}"
        self.market_order(self.spy, -1 if self.portfolio[self.spy].invested else 1, tag=tag)
        self.div_acc = 0.0
        self.prev_exp = e1
        self.close_by_day = {d: v for d, v in self.close_by_day.items() if (today - d).days < 30}
        self.n_w += 1

    def grid(self, opts, S, grid):
        if not opts:
            return ""
        seen, out = set(), []
        for m in grid:
            c = min(opts, key=lambda o: abs(o.strike - S * (1 + m)))
            if c.strike in seen:
                continue
            seen.add(c.strike)
            out.append(f"{c.strike:g}/{max(c.bid_price, 0):.2f}/{c.ask_price:.2f}")
        return ";".join(out)

    def on_end_of_algorithm(self):
        self.log(f"END weeks={self.n_w} skipped={self.n_skip}")
