# region imports
from AlgorithmImports import *
from datetime import timedelta, date
# endregion
"""
Queue item 1 - Weekly CPR + Supertrend(10,3) + SMA(21) directional credit spread (Vineet Mehra), US version.

Real SPY minute data + real SPY option quotes (fills at bid/ask). One trade per week:
  * Signal on the FIRST 60-minute bar of the week (9:30-10:30 ET), entry right after (~10:30).
  * Bull  = close > top of weekly CPR AND close > Supertrend(10,3) on 60-min bars AND close > SMA(21) 60-min
            -> bull PUT spread: short strike = highest strike <= max(Supertrend, weekly pivot), long ~1% lower.
  * Bear  = mirror -> bear CALL spread: short = lowest strike >= min(Supertrend, pivot), long ~1% higher.
  * Inside the CPR or mixed signals -> no trade.
  * Expiry = the last weekly expiry of the current week (normally Friday).
  * Manage every 15 min: close half when cost-to-close <= 50% of entry credit;
    stop the rest if the SHORT leg's mid >= 1.7x its entry premium on two checks in a row (~15-min wait);
    close everything at 15:45 on the day before expiry.
  * Optional no-trade filters (Parameters panel, 0/1): narrow CPR, R1-to-prior-low < 2%, FOMC week, overstretched.

Paste into main.py of a new Python algorithm. Change settings in the PARAMETERS block or the Parameters panel.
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


class CprCreditSpread(QCAlgorithm):

    def initialize(self):
        # ---------------- PARAMETERS ----------------
        p = self.get_parameter
        self.start_year = int(p("start_year", 2018))
        self.end_year = int(p("end_year", 2026))
        self.ticker = p("ticker", "SPY")
        self.width_pct = float(p("width_pct", 0.01))          # spread width as % of price
        self.take_half = float(p("take_half", 0.5))           # close half when cost-to-close <= 50% of credit
        self.stop_mult = float(p("stop_mult", 1.7))           # short-leg premium +70% -> stop
        self.risk_pct = float(p("risk_pct", 0.02))            # max loss per week as % of equity (Sam's 2% rule)
        self.use_narrow = int(p("use_narrow", 0))             # skip if CPR width < 20th pct of last 52 weeks
        self.use_r1gap = int(p("use_r1gap", 0))               # skip if (R1 - prior-week low)/price < 2%
        self.use_fomc = int(p("use_fomc", 0))                 # skip FOMC weeks
        self.use_stretch = int(p("use_stretch", 0))           # skip if last week closed beyond its own R1/S1
        self.min_credit = float(p("min_credit", 0.05))
        self.sides = p("sides", "both")                    # both | put | call
        # ---------------------------------------------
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

        eq = self.add_equity(self.ticker, Resolution.MINUTE)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)   # strikes must match raw prices
        self.spy = eq.symbol
        opt_res = Resolution.HOUR if p("option_res", "minute") == "hour" else Resolution.MINUTE
        opt = self.add_option(self.ticker, opt_res)
        opt.set_filter(lambda u: u.include_weeklys().strikes(-30, 30).expiration(2, 6))
        self.opt_sym = opt.symbol
        # We always exit before expiry; turn off simulated early assignment so stray stock positions
        # (and the margin calls they caused in the first run) can't distort the spread results.
        opt.set_option_assignment_model(NullOptionAssignmentModel())
        self.set_benchmark(self.ticker)

        # 60-minute bars anchored at the 9:30 open
        self.cons = TradeBarConsolidator(timedelta(minutes=60), timedelta(hours=9, minutes=30))
        self.st = SuperTrend("st", 10, 3, MovingAverageType.WILDERS)
        self.sma = SimpleMovingAverage("sma21", 21)
        self.cons.data_consolidated += self.on_hour          # indicators are updated by hand in on_hour
        self.subscription_manager.add_consolidator(self.spy, self.cons)
        self.set_warm_up(timedelta(days=30))

        # weekly levels
        self.cur_week = None; self.wk_h = None; self.wk_l = None; self.wk_c = None
        self.prev = None          # dict with P, BC, TC, top, bot, R1, S1, H, L, C for the PRIOR week
        self.prev2 = None         # levels computed from the week before that (for overstretch filter)
        self.cpr_widths = []
        self.week_evaluated = None

        self.pending = None       # signal waiting for an option chain
        self.pos = None           # open trade
        self.trades = []
        self.skips = {}

        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.every(timedelta(minutes=15)), self.manage)
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, 15), self.expiry_exit)   # handles half-days

    def no_early_assignment(self, security):
        if security.type == SecurityType.OPTION:
            security.set_option_assignment_model(NullOptionAssignmentModel())

    # ---------------- weekly levels + signal ----------------
    def on_hour(self, sender, bar):
        self.st.update(bar)
        self.sma.update(bar.end_time, bar.close)
        wk = tuple(bar.time.isocalendar())[:2]
        if wk != self.cur_week:
            if self.cur_week is not None and self.wk_h is not None:
                H, L, C = self.wk_h, self.wk_l, self.wk_c
                P = (H + L + C) / 3; BC = (H + L) / 2; TC = 2 * P - BC
                self.prev2 = self.prev
                self.prev = dict(P=P, BC=BC, TC=TC, top=max(TC, BC), bot=min(TC, BC),
                                 R1=2 * P - L, S1=2 * P - H, H=H, L=L, C=C)
                self.cpr_widths.append(abs(TC - BC) / P)
            self.cur_week = wk; self.wk_h = bar.high; self.wk_l = bar.low; self.wk_c = bar.close
            first_bar_of_week = True
        else:
            self.wk_h = max(self.wk_h, bar.high); self.wk_l = min(self.wk_l, bar.low); self.wk_c = bar.close
            first_bar_of_week = False

        if not first_bar_of_week or self.is_warming_up or self.prev is None:
            return
        if not (self.st.is_ready and self.sma.is_ready):
            return
        if self.pos is not None:                 # previous trade still open (shouldn't happen) -> skip week
            self.skip("position_open"); return
        self.evaluate_signal(bar)

    def evaluate_signal(self, bar):
        lv = self.prev; px = bar.close; st = self.st.current.value; sma = self.sma.current.value
        bull = px > lv["top"] and px > st and px > sma
        bear = px < lv["bot"] and px < st and px < sma
        if not (bull or bear):
            self.skip("inside_cpr" if lv["bot"] <= px <= lv["top"] else "mixed_signals"); return
        side = "put" if bull else "call"
        if self.sides != "both" and side != self.sides:
            self.skip(f"side_off_{side}"); return
        if self.use_narrow and len(self.cpr_widths) >= 21:
            hist = sorted(self.cpr_widths[-53:-1]); cut = hist[int(0.2 * (len(hist) - 1))]
            if self.cpr_widths[-1] < cut:
                self.skip("narrow_cpr"); return
        if self.use_r1gap and (lv["R1"] - lv["L"]) / px < 0.02:
            self.skip("r1_gap"); return
        if self.use_fomc:
            mon = self.time.date() - timedelta(days=self.time.weekday())
            if any(mon + timedelta(days=k) in FOMC for k in range(5)):
                self.skip("fomc_week"); return
        if self.use_stretch and self.prev2 is not None:
            if side == "put" and lv["C"] > self.prev2["R1"]:
                self.skip("stretched"); return
            if side == "call" and lv["C"] < self.prev2["S1"]:
                self.skip("stretched"); return
        level = max(st, lv["P"]) if side == "put" else min(st, lv["P"])
        self.pending = dict(side=side, level=level, px=px, created=self.time, st=st, pivot=lv["P"])

    def skip(self, why):
        self.skips[why] = self.skips.get(why, 0) + 1

    # ---------------- entry ----------------
    def on_data(self, data: Slice):
        if self.pending is None or self.is_warming_up:
            return
        if self.time - self.pending["created"] > timedelta(minutes=90):
            self.skip("no_chain"); self.pending = None; return
        chain = data.option_chains.get(self.opt_sym)
        if chain is None:
            return
        sig = self.pending; today = self.time.date()
        friday = today + timedelta(days=4 - today.weekday())
        exps = sorted({c.expiry.date() for c in chain if (c.expiry.date() - today).days >= 2 and c.expiry.date() <= friday})
        if not exps:
            self.skip("no_weekly_expiry"); self.pending = None; return
        exp = exps[-1]
        price = self.securities[self.spy].price
        width = max(1.0, round(self.width_pct * price))
        right = OptionRight.PUT if sig["side"] == "put" else OptionRight.CALL
        cs = [c for c in chain if c.expiry.date() == exp and c.right == right and c.bid_price > 0 and c.ask_price > 0]
        if sig["side"] == "put":
            shorts = [c for c in cs if c.strike <= sig["level"] and c.strike < price]
            if not shorts: self.skip("no_strike"); self.pending = None; return
            short = max(shorts, key=lambda c: c.strike)
            longs = [c for c in cs if c.strike <= short.strike - width]
            if not longs: self.skip("no_strike"); self.pending = None; return
            long = max(longs, key=lambda c: c.strike)
        else:
            shorts = [c for c in cs if c.strike >= sig["level"] and c.strike > price]
            if not shorts: self.skip("no_strike"); self.pending = None; return
            short = min(shorts, key=lambda c: c.strike)
            longs = [c for c in cs if c.strike >= short.strike + width]
            if not longs: self.skip("no_strike"); self.pending = None; return
            long = min(longs, key=lambda c: c.strike)
        credit = short.bid_price - long.ask_price
        if credit < self.min_credit:
            self.skip("credit_too_small"); self.pending = None; return
        max_loss = (abs(short.strike - long.strike) - credit) * 100
        qty = int(self.risk_pct * self.portfolio.total_portfolio_value / max_loss)
        qty = min(qty, int(0.8 * self.portfolio.margin_remaining / (abs(short.strike - long.strike) * 100)))
        qty = qty - qty % 2                               # even, so half can be closed
        if qty < 2:
            self.skip("too_small_for_2_spreads"); self.pending = None; return
        self.pos = dict(id=len(self.trades) + 1, side=sig["side"], short=short.symbol, long=long.symbol,
                        ks=short.strike, kl=long.strike, exp=exp, qty=qty, open_qty=qty, credit=credit,
                        short0=(short.bid_price + short.ask_price) / 2, cash=0.0, fees=0.0, half=False,
                        armed=False, entry_time=self.time, px=price, reason=None, exp_dt=short.expiry)
        # one combo order for both legs -> QuantConnect margins it as a defined-risk spread
        tickets = self.buy(self.strategy(), qty, tag=f"T{self.pos['id']} open {sig['side']} spread")
        self.pending = None
        if not tickets or any(tk.status != OrderStatus.FILLED for tk in tickets):
            self.log(f"T{self.pos['id']} open combo not filled on {self.time} - cancelling trade")
            for sym in (short.symbol, long.symbol):
                if self.portfolio[sym].invested:
                    self.liquidate(sym)
            self.skip("open_order_failed"); self.pos = None

    def strategy(self):
        t = self.pos
        if t["side"] == "put":
            return OptionStrategies.bull_put_spread(self.opt_sym, t["ks"], t["kl"], t["exp_dt"])
        return OptionStrategies.bear_call_spread(self.opt_sym, t["ks"], t["kl"], t["exp_dt"])

    # ---------------- management ----------------
    def manage(self):
        if self.portfolio[self.spy].invested and self.securities[self.spy].exchange.exchange_open:
            self.liquidate(self.spy, tag="clear stock from exercise/assignment")
        if self.pos is None or self.is_warming_up or not self.securities[self.spy].exchange.exchange_open:
            return
        if self.legs_gone():
            return
        s = self.securities[self.pos["short"]]; l = self.securities[self.pos["long"]]
        if s.ask_price <= 0 or s.bid_price <= 0:
            return
        cost = s.ask_price - max(l.bid_price, 0)
        short_mid = (s.bid_price + s.ask_price) / 2
        if short_mid >= self.stop_mult * self.pos["short0"]:
            if self.pos["armed"]:
                self.close(self.pos["open_qty"], "stop"); return
            self.pos["armed"] = True
        else:
            self.pos["armed"] = False
        if not self.pos["half"] and cost <= self.take_half * self.pos["credit"]:
            self.close(self.pos["qty"] // 2, "half"); self.pos["half"] = True

    def expiry_exit(self):
        # runs 15 min before the close (early close on half-days). Exit on the LAST trading day before expiry,
        # so holiday weeks (e.g. Thanksgiving: Wed is the last full day before a Friday expiry) are handled.
        if self.pos is None or self.legs_gone():
            return
        nxt = self.securities[self.spy].exchange.hours.get_next_trading_day(self.time.date())
        # exit on the last trading day before expiry (days<=1 also covers Tue->Wed and Thu->Fri)
        if (nxt.date() > self.time.date() and nxt.date() >= self.pos["exp"]) or (self.pos["exp"] - self.time.date()).days <= 1:
            self.close(self.pos["open_qty"], "day_before_expiry")

    def legs_gone(self):
        # safety net: if a leg already expired/delisted, let LEAN settle it and book the trade from the fills
        for sym in (self.pos["short"], self.pos["long"]):
            if not self.securities.contains_key(sym) or not self.securities[sym].is_tradable:
                self.log(f"T{self.pos['id']} leg {sym} no longer tradable on {self.time} - settled by LEAN")
                self.pos["reason"] = "settled_at_expiry"; self.pos["open_qty"] = 0; self.finish()
                return True
        return False

    def close(self, q, reason):
        if self.pos is None or q <= 0:
            return
        q = min(q, self.pos["open_qty"])
        legs_ok = all(self.securities.contains_key(x) and self.securities[x].is_tradable
                      for x in (self.pos["short"], self.pos["long"]))
        if legs_ok:
            self.sell(self.strategy(), q, tag=f"T{self.pos['id']} close spread {reason}")   # combo close
        else:
            for sym, qq in ((self.pos["short"], q), (self.pos["long"], -q)):
                if self.securities.contains_key(sym) and self.securities[sym].is_tradable:
                    self.market_order(sym, qq, tag=f"T{self.pos['id']} close leg {reason}")
        self.pos["open_qty"] -= q
        if reason != "half":
            self.pos["reason"] = reason
        if self.pos["open_qty"] == 0:
            self.finish()

    def finish(self):
        t = self.pos
        t["exit_time"] = self.time
        t["reason"] = t["reason"] or "half_then_exit"
        self.trades.append(t); self.pos = None

    def on_order_event(self, ev: OrderEvent):
        if ev.status != OrderStatus.FILLED and ev.status != OrderStatus.PARTIALLY_FILLED:
            return
        t = self.pos if self.pos is not None else (self.trades[-1] if self.trades else None)
        if t is None or ev.symbol not in (t["short"], t["long"], self.spy):   # incl. stock from exercise
            return
        t["cash"] += -ev.fill_quantity * ev.fill_price * 100
        t["fees"] += ev.order_fee.value.amount

    def on_assignment_order_event(self, ev: OrderEvent):
        self.log(f"ASSIGNMENT {self.time} {ev.symbol}")
        if self.pos is not None:
            self.pos["reason"] = "assigned"
        self.liquidate()
        if self.pos is not None:
            self.pos["open_qty"] = 0; self.finish()

    # ---------------- summary ----------------
    def on_end_of_algorithm(self):
        if self.pos is not None:
            self.liquidate(); self.pos["reason"] = "end"; self.pos["open_qty"] = 0; self.finish()
        T = self.trades; n = len(T)
        for t in T:                                               # P&L from actual fills, net of fees
            t["pnl"] = t["cash"] - t["fees"]
            t["risk"] = (abs(t["ks"] - t["kl"]) - t["credit"]) * 100 * t["qty"]
            t["R"] = t["pnl"] / t["risk"] if t["risk"] > 0 else 0
        if n == 0:
            self.log("NO TRADES. skips=" + str(self.skips)); return
        per_unit = [t["pnl"] / t["qty"] for t in T]                 # $ per 1 spread (2 = one 'pair')
        wins = [x for x in per_unit if x > 0]; losses = [x for x in per_unit if x <= 0]
        mean = sum(per_unit) / n
        sd = (sum((x - mean) ** 2 for x in per_unit) / max(n - 1, 1)) ** 0.5
        be = (-sum(losses) / len(losses)) / ((sum(wins) / len(wins)) - (sum(losses) / len(losses))) if wins and losses else 0
        Rs = [t["R"] for t in T]
        lines = [
            "===== CPR CREDIT SPREAD SUMMARY =====",
            f"params width={self.width_pct} take_half={self.take_half} stop={self.stop_mult} risk={self.risk_pct} "
            f"narrow={self.use_narrow} r1gap={self.use_r1gap} fomc={self.use_fomc} stretch={self.use_stretch}",
            f"trades={n} puts={sum(t['side'] == 'put' for t in T)} calls={sum(t['side'] == 'call' for t in T)}",
            f"win%={100 * len(wins) / n:.1f} breakeven_win%={100 * be:.1f}",
            f"avg_win/spread=${sum(wins) / max(len(wins), 1):.1f} avg_loss/spread=${sum(losses) / max(len(losses), 1):.1f}",
            f"EXPECTANCY per spread=${mean:.2f} +/- {1.96 * sd / n ** 0.5:.2f} (95% CI) | avg R={sum(Rs) / n:.3f}",
            f"total P&L=${sum(t['pnl'] for t in T):,.0f} worst trade R={min(Rs):.2f}",
            f"exits: " + str({r: sum(t['reason'] == r for t in T) for r in set(t['reason'] for t in T)}),
            f"skips: " + str(self.skips),
        ]
        for side in ("put", "call"):
            ss = [t["pnl"] / t["qty"] for t in T if t["side"] == side]
            if ss:
                lines.append(f"{side}: n={len(ss)} win%={100 * sum(x > 0 for x in ss) / len(ss):.1f} exp/spread=${sum(ss) / len(ss):.2f}")
        years = sorted({t["entry_time"].year for t in T})
        lines.append("P&L by year: " + ", ".join(f"{y}: ${sum(t['pnl'] for t in T if t['entry_time'].year == y):,.0f}" for y in years))
        for ln in lines:
            self.log(ln)
        csv = "id,entry,exit,side,px,ks,kl,exp,qty,credit,short0,pnl,R,reason\n" + "\n".join(
            f"{t['id']},{t['entry_time']},{t['exit_time']},{t['side']},{t['px']:.2f},{t['ks']},{t['kl']},{t['exp']},"
            f"{t['qty']},{t['credit']:.2f},{t['short0']:.2f},{t['pnl']:.2f},{t['R']:.3f},{t['reason']}" for t in T)
        self.set_runtime_statistic("Expectancy/spread", f"{mean:.2f}")
        self.set_runtime_statistic("Win %", f"{100 * len(wins) / n:.1f}")
        self.set_runtime_statistic("Trades", str(n))
        self.log("TRADES CSV BELOW")
        for row in csv.split("\n"):
            self.log(row)
