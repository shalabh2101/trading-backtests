# region imports
from AlgorithmImports import *
from datetime import timedelta, date
# endregion
"""
Queue item 8 - Kirubakaran's positional 2DTE ATM short straddle, wrapped as a defined-risk SPY iron butterfly.

Real SPY minute data + real SPY option quotes (combo orders fill at bid/ask).
  * Entry: 2 trading days before the week's last expiry (normally Wednesday for a Friday expiry), at 9:35 ET.
  * Sell the ATM put and ATM call; buy wings ~2% away  ->  opened as a bull put spread + a bear call spread,
    so each side can be stopped on its own (his rule: "if a leg's stop is hit, close only that leg").
  * Stop: 100% per leg - close a side when its short option's mid >= 2x its entry mid (checked every 5 min).
  * Otherwise hold to 15:50 on expiry day, then close what's left (avoids settlement/assignment noise).
  * Optional: skip FOMC weeks (use_fomc=1).

Paste into main.py of a new Python algorithm. Change settings in the Parameters panel.
Results print in the Logs tab: summary block + trades CSV.
"""

FOMC = {date.fromisoformat(d) for d in """
2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19
2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11
2020-01-29 2020-03-03 2020-03-16 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09""".split()}


class TwoDteIronFly(QCAlgorithm):

    def initialize(self):
        p = self.get_parameter
        self.start_year = int(p("start_year", 2018))
        self.end_year = int(p("end_year", 2026))
        self.wing_pct = float(p("wing_pct", 0.02))        # wing distance as % of price
        self.stop_mult = float(p("stop_mult", 2.0))       # 100% stop per leg = 2x entry premium
        self.use_stop = int(p("use_stop", 1))
        self.risk_pct = float(p("risk_pct", 0.02))        # max loss per trade as % of equity
        self.check_min = int(p("check_minutes", 5))
        self.entry_minute = int(p("entry_minute", 5))      # minutes after the 9:30 open
        self.use_fomc = int(p("use_fomc", 0))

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
        opt = self.add_option("SPY", Resolution.MINUTE)
        opt.set_filter(lambda u: u.include_weeklys().strikes(-25, 25).expiration(1, 4))
        opt.set_option_assignment_model(NullOptionAssignmentModel())
        self.opt_sym = opt.symbol
        self.set_benchmark("SPY")

        self.pending = False
        self.pos = None
        self.trades = []
        self.skips = {}

        self.schedule.on(self.date_rules.every_day(self.spy),
                         self.time_rules.after_market_open(self.spy, self.entry_minute), self.arm_entry)
        self.schedule.on(self.date_rules.every_day(self.spy),
                         self.time_rules.every(timedelta(minutes=self.check_min)), self.manage)
        self.schedule.on(self.date_rules.every_day(self.spy),
                         self.time_rules.before_market_close(self.spy, 10), self.expiry_exit)

    def no_early_assignment(self, security):
        if security.type == SecurityType.OPTION:
            security.set_option_assignment_model(NullOptionAssignmentModel())

    # ---------- helpers ----------
    def skip(self, why):
        self.skips[why] = self.skips.get(why, 0) + 1

    def trading_days_until(self, exp):
        hours = self.securities[self.spy].exchange.hours
        d = self.time.date(); n = 0
        while d < exp:
            d += timedelta(days=1)
            if hours.is_date_open(d):
                n += 1
        return n

    def tradable(self, sym):
        return self.securities.contains_key(sym) and self.securities[sym].is_tradable

    # ---------- entry ----------
    def arm_entry(self):
        if self.is_warming_up or self.pos is not None:
            return
        self.pending = True
        self.pending_since = self.time

    def on_data(self, data: Slice):
        if not self.pending:
            return
        if self.time - self.pending_since > timedelta(minutes=30):
            self.pending = False; return
        chain = data.option_chains.get(self.opt_sym)
        if chain is None:
            return
        self.pending = False
        today = self.time.date()
        friday = today + timedelta(days=4 - today.weekday())
        exps = sorted({c.expiry.date() for c in chain if today < c.expiry.date() <= friday})
        if not exps:
            return
        exp = exps[-1]                                   # the week's last expiry
        if self.trading_days_until(exp) != 2:
            return                                       # not 2 sessions before expiry -> not entry day
        if self.use_fomc and any((today - timedelta(days=today.weekday())) + timedelta(days=k) in FOMC for k in range(5)):
            self.skip("fomc_week"); return
        price = self.securities[self.spy].price
        cs = [c for c in chain if c.expiry.date() == exp and c.bid_price > 0 and c.ask_price > 0]
        strikes = sorted({c.strike for c in cs})
        if not strikes:
            self.skip("no_quotes"); return
        K = min(strikes, key=lambda k: abs(k - price))
        w = max(1.0, round(self.wing_pct * price))
        get = lambda right, k: next((c for c in cs if c.right == right and c.strike == k), None)
        p_s, c_s = get(OptionRight.PUT, K), get(OptionRight.CALL, K)
        p_l = max((c for c in cs if c.right == OptionRight.PUT and c.strike <= K - w), key=lambda c: c.strike, default=None)
        c_l = min((c for c in cs if c.right == OptionRight.CALL and c.strike >= K + w), key=lambda c: c.strike, default=None)
        if None in (p_s, c_s, p_l, c_l):
            self.skip("missing_strikes"); return
        credit = (p_s.bid_price - p_l.ask_price) + (c_s.bid_price - c_l.ask_price)
        wing = max(K - p_l.strike, c_l.strike - K)
        # with per-side stops BOTH sides can lose (whipsaw), so worst case is ~2 wings minus credit;
        # without stops only one side can finish in the money, so worst case is 1 wing minus credit
        max_loss = ((2 * wing if self.use_stop else wing) - credit) * 100
        if credit <= 0 or max_loss <= 0:
            self.skip("bad_credit"); return
        qty = int(self.risk_pct * self.portfolio.total_portfolio_value / max_loss)
        qty = min(qty, int(0.8 * self.portfolio.margin_remaining / (2 * wing * 100)))
        if qty < 1:
            self.skip("too_small"); return
        tid = len(self.trades) + 1
        self.pos = dict(id=tid, entry_time=self.time, exp=exp, exp_dt=p_s.expiry, K=K, kp=p_l.strike, kc=c_l.strike,
                        qty=qty, credit=credit, px=price, cash=0.0, fees=0.0,
                        syms={p_s.symbol, c_s.symbol, p_l.symbol, c_l.symbol},
                        sides={"put": dict(short=p_s.symbol, long=p_l.symbol, prem0=(p_s.bid_price + p_s.ask_price) / 2, open=True, stopped=False),
                               "call": dict(short=c_s.symbol, long=c_l.symbol, prem0=(c_s.bid_price + c_s.ask_price) / 2, open=True, stopped=False)})
        ok = True
        for side, strat in (("put", OptionStrategies.bull_put_spread(self.opt_sym, K, p_l.strike, p_s.expiry)),
                            ("call", OptionStrategies.bear_call_spread(self.opt_sym, K, c_l.strike, c_s.expiry))):
            tk = self.buy(strat, qty, tag=f"T{tid} open {side}")
            if not tk or any(t.status != OrderStatus.FILLED for t in tk):
                ok = False
        if not ok:
            self.log(f"T{tid} open not fully filled {self.time} - flattening")
            for s in self.pos["syms"]:
                if self.portfolio[s].invested and self.tradable(s):
                    self.liquidate(s)
            self.skip("open_failed"); self.pos = None

    # ---------- management ----------
    def close_side(self, side, reason):
        t = self.pos; sd = t["sides"][side]
        if not sd["open"]:
            return
        if self.tradable(sd["short"]) and self.tradable(sd["long"]):
            strat = (OptionStrategies.bull_put_spread(self.opt_sym, t["K"], t["kp"], t["exp_dt"]) if side == "put"
                     else OptionStrategies.bear_call_spread(self.opt_sym, t["K"], t["kc"], t["exp_dt"]))
            self.sell(strat, t["qty"], tag=f"T{t['id']} close {side} {reason}")
        sd["open"] = False
        sd["stopped"] = (reason == "stop")
        if not t["sides"]["put"]["open"] and not t["sides"]["call"]["open"]:
            t["exit_time"] = self.time; self.trades.append(t); self.pos = None

    def manage(self):
        if self.portfolio[self.spy].invested and self.securities[self.spy].exchange.exchange_open:
            self.liquidate(self.spy, tag="clear stock from exercise")       # safety net, should not happen
        if self.pos is None or not self.use_stop or not self.securities[self.spy].exchange.exchange_open:
            return
        for side in ("put", "call"):
            if self.pos is None:
                return
            sd = self.pos["sides"][side]
            if not sd["open"] or not self.tradable(sd["short"]):
                continue
            s = self.securities[sd["short"]]
            if s.bid_price <= 0 or s.ask_price <= 0:
                continue
            if (s.bid_price + s.ask_price) / 2 >= self.stop_mult * sd["prem0"]:
                self.close_side(side, "stop")

    def expiry_exit(self):
        if self.pos is None:
            return
        if self.time.date() >= self.pos["exp"]:
            for side in ("put", "call"):
                if self.pos is not None:
                    self.close_side(side, "expiry_close")

    def on_order_event(self, ev: OrderEvent):
        if ev.status not in (OrderStatus.FILLED, OrderStatus.PARTIALLY_FILLED):
            return
        t = self.pos if self.pos is not None else (self.trades[-1] if self.trades else None)
        if t is None or (ev.symbol not in t["syms"] and ev.symbol != self.spy):
            return
        t["cash"] += -ev.fill_quantity * ev.fill_price * 100
        t["fees"] += ev.order_fee.value.amount

    # ---------- summary ----------
    def on_end_of_algorithm(self):
        if self.pos is not None:
            for side in ("put", "call"):
                if self.pos is not None:
                    self.close_side(side, "end")
        T = self.trades; n = len(T)
        if n == 0:
            self.log("NO TRADES " + str(self.skips)); return
        for t in T:
            t["pnl"] = t["cash"] - t["fees"]
            wing = max(t["K"] - t["kp"], t["kc"] - t["K"])
            t["risk"] = (wing - t["credit"]) * 100 * t["qty"]
            t["R"] = t["pnl"] / t["risk"] if t["risk"] > 0 else 0
            t["per_fly"] = t["pnl"] / t["qty"]
            t["n_stops"] = sum(sd["stopped"] for sd in t["sides"].values())
        x = [t["per_fly"] for t in T]; wins = [v for v in x if v > 0]; losses = [v for v in x if v <= 0]
        mean = sum(x) / n; sd = (sum((v - mean) ** 2 for v in x) / max(n - 1, 1)) ** 0.5
        be = (-sum(losses) / len(losses)) / (sum(wins) / len(wins) - sum(losses) / len(losses)) if wins and losses else 0
        lines = ["===== 2DTE IRON FLY SUMMARY =====",
                 f"params wing={self.wing_pct} stop={self.stop_mult} use_stop={self.use_stop} risk={self.risk_pct} fomc={self.use_fomc} entry_min={self.entry_minute}",
                 f"trades={n} win%={100 * len(wins) / n:.1f} breakeven_win%={100 * be:.1f}",
                 f"avg_win/fly=${sum(wins) / max(len(wins), 1):.1f} avg_loss/fly=${sum(losses) / max(len(losses), 1):.1f}",
                 f"EXPECTANCY per fly=${mean:.2f} +/- {1.96 * sd / n ** 0.5:.2f} | avg R={sum(t['R'] for t in T) / n:.3f}",
                 f"avg credit/fly=${100 * sum(t['credit'] for t in T) / n:.1f} total P&L=${sum(t['pnl'] for t in T):,.0f}",
                 f"trades with 0/1/2 sides stopped: {[sum(t['n_stops'] == k for t in T) for k in (0, 1, 2)]}",
                 "skips: " + str(self.skips)]
        years = sorted({t["entry_time"].year for t in T})
        lines.append("P&L by year: " + ", ".join(f"{y}: ${sum(t['pnl'] for t in T if t['entry_time'].year == y):,.0f}" for y in years))
        for ln in lines:
            self.log(ln)
        self.set_runtime_statistic("Expectancy/fly", f"{mean:.2f}")
        self.set_runtime_statistic("Win %", f"{100 * len(wins) / n:.1f}")
        self.log("TRADES CSV BELOW")
        self.log("id,entry,exp,px,K,kp,kc,qty,credit,pnl,per_fly,R,stops")
        for t in T:
            self.log(f"{t['id']},{t['entry_time']},{t['exp']},{t['px']:.2f},{t['K']},{t['kp']},{t['kc']},{t['qty']},"
                     f"{t['credit']:.2f},{t['pnl']:.2f},{t['per_fly']:.2f},{t['R']:.3f},{t['n_stops']}")
