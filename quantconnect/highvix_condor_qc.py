# region imports
from AlgorithmImports import *
import math
from datetime import timedelta
# endregion
"""
SPY iron condor sold only when volatility is high (strategy S9 from the premium backtests) - real option prices.

Idea: after a volatility spike, option insurance is expensive and VIX tends to fall back. Sell an iron condor
(a put credit spread + a call credit spread) only then, and collect as volatility normalises.
Who pays: buyers of protection after a scare (volatility risk premium + VIX mean reversion).

RULES (run A = the S9 rules from the model test)
  * Check every Monday at 10:00. At most one condor open at a time.
  * Volatility filter: VIX above the midpoint of its own 252-day range (top half).
  * Expiry: the monthly expiry closest to 35 days out (25-50 days).
  * Short put and short call at about 16 delta (delta from Black-Scholes, implied vol solved from each quote).
    Long wings wing_pct (2%) beyond each short strike.
  * Exits: take profit at 50% of the credit; stop when the condor costs 3x the credit to close (lose 2x credit);
    otherwise close at 21 days to expiry. Checked every 30 minutes.
  * Sizing: max loss of the condor = 5% of the account. Fills at bid/ask (combo orders) + IB fees.
  * Period: 2010 (start of QC's SPY option data) to now. Includes 2011, 2015, 2018, 2020, 2022.

Paste into main.py of a new Python algorithm and press Backtest. Send the backtest JSON when it finishes.
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY these lines, then press Backtest.
#     Run A : all False                   (S9 rules: VIX filter, 50% profit, 2x stop, out at 21 days)
#     Run B : RUN_HOLD = True             (VIX filter, no profit target or 21-day exit, stop kept, hold to expiry)
#     Run C : RUN_NO_FILTER = True        (control: same condor every week, ignoring VIX)
#  Only one of them should be True at a time. Run C is the key test: does the VIX condition add anything?
# =====================================================================================
RUN_HOLD = False
RUN_NO_FILTER = False
# =====================================================================================

TARGET_DTE = 35
SHORT_DELTA = 0.16
WING_PCT = 0.02
RISK_PCT = 0.05
PROFIT_TAKE = 0.50
STOP_MULT = 3.0
EXIT_DTE = 21

RATES = {2010: 0.001, 2011: 0.001, 2012: 0.001, 2013: 0.001, 2014: 0.001, 2015: 0.002, 2016: 0.005, 2017: 0.01,
         2018: 0.02, 2019: 0.02, 2020: 0.005, 2021: 0.001, 2022: 0.02, 2023: 0.05, 2024: 0.05, 2025: 0.043, 2026: 0.038}


def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs(S, K, T, r, q, v, right):
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * v * v) * T) / sq
    d2 = d1 - sq
    if right == "call":
        return S * math.exp(-q * T) * ncdf(d1) - K * math.exp(-r * T) * ncdf(d2), math.exp(-q * T) * ncdf(d1)
    return K * math.exp(-r * T) * ncdf(-d2) - S * math.exp(-q * T) * ncdf(-d1), -math.exp(-q * T) * ncdf(-d1)


def delta_from_mid(S, K, T, r, q, mid, right):
    if mid <= 0 or T <= 0:
        return None
    lo, hi = 0.01, 3.0
    if bs(S, K, T, r, q, lo, right)[0] > mid or bs(S, K, T, r, q, hi, right)[0] < mid:
        return None
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if bs(S, K, T, r, q, m, right)[0] > mid:
            hi = m
        else:
            lo = m
    return bs(S, K, T, r, q, 0.5 * (lo + hi), right)[1]


class HighVixCondor(QCAlgorithm):

    def initialize(self):
        self.use_filter = not RUN_NO_FILTER
        self.profit_take = 0.0 if RUN_HOLD else PROFIT_TAKE
        self.exit_dte = 0 if RUN_HOLD else EXIT_DTE
        self.run_name = "B" if RUN_HOLD else ("C" if RUN_NO_FILTER else "A")

        self.set_start_date(2010, 3, 1)
        self.set_end_date(2026, 11, 27)
        self.set_cash(100000)
        self.add_security_initializer(self.no_early_assignment)

        eq = self.add_equity("SPY", Resolution.MINUTE)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        opt = self.add_option("SPY", Resolution.MINUTE)
        opt.set_filter(lambda u: u.standards_only().strikes(-70, 70).expiration(0, 60))
        opt.set_option_assignment_model(NullOptionAssignmentModel())
        self.opt_sym = opt.symbol
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.vix_max = self.max(self.vix, 252, Resolution.DAILY)
        self.vix_min = self.min(self.vix, 252, Resolution.DAILY)
        self.warm_up_indicator(self.vix, self.vix_max, Resolution.DAILY)
        self.warm_up_indicator(self.vix, self.vix_min, Resolution.DAILY)
        self.set_benchmark("SPY")

        self.pos = None
        self.trades = []
        self.skips = {}
        self.next_id = 1
        self.entry_pending = False

        self.schedule.on(self.date_rules.week_start(self.spy), self.time_rules.after_market_open(self.spy, 30), self.arm_entry)
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.every(timedelta(minutes=30)), self.manage)
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, 10), self.time_exit)

    def no_early_assignment(self, security):
        if security.type == SecurityType.OPTION:
            security.set_option_assignment_model(NullOptionAssignmentModel())

    def skip(self, why):
        self.skips[why] = self.skips.get(why, 0) + 1

    def tradable(self, sym):
        return self.securities.contains_key(sym) and self.securities[sym].is_tradable

    def mid(self, sym):
        s = self.securities[sym]
        return 0.5 * (s.bid_price + s.ask_price) if s.bid_price > 0 and s.ask_price > 0 else None

    # ---------- entry ----------
    def arm_entry(self):
        if self.pos is not None:
            return
        if self.use_filter:
            if not (self.vix_max.is_ready and self.vix_min.is_ready):
                self.skip("vix_not_ready"); return
            v = self.securities[self.vix].price
            midpoint = 0.5 * (self.vix_max.current.value + self.vix_min.current.value)
            if v <= midpoint:
                self.skip("vix_low"); return
        self.entry_pending = True

    def on_data(self, data: Slice):
        if self.portfolio[self.spy].invested and self.securities[self.spy].exchange.exchange_open:
            self.liquidate(self.spy, tag="clear stock from exercise")
        if not self.entry_pending:
            return
        chain = data.option_chains.get(self.opt_sym)
        if chain is None:
            return
        self.entry_pending = False
        today = self.time.date()
        exps = sorted({c.expiry.date() for c in chain if 25 <= (c.expiry.date() - today).days <= 50})
        if not exps:
            self.skip("no_expiry"); return
        exp = min(exps, key=lambda e: abs((e - today).days - TARGET_DTE))
        S = self.securities[self.spy].price
        T = ((exp - today).days + 0.5) / 365.0
        r = RATES.get(today.year, 0.03); q = 0.015
        legs = [c for c in chain if c.expiry.date() == exp and c.bid_price > 0 and c.ask_price > 0]
        puts = [c for c in legs if c.right == OptionRight.PUT and c.strike < S]
        calls = [c for c in legs if c.right == OptionRight.CALL and c.strike > S]

        def pick(cands, right):
            best = None
            for c in cands:
                d = delta_from_mid(S, c.strike, T, r, q, 0.5 * (c.bid_price + c.ask_price), right)
                if d is not None and (best is None or abs(abs(d) - SHORT_DELTA) < best[0]):
                    best = (abs(abs(d) - SHORT_DELTA), d, c)
            return best

        bp, bc = pick(puts, "put"), pick(calls, "call")
        if bp is None or bc is None:
            self.skip("no_delta"); return
        ps, cs = bp[2], bc[2]
        pl_c = [c for c in legs if c.right == OptionRight.PUT and c.strike <= ps.strike - WING_PCT * S]
        cl_c = [c for c in legs if c.right == OptionRight.CALL and c.strike >= cs.strike + WING_PCT * S]
        if not pl_c or not cl_c:
            self.skip("no_wing"); return
        pl = max(pl_c, key=lambda c: c.strike)
        cl = min(cl_c, key=lambda c: c.strike)
        credit = (ps.bid_price - pl.ask_price) + (cs.bid_price - cl.ask_price)
        width = max(ps.strike - pl.strike, cl.strike - cs.strike)
        if credit <= 0.05 * width:
            self.skip("credit_too_small"); return
        max_loss = (width - credit) * 100
        qty = int(RISK_PCT * self.portfolio.total_portfolio_value / max_loss)
        if qty < 1:
            self.skip("too_small"); return
        tid = self.next_id; self.next_id += 1
        ok = True
        for side, strat in (("put", OptionStrategies.bull_put_spread(self.opt_sym, ps.strike, pl.strike, ps.expiry)),
                            ("call", OptionStrategies.bear_call_spread(self.opt_sym, cs.strike, cl.strike, cs.expiry))):
            tk = self.buy(strat, qty, tag=f"T{tid} open {side}")
            if not tk or any(x.status != OrderStatus.FILLED for x in tk):
                ok = False
        legs_syms = [ps.symbol, pl.symbol, cs.symbol, cl.symbol]
        if not ok:
            self.log(f"T{tid} open not fully filled {self.time} - flattening")
            for s in legs_syms:
                if self.portfolio[s].invested and self.tradable(s):
                    self.liquidate(s)
            self.skip("open_failed"); return
        self.pos = dict(id=tid, entry=self.time, exp=exp, exp_dt=ps.expiry, kps=ps.strike, kpl=pl.strike,
                        kcs=cs.strike, kcl=cl.strike, qty=qty, credit=credit, width=width, S=S,
                        vix=self.securities[self.vix].price, legs=legs_syms, dp=bp[1], dc=bc[1])

    # ---------- exits ----------
    def condor_mid(self):
        p = self.pos
        m = [self.mid(s) for s in p["legs"]]
        if m[0] is None or m[2] is None:
            return None
        m = [x if x is not None else 0.0 for x in m]
        return (m[0] - m[1]) + (m[2] - m[3])

    def close(self, reason):
        p = self.pos
        for side, strat in (("put", OptionStrategies.bull_put_spread(self.opt_sym, p["kps"], p["kpl"], p["exp_dt"])),
                            ("call", OptionStrategies.bear_call_spread(self.opt_sym, p["kcs"], p["kcl"], p["exp_dt"]))):
            legs = p["legs"][:2] if side == "put" else p["legs"][2:]
            if all(self.tradable(s) for s in legs):
                self.sell(strat, p["qty"], tag=f"T{p['id']} close {side} {reason}")
            else:
                for s in legs:
                    if self.portfolio[s].invested and self.tradable(s):
                        self.liquidate(s, tag=f"T{p['id']} close {side} {reason} leg")
        p["exit"] = self.time; p["reason"] = reason
        self.trades.append(p)
        self.pos = None

    def manage(self):
        if self.pos is None:
            return
        tod = self.time.hour * 60 + self.time.minute
        if tod < 9 * 60 + 45 or tod > 15 * 60 + 45:
            return
        m = self.condor_mid()
        if m is None:
            return
        c = self.pos["credit"]
        if m >= STOP_MULT * c:
            self.close("stop")
        elif self.profit_take > 0 and m <= (1 - self.profit_take) * c:
            self.close("profit_take")

    def time_exit(self):
        if self.pos is None:
            return
        today = self.time.date()
        dte = (self.pos["exp"] - today).days
        nxt = self.securities[self.spy].exchange.hours.get_next_market_open(self.time, False).date()
        if self.exit_dte and dte <= self.exit_dte:
            self.close("time_exit")
        elif today >= self.pos["exp"] or nxt > self.pos["exp"]:
            self.close("expiry")

    def on_end_of_algorithm(self):
        reasons = {}
        for t in self.trades:
            reasons[t["reason"]] = reasons.get(t["reason"], 0) + 1
        self.log(f"===== HIGH-VIX CONDOR SUMMARY ===== RUN {self.run_name} filter={self.use_filter} "
                 f"profit_take={self.profit_take} exit_dte={self.exit_dte} stop={STOP_MULT}x delta={SHORT_DELTA} wing={WING_PCT}")
        self.log(f"closed={len(self.trades)} open_at_end={1 if self.pos else 0} exits={reasons} skips={self.skips}")
        self.log("id,entry,exit,exp,S,vix,kpl,kps,kcs,kcl,qty,credit,width,reason")
        for t in self.trades:
            self.log(f"{t['id']},{t['entry']},{t['exit']},{t['exp']},{t['S']:.2f},{t['vix']:.2f},{t['kpl']},{t['kps']},"
                     f"{t['kcs']},{t['kcl']},{t['qty']},{t['credit']:.2f},{t['width']:.1f},{t['reason']}")
