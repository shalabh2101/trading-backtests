# region imports
from AlgorithmImports import *
from datetime import timedelta, date
# endregion
"""
Monthly SPY iron butterfly - replication of the Cboe S&P 500 Iron Butterfly Index (BFLY) rules,
with an optional VIX filter and optional tastytrade-style management.

Real SPY minute data + real SPY option quotes (combo orders fill at bid/ask). No stops (BFLY has none).

MODE "bfly" (default, the Cboe benchmark rules):
  * On each standard monthly expiration day (3rd Friday) close the expiring fly at 15:50 and open the next one:
    sell the ATM put + ATM call on the NEXT monthly expiry, buy wings 5% away. Hold to expiry.
MODE "tasty":
  * When flat, open a fly on the monthly expiry closest to entry_dte (default 45) days away (within +/-7 days).
  * Close at profit_take (default 25% of credit) or at exit_dte (default 21) days left, whichever comes first.

VIX FILTER (vix_filter=1): only open a new fly when VIX is in the top half of its 252-day range
  (vix_mode="range") or above its 252-day median (vix_mode="median"). Skipped months sit in cash.

Paste into main.py of a new Python algorithm. Change settings in the Parameters panel.
Results print in the Logs tab: summary block + trades CSV.
"""


class MonthlyIronFly(QCAlgorithm):

    def initialize(self):
        p = self.get_parameter
        self.start_year = int(p("start_year", 2018))
        self.end_year = int(p("end_year", 2026))
        self.mode = p("mode", "bfly")                    # bfly | tasty
        self.wing_pct = float(p("wing_pct", 0.05))       # wings 5% away (BFLY rule)
        self.vix_filter = int(p("vix_filter", 0))
        self.vix_mode = p("vix_mode", "range")           # range | median
        self.entry_dte = int(p("entry_dte", 45))         # tasty mode
        self.profit_take = float(p("profit_take", 0.25 if self.mode == "tasty" else 0))   # 0 = off
        self.exit_dte = int(p("exit_dte", 21 if self.mode == "tasty" else 0))             # 0 = hold to expiry
        self.risk_pct = float(p("risk_pct", 0.02))       # max loss per fly-position as % of equity
        self.option_res = p("option_res", "minute")      # minute | hour  (hour runs much faster; fine for monthly trades)

        self.set_start_date(self.start_year, 1, 1)
        if self.end_year >= 2026:
            self.set_end_date(2026, 11, 27)
        else:
            self.set_end_date(self.end_year, 12, 31)
        self.set_cash(100000)

        # Turn off simulated early assignment on EVERY option contract. Setting it only on the canonical

        # option (opt.set_option_assignment_model) does not reach individual contracts - runs still showed

        # 'Simulated option assignment before expiration', which broke the hedges.

        self.add_security_initializer(self.no_early_assignment)

        eq = self.add_equity("SPY", Resolution.MINUTE)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        opt = self.add_option("SPY", Resolution.HOUR if self.option_res == "hour" else Resolution.MINUTE)
        opt.set_filter(lambda u: u.standards_only().strikes(-60, 60).expiration(0, 70))
        opt.set_option_assignment_model(NullOptionAssignmentModel())
        self.opt_sym = opt.symbol
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.set_benchmark("SPY")

        self.pos = None
        self.trades = []
        self.skips = {}
        self.traded_exps = set()
        self.want_entry = False
        self.first_day_done = False

        # with hourly option data the next quote after 15:51 would be the 16:00 bar (market closed),
        # so in hour mode exit at 14:55 and enter on the 15:00 bar instead
        ex_min, en_min = (65, 64) if self.option_res == "hour" else (10, 9)
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, ex_min), self.daily_exit)
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, en_min), self.daily_entry)
        if self.profit_take > 0:
            self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.every(timedelta(minutes=15)), self.check_profit)

    def no_early_assignment(self, security):
        if security.type == SecurityType.OPTION:
            security.set_option_assignment_model(NullOptionAssignmentModel())

    # ---------- helpers ----------
    def skip(self, why):
        self.skips[why] = self.skips.get(why, 0) + 1

    def tradable(self, sym):
        return self.securities.contains_key(sym) and self.securities[sym].is_tradable

    def vix_ok(self):
        if not self.vix_filter:
            return True
        h = self.history(self.vix, 260, Resolution.DAILY)
        if h is None or len(h) < 200:
            return True
        c = h["close"].values[-252:]
        cur = c[-1]
        thr = sorted(c)[len(c) // 2] if self.vix_mode == "median" else c.min() + 0.5 * (c.max() - c.min())
        ok = cur >= thr
        self.log(f"{self.time.date()} VIX {cur:.1f} vs {self.vix_mode} threshold {thr:.1f} -> {'TRADE' if ok else 'skip'}")
        return ok

    def is_monthly_expiry_day(self, chain):
        today = self.time.date()
        return any(c.expiry.date() == today for c in chain)

    # ---------- exits ----------
    def daily_exit(self):
        if self.pos is None:
            return
        days_left = (self.pos["exp"] - self.time.date()).days
        if self.time.date() >= self.pos["exp"]:
            self.close_all("expiry")
            if self.mode == "bfly":
                self.want_entry = True          # roll into next month
        elif self.exit_dte and days_left <= self.exit_dte:
            self.close_all("exit_dte")

    def check_profit(self):
        if self.pos is None or not self.securities[self.spy].exchange.exchange_open:
            return
        cost = 0.0
        for sd in self.pos["sides"].values():
            s, l = self.securities[sd["short"]], self.securities[sd["long"]]
            if s.ask_price <= 0:
                return
            cost += s.ask_price - max(l.bid_price, 0)
        if cost <= (1 - self.profit_take) * self.pos["credit"]:
            self.close_all("profit_take")

    def close_all(self, reason):
        t = self.pos
        for side in ("put", "call"):
            sd = t["sides"][side]
            if self.tradable(sd["short"]) and self.tradable(sd["long"]):
                strat = (OptionStrategies.bull_put_spread(self.opt_sym, t["K"], t["kp"], t["exp_dt"]) if side == "put"
                         else OptionStrategies.bear_call_spread(self.opt_sym, t["K"], t["kc"], t["exp_dt"]))
                self.sell(strat, t["qty"], tag=f"T{t['id']} close {side} {reason}")
        t["exit_time"] = self.time; t["reason"] = reason
        self.trades.append(t); self.pos = None

    # ---------- entries ----------
    def daily_entry(self):
        if self.pos is not None or self.is_warming_up:
            return
        self.entry_pending = True             # bfly mode: on_data only acts on the first day or a monthly expiry day

    def on_data(self, data: Slice):
        if self.portfolio[self.spy].invested and self.securities[self.spy].exchange.exchange_open:
            self.liquidate(self.spy, tag="clear stock from exercise")   # safety net
        if not getattr(self, "entry_pending", False):
            return
        chain = data.option_chains.get(self.opt_sym)
        if chain is None:
            return
        self.entry_pending = False
        today = self.time.date()
        exps = sorted({c.expiry.date() for c in chain if c.expiry.date() > today})
        if not exps:
            return
        if self.mode == "bfly":
            # BFLY rolls on monthly expiration days (also start on day one). A skipped month waits for the next roll day.
            if self.first_day_done and not self.is_monthly_expiry_day(chain):
                return
            exp = next((e for e in exps if (e - today).days >= 14), None)     # the NEXT monthly
        else:
            cands = [e for e in exps if abs((e - today).days - self.entry_dte) <= 7 and e not in self.traded_exps]
            exp = min(cands, key=lambda e: abs((e - today).days - self.entry_dte)) if cands else None
        if exp is None:
            return
        self.first_day_done = True; self.want_entry = False
        if not self.vix_ok():
            self.skip("vix_filter"); self.traded_exps.add(exp); return
        price = self.securities[self.spy].price
        cs = [c for c in chain if c.expiry.date() == exp and c.bid_price > 0 and c.ask_price > 0]
        strikes = sorted({c.strike for c in cs})
        if not strikes:
            self.skip("no_quotes"); return
        K = min(strikes, key=lambda k: abs(k - price))
        w = self.wing_pct * price
        get = lambda right, k: next((c for c in cs if c.right == right and c.strike == k), None)
        p_s, c_s = get(OptionRight.PUT, K), get(OptionRight.CALL, K)
        p_l = max((c for c in cs if c.right == OptionRight.PUT and c.strike <= K - w), key=lambda c: c.strike, default=None)
        c_l = min((c for c in cs if c.right == OptionRight.CALL and c.strike >= K + w), key=lambda c: c.strike, default=None)
        if None in (p_s, c_s, p_l, c_l):
            self.skip("missing_strikes"); return
        credit = (p_s.bid_price - p_l.ask_price) + (c_s.bid_price - c_l.ask_price)
        wing = max(K - p_l.strike, c_l.strike - K)
        max_loss = (wing - credit) * 100                       # no stops -> only one side can finish ITM
        if credit <= 0 or max_loss <= 0:
            self.skip("bad_credit"); return
        qty = int(self.risk_pct * self.portfolio.total_portfolio_value / max_loss)
        qty = min(qty, int(0.8 * self.portfolio.margin_remaining / (2 * wing * 100)))
        if qty < 1:
            self.skip("too_small"); return
        tid = len(self.trades) + 1
        self.pos = dict(id=tid, entry_time=self.time, exp=exp, exp_dt=p_s.expiry, K=K, kp=p_l.strike, kc=c_l.strike, qty=qty,
                        credit=credit, px=price, vix=self.securities[self.vix].price,
                        sides={"put": dict(short=p_s.symbol, long=p_l.symbol), "call": dict(short=c_s.symbol, long=c_l.symbol)})
        self.traded_exps.add(exp)
        ok = True
        for side, strat in (("put", OptionStrategies.bull_put_spread(self.opt_sym, K, p_l.strike, p_s.expiry)),
                            ("call", OptionStrategies.bear_call_spread(self.opt_sym, K, c_l.strike, c_s.expiry))):
            tk = self.buy(strat, qty, tag=f"T{tid} open {side}")
            if not tk or any(x.status != OrderStatus.FILLED for x in tk):
                ok = False
        if not ok:
            self.log(f"T{tid} open not fully filled {self.time} - flattening")
            for sd in self.pos["sides"].values():
                for s in (sd["short"], sd["long"]):
                    if self.portfolio[s].invested and self.tradable(s):
                        self.liquidate(s)
            self.skip("open_failed"); self.pos = None

    # ---------- summary ----------
    def on_end_of_algorithm(self):
        self.log(f"===== MONTHLY IRON FLY SUMMARY ===== mode={self.mode} wing={self.wing_pct} vix_filter={self.vix_filter}/{self.vix_mode} "
                 f"profit_take={self.profit_take} exit_dte={self.exit_dte} entry_dte={self.entry_dte} risk={self.risk_pct}")
        self.log(f"trades={len(self.trades)} open_at_end={self.pos is not None} skips={self.skips}")
        self.log("Per-trade P&L is rebuilt from the orders in the backtest JSON - send that file.")
        self.log("id,entry,exp,px,vix,K,kp,kc,qty,credit,reason")
        for t in self.trades:
            self.log(f"{t['id']},{t['entry_time']},{t['exp']},{t['px']:.2f},{t['vix']:.2f},{t['K']},{t['kp']},{t['kc']},"
                     f"{t['qty']},{t['credit']:.2f},{t['reason']}")
