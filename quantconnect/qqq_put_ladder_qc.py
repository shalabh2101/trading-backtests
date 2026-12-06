# region imports
from AlgorithmImports import *
from datetime import timedelta
import math
# endregion
"""
Laddered QQQ short puts (Naresh Kusunam, YouTube Strategy Library) - US cash-account version.

Original: sell naked QQQ puts at ~30 delta / ~30 DTE (or ~15 delta / ~90 DTE), a few contracts every week,
2x-credit stop on every tranche, take profit near zero. Sam's account: no margin, no naked options,
so every tranche is a PUT CREDIT SPREAD (short put at the target delta, long put wing_pct below).

Real QQQ minute data + real QQQ option quotes. Combo orders fill at bid/ask (natural).

RULES
  * Entry: every week (first trading day, 10:00) open one new tranche if fewer than n_tranches are open.
      ladder=1 -> n_tranches = ceil(target_dte / 7)  (about 5 for 30 DTE, about 13 for 90 DTE)
      ladder=0 -> one-shot: one tranche at a time, full book size, re-enter at the next week start after it closes.
    Expiry: the expiry closest to target_dte (within +/- 14 days).
    Short strike: put whose Black-Scholes delta (implied vol solved from the mid quote) is closest to -delta.
    Long strike: highest put at or below short strike - wing_pct * price.
  * Sizing: book_risk (default 20% of equity) is the max loss of the WHOLE book, split evenly across
    n_tranches. So ladder and one-shot carry the same total risk and can be compared fairly.
  * Stop (use_stop=1): close the tranche when the spread's mid price >= stop_mult x credit
    (stop_mult=2 -> lose about 1x the credit). Checked every 15 min from 9:45 to 15:45.
  * Profit take: close when the spread's mid price <= (1 - profit_take) x credit
    (0.9 = "close near zero", the source rule; 0 = off).
  * Otherwise close at 15:50 on the last trading day on or before expiry (never held into exercise).
  * Optional filters: vix_max (skip new tranches when VIX > vix_max; 0 = off),
    trend_filter=1 (skip new tranches when QQQ is below its 200-day SMA).
  * Optional kill switch: kill_dd=0.20 closes everything and stops trading at a 20% drawdown (0 = off).

Paste into main.py of a new Python algorithm. Change settings in the Parameters panel.
Results print in the Logs tab: summary block + trades CSV. Send the backtest JSON for the trade rebuild.
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY these two lines, then press Backtest.
#     Run A : both False            (30 delta, 30 days, with stop)
#     Run B : RUN_B = True          (15 delta, 90 days, with stop)
#     Run C : RUN_C = True          (30 delta, 30 days, NO stop)
#  Only one of them should be True at a time.
# =====================================================================================
RUN_B = True
RUN_C = False
# =====================================================================================

RATES = {2016: 0.005, 2017: 0.01, 2018: 0.02, 2019: 0.02, 2020: 0.005, 2021: 0.001,
         2022: 0.02, 2023: 0.05, 2024: 0.05, 2025: 0.043, 2026: 0.038}


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_put(S, K, T, r, q, v):
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * v * v) * T) / sq
    d2 = d1 - sq
    price = K * math.exp(-r * T) * norm_cdf(-d2) - S * math.exp(-q * T) * norm_cdf(-d1)
    delta = -math.exp(-q * T) * norm_cdf(-d1)
    return price, delta


def put_delta_from_mid(S, K, T, r, q, mid):
    """Solve implied vol from the mid quote by bisection, return the put delta (None if no solution)."""
    if mid <= 0 or T <= 0:
        return None
    lo, hi = 0.01, 3.0
    if bs_put(S, K, T, r, q, lo)[0] > mid or bs_put(S, K, T, r, q, hi)[0] < mid:
        return None
    for _ in range(60):
        mid_v = 0.5 * (lo + hi)
        if bs_put(S, K, T, r, q, mid_v)[0] > mid:
            hi = mid_v
        else:
            lo = mid_v
    return bs_put(S, K, T, r, q, 0.5 * (lo + hi))[1]


class QQQPutLadder(QCAlgorithm):

    def initialize(self):
        p = self.get_parameter
        self.start_year = int(p("start_year", 2018))
        self.end_year = int(p("end_year", 2026))
        self.delta = float(p("delta", 0.30))            # 0.30 (30 DTE) or 0.15 (90 DTE)
        self.target_dte = int(p("target_dte", 30))      # 30 or 90
        self.ladder = int(p("ladder", 1))               # 1 = weekly tranches, 0 = one-shot
        self.wing_pct = float(p("wing_pct", 0.025))     # long put this far below the short (2.5% ~ $10-12 on QQQ)
        self.use_stop = int(p("use_stop", 1))
        self.stop_mult = float(p("stop_mult", 2.0))
        self.profit_take = float(p("profit_take", 0.9))
        self.book_risk = float(p("book_risk", 0.20))
        self.vix_max = float(p("vix_max", 0))
        self.trend_filter = int(p("trend_filter", 0))
        self.kill_dd = float(p("kill_dd", 0))
        self.option_res = p("option_res", "minute")     # minute | hour (hour = faster, optimistic fills)
        self.weeklies = int(p("weeklies", 0))           # 1 = include weekly expiries (slower)

        # the switches at the top of the file override the defaults above
        if RUN_B:
            self.delta, self.target_dte = 0.15, 90
        if RUN_C:
            self.use_stop = 0
        self.run_name = "B" if RUN_B else ("C" if RUN_C else "A")

        self.n_tranches = max(1, math.ceil(self.target_dte / 7)) if self.ladder else 1

        self.set_start_date(self.start_year, 1, 1)
        if self.end_year >= 2026:
            self.set_end_date(2026, 11, 27)
        else:
            self.set_end_date(self.end_year, 12, 31)
        self.set_cash(100000)

        # Turn off simulated early assignment on EVERY option contract (canonical-only does not reach contracts).
        self.add_security_initializer(self.no_early_assignment)

        eq = self.add_equity("QQQ", Resolution.MINUTE)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.qqq = eq.symbol
        opt = self.add_option("QQQ", Resolution.HOUR if self.option_res == "hour" else Resolution.MINUTE)
        max_dte = self.target_dte + 20
        wk = self.weeklies
        opt.set_filter(lambda u: (u.include_weeklys() if wk else u.standards_only())
                       .puts_only().strikes(-150, 5).expiration(0, max_dte))
        opt.set_option_assignment_model(NullOptionAssignmentModel())
        self.opt_sym = opt.symbol
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.sma200 = self.sma(self.qqq, 200, Resolution.DAILY)
        self.warm_up_indicator(self.qqq, self.sma200, Resolution.DAILY)   # no algorithm warm-up needed
        self.set_benchmark("QQQ")

        self.open_tranches = []
        self.trades = []
        self.skips = {}
        self.next_id = 1
        self.entry_pending = False
        self.peak = 100000.0
        self.halted = False

        ex_min = 65 if self.option_res == "hour" else 10
        self.schedule.on(self.date_rules.week_start(self.qqq), self.time_rules.after_market_open(self.qqq, 30), self.weekly_entry)
        self.schedule.on(self.date_rules.every_day(self.qqq), self.time_rules.before_market_close(self.qqq, ex_min), self.expiry_exit)
        step = 60 if self.option_res == "hour" else 15
        self.schedule.on(self.date_rules.every_day(self.qqq), self.time_rules.every(timedelta(minutes=step)), self.check_exits)
        self.schedule.on(self.date_rules.every_day(self.qqq), self.time_rules.before_market_close(self.qqq, 1), self.check_kill)

    def no_early_assignment(self, security):
        if security.type == SecurityType.OPTION:
            security.set_option_assignment_model(NullOptionAssignmentModel())

    # ---------- helpers ----------
    def skip(self, why):
        self.skips[why] = self.skips.get(why, 0) + 1

    def tradable(self, sym):
        return self.securities.contains_key(sym) and self.securities[sym].is_tradable

    def spread_mid(self, t):
        s, l = self.securities[t["short"]], self.securities[t["long"]]
        if s.bid_price <= 0 or s.ask_price <= 0:
            return None
        lmid = 0.5 * (l.bid_price + l.ask_price) if l.ask_price > 0 else 0.0
        return 0.5 * (s.bid_price + s.ask_price) - lmid

    def close_tranche(self, t, reason):
        if self.tradable(t["short"]) and self.tradable(t["long"]):
            strat = OptionStrategies.bull_put_spread(self.opt_sym, t["ks"], t["kl"], t["exp_dt"])
            self.sell(strat, t["qty"], tag=f"T{t['id']} close put {reason}")
        else:
            for s in (t["short"], t["long"]):
                if self.portfolio[s].invested and self.tradable(s):
                    self.liquidate(s, tag=f"T{t['id']} close put {reason} leg")
        t["exit_time"] = self.time
        t["reason"] = reason
        self.trades.append(t)
        self.open_tranches.remove(t)

    # ---------- exits ----------
    def check_exits(self):
        if self.is_warming_up or not self.open_tranches:
            return
        tod = self.time.hour * 60 + self.time.minute
        if tod < 9 * 60 + 45 or tod > 15 * 60 + 45:
            return
        for t in list(self.open_tranches):
            m = self.spread_mid(t)
            if m is None:
                continue
            if self.use_stop and m >= self.stop_mult * t["credit"]:
                self.close_tranche(t, "stop")
            elif self.profit_take > 0 and m <= (1 - self.profit_take) * t["credit"]:
                self.close_tranche(t, "profit_take")

    def expiry_exit(self):
        if not self.open_tranches:
            return
        today = self.time.date()
        nxt = self.securities[self.qqq].exchange.hours.get_next_market_open(self.time, False).date()
        for t in list(self.open_tranches):
            if today >= t["exp"] or nxt > t["exp"]:
                self.close_tranche(t, "expiry")

    def check_kill(self):
        if self.is_warming_up:
            return
        eqv = self.portfolio.total_portfolio_value
        self.peak = max(self.peak, eqv)
        if self.kill_dd and not self.halted and eqv <= (1 - self.kill_dd) * self.peak:
            self.log(f"KILL SWITCH {self.time} equity {eqv:.0f} peak {self.peak:.0f}")
            for t in list(self.open_tranches):
                self.close_tranche(t, "kill_switch")
            self.halted = True

    # ---------- entries ----------
    def weekly_entry(self):
        if not self.is_warming_up and not self.halted and len(self.open_tranches) < self.n_tranches:
            self.entry_pending = True

    def filters_ok(self):
        if self.vix_max and self.securities[self.vix].price > self.vix_max:
            self.skip("vix_filter"); return False
        if self.trend_filter and self.sma200.is_ready and self.securities[self.qqq].price < self.sma200.current.value:
            self.skip("trend_filter"); return False
        return True

    def on_data(self, data: Slice):
        if self.portfolio[self.qqq].invested and self.securities[self.qqq].exchange.exchange_open:
            self.liquidate(self.qqq, tag="clear stock from exercise")   # safety net
        if not self.entry_pending or self.is_warming_up:
            return
        chain = data.option_chains.get(self.opt_sym)
        if chain is None:
            return
        self.entry_pending = False
        if not self.filters_ok():
            return
        today = self.time.date()
        exps = sorted({c.expiry.date() for c in chain if (c.expiry.date() - today).days >= 7})
        cands = [e for e in exps if abs((e - today).days - self.target_dte) <= 14]
        if not cands:
            self.skip("no_expiry"); return
        exp = min(cands, key=lambda e: abs((e - today).days - self.target_dte))
        S = self.securities[self.qqq].price
        T = ((exp - today).days + 0.5) / 365.0
        r = RATES.get(today.year, 0.03)
        q = 0.006
        puts = [c for c in chain if c.expiry.date() == exp and c.bid_price > 0 and c.ask_price > 0 and c.strike < S]
        scored = []
        for c in puts:
            d = put_delta_from_mid(S, c.strike, T, r, q, 0.5 * (c.bid_price + c.ask_price))
            if d is not None:
                scored.append((abs(abs(d) - self.delta), d, c))
        if not scored:
            self.skip("no_delta"); return
        _, short_delta, sc = min(scored, key=lambda x: x[0])
        target_long = sc.strike - self.wing_pct * S
        longs = [c for c in chain if c.expiry.date() == exp and c.strike <= target_long and c.ask_price > 0]
        if not longs:
            self.skip("no_long"); return
        lc = max(longs, key=lambda c: c.strike)
        width = sc.strike - lc.strike
        credit = sc.bid_price - lc.ask_price
        if credit <= 0.05 * width:
            self.skip("credit_too_small"); return
        max_loss = (width - credit) * 100
        per_tranche = self.book_risk * self.portfolio.total_portfolio_value / self.n_tranches
        qty = int(per_tranche / max_loss)
        if qty < 1:
            self.skip("too_small"); return
        tid = self.next_id; self.next_id += 1
        t = dict(id=tid, entry_time=self.time, exp=exp, exp_dt=sc.expiry, ks=sc.strike, kl=lc.strike, qty=qty,
                 credit=credit, width=width, delta=short_delta, px=S, vix=self.securities[self.vix].price,
                 short=sc.symbol, long=lc.symbol, open_n=len(self.open_tranches) + 1)
        tk = self.buy(OptionStrategies.bull_put_spread(self.opt_sym, sc.strike, lc.strike, sc.expiry), qty, tag=f"T{tid} open put")
        if not tk or any(x.status != OrderStatus.FILLED for x in tk):
            self.log(f"T{tid} open not fully filled {self.time} - flattening")
            for s in (sc.symbol, lc.symbol):
                if self.portfolio[s].invested and self.tradable(s):
                    self.liquidate(s)
            self.skip("open_failed"); return
        self.open_tranches.append(t)

    # ---------- summary ----------
    def on_end_of_algorithm(self):
        self.log(f"===== QQQ PUT LADDER SUMMARY ===== RUN {self.run_name} delta={self.delta} dte={self.target_dte} ladder={self.ladder} "
                 f"n_tranches={self.n_tranches} wing={self.wing_pct} stop={self.use_stop}x{self.stop_mult} "
                 f"profit_take={self.profit_take} book_risk={self.book_risk} vix_max={self.vix_max} "
                 f"trend={self.trend_filter} kill={self.kill_dd} res={self.option_res} halted={self.halted}")
        reasons = {}
        for t in self.trades:
            reasons[t["reason"]] = reasons.get(t["reason"], 0) + 1
        self.log(f"closed={len(self.trades)} open_at_end={len(self.open_tranches)} exits={reasons} skips={self.skips}")
        self.log("Per-trade P&L is rebuilt from the orders in the backtest JSON - send that file.")
        self.log("id,entry,exit,exp,px,vix,ks,kl,delta,qty,credit,width,open_n,reason")
        for t in self.trades:
            self.log(f"{t['id']},{t['entry_time']},{t['exit_time']},{t['exp']},{t['px']:.2f},{t['vix']:.2f},{t['ks']},{t['kl']},"
                     f"{t['delta']:.3f},{t['qty']},{t['credit']:.2f},{t['width']:.1f},{t['open_n']},{t['reason']}")
