# region imports
from AlgorithmImports import *
import math
# endregion
"""
SPY LEAPs sleeve: own SPY with extra exposure through deep in-the-money long-dated calls - real option prices.

This algorithm IS the 20% sleeve on its own (100k = the sleeve). Afterwards it is blended with SPY 80/20
(analysis/blend_core_satellite.py) to see what it does to the whole portfolio.
No margin, no naked options: the most you can lose is what was paid for the calls.

RULES
  * Buy SPY calls with about 80 delta (deep in the money), expiring about 18 months out (500-900 days; closest to 540).
  * Size: number of calls so that exposure = LEVERAGE x sleeve value (exposure = contracts x delta x SPY price x 100).
    LEVERAGE 2 -> the sleeve moves about like 2x SPY. The money not spent on calls sits in SHY (short Treasuries).
  * Roll: once the calls have been held 1 year + 1 day (or have 120 days left), sell them and buy new ~18-month
    calls, re-sized to the target. Holding over a year makes the gains long-term for tax.
  * No other trading in between: leverage drifts with the market until the next roll (realistic for a hands-off sleeve).
  * Fills at bid/ask + IB fees. Hourly option data (rolls only happen a few times a year).
  * Period: 2010 (start of QC's SPY option data) to now. Covers 2011, 2015-16, 2018, 2020, 2022 - NOT 2008.

Paste into main.py of a new Python algorithm and press Backtest. Send the backtest JSON when it finishes.
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY these lines, then press Backtest.
#     Run A : both False           (2x SPY exposure)
#     Run B : RUN_LEV_3 = True     (3x SPY exposure - more aggressive)
#     Run C : RUN_LEV_1 = True     (1x - control: should track plain SPY minus option costs)
#     Run D : RUN_LEV_15 = True    (1.5x - milder leverage)
#     Run E : RUN_BRAKE = True     (2x, but drop to 1x while SPY is below its 10-month average = "crash brake")
#  Only one of them should be True at a time.
# =====================================================================================
RUN_LEV_3 = False
RUN_LEV_1 = False
RUN_LEV_15 = False
RUN_BRAKE = False
# =====================================================================================

TARGET_DELTA = 0.80
TARGET_DTE = 540
ROLL_DTE = 120          # safety: always roll by 120 days left
MIN_HOLD_DAYS = 367     # roll after 1 year + 1 day so gains are long-term (run A held 363-364 days = short-term)

RATES = {2010: 0.003, 2011: 0.003, 2012: 0.003, 2013: 0.003, 2014: 0.004, 2015: 0.006, 2016: 0.008, 2017: 0.015,
         2018: 0.025, 2019: 0.02, 2020: 0.003, 2021: 0.003, 2022: 0.03, 2023: 0.048, 2024: 0.045, 2025: 0.04, 2026: 0.037}


def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_call(S, K, T, r, q, v):
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * v * v) * T) / sq
    d2 = d1 - sq
    return S * math.exp(-q * T) * ncdf(d1) - K * math.exp(-r * T) * ncdf(d2), math.exp(-q * T) * ncdf(d1)


def call_delta_from_mid(S, K, T, r, q, mid):
    if mid <= 0 or T <= 0:
        return None
    lo, hi = 0.01, 2.0
    if bs_call(S, K, T, r, q, lo)[0] > mid or bs_call(S, K, T, r, q, hi)[0] < mid:
        return None
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if bs_call(S, K, T, r, q, m)[0] > mid:
            hi = m
        else:
            lo = m
    return bs_call(S, K, T, r, q, 0.5 * (lo + hi))[1]


class LeapsSleeve(QCAlgorithm):

    def initialize(self):
        self.leverage = 3.0 if RUN_LEV_3 else (1.0 if RUN_LEV_1 else (1.5 if RUN_LEV_15 else 2.0))
        self.run_name = "B" if RUN_LEV_3 else ("C" if RUN_LEV_1 else ("D" if RUN_LEV_15 else ("E" if RUN_BRAKE else "A")))
        self.cur_lev = self.leverage      # the brake can lower this to 1x
        self.brake_on = False
        self.brake_log = []
        self.set_start_date(2010, 3, 1)
        self.set_end_date(2026, 11, 27)
        self.set_cash(100000)
        self.add_security_initializer(self.no_early_assignment)

        eq = self.add_equity("SPY", Resolution.HOUR)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        self.shy = self.add_equity("SHY", Resolution.HOUR).symbol
        opt = self.add_option("SPY", Resolution.HOUR)
        opt.set_filter(lambda u: u.include_weeklys().calls_only().strikes(-150, 5).expiration(480, 900))
        opt.set_option_assignment_model(NullOptionAssignmentModel())
        self.opt_sym = opt.symbol
        self.set_benchmark("SPY")

        self.held = None          # dict(sym, exp, K, qty, delta, entry, cost)
        self.need_entry = True
        self.rolls = []
        self.skips = {}
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.after_market_open(self.spy, 60), self.check_roll)
        if RUN_BRAKE:
            self.schedule.on(self.date_rules.month_start(self.spy), self.time_rules.after_market_open(self.spy, 90), self.check_brake)

    def no_early_assignment(self, security):
        if security.type == SecurityType.OPTION:
            security.set_option_assignment_model(NullOptionAssignmentModel())

    def skip(self, why):
        self.skips[why] = self.skips.get(why, 0) + 1

    def check_roll(self):
        self.park_cash()
        if self.held is None:
            return
        held_days = (self.time.date() - self.held["entry"].date()).days
        dte = (self.held["exp"] - self.time.date()).days
        if held_days >= MIN_HOLD_DAYS or dte <= ROLL_DTE:
            self.need_entry = True

    def on_data(self, data: Slice):
        if self.portfolio[self.spy].invested and self.securities[self.spy].exchange.exchange_open:
            self.liquidate(self.spy, tag="clear stock from exercise")
        if not self.need_entry:
            return
        chain = data.option_chains.get(self.opt_sym)
        if chain is None:
            return
        today = self.time.date()
        # at least 500 days so the calls can be held 367 days and still have >120 days left
        exps = sorted({c.expiry.date() for c in chain if 500 <= (c.expiry.date() - today).days <= 900})
        if not exps:
            self.skip("no_expiry"); return
        exp = min(exps, key=lambda e: abs((e - today).days - TARGET_DTE))
        S = self.securities[self.spy].price
        T = (exp - today).days / 365.0
        r = RATES.get(today.year, 0.03); q = 0.016
        best = None
        for c in chain:
            if c.expiry.date() != exp or c.bid_price <= 0 or c.ask_price <= 0 or c.strike >= S:
                continue
            d = call_delta_from_mid(S, c.strike, T, r, q, 0.5 * (c.bid_price + c.ask_price))
            if d is not None and (best is None or abs(d - TARGET_DELTA) < best[0]):
                best = (abs(d - TARGET_DELTA), d, c)
        if best is None:
            self.skip("no_delta"); return
        _, delta, c = best
        self.need_entry = False

        # close the old calls first (roll), then size off the whole sleeve value
        old = self.held
        if old is not None and self.portfolio[old["sym"]].invested:
            self.market_order(old["sym"], -self.portfolio[old["sym"]].quantity, tag=f"R{len(self.rolls)} close")
        equity = self.portfolio.total_portfolio_value
        qty = int(self.cur_lev * equity / (delta * S * 100))
        cost = qty * c.ask_price * 100
        cash_after_shy = self.portfolio.cash + self.portfolio[self.shy].holdings_value
        if cost > 0.97 * cash_after_shy:
            qty = int(0.97 * cash_after_shy / (c.ask_price * 100))
            self.skip("capped_by_cash")
        if qty < 1:
            self.skip("too_small"); return
        if self.portfolio[self.shy].invested:
            self.liquidate(self.shy)
        self.market_order(c.symbol, qty, tag=f"R{len(self.rolls) + 1} open")
        self.held = dict(sym=c.symbol, exp=exp, K=c.strike, qty=qty, delta=delta, entry=self.time, S=S, price=c.ask_price)
        self.rolls.append(self.held)
        self.log(f"ROLL {len(self.rolls)} {self.time.date()} SPY {S:.2f} K {c.strike} exp {exp} delta {delta:.2f} "
                 f"qty {qty} price {c.ask_price:.2f} exposure {qty*delta*S*100/equity:.2f}x premium {cost/equity:.0%} of sleeve")

    # ---------- crash brake (run E) ----------
    def check_brake(self):
        """First trading day of each month: SPY's last month-end close vs its 10-month average of month-end closes.
        Below -> cut exposure to 1x by selling some calls. Back above -> rebuild to 2x by buying more of the same calls."""
        h = self.history(self.spy, 260, Resolution.DAILY)
        if h.empty:
            return
        closes = h["close"].droplevel(0) if h.index.nlevels > 1 else h["close"]
        m = closes.resample("ME").last()
        if m.index[-1].month == self.time.month and m.index[-1].year == self.time.year:
            m = m.iloc[:-1]                      # use completed months only
        if len(m) < 10:
            return
        below = m.iloc[-1] < m.iloc[-10:].mean()
        if below == self.brake_on:
            return
        self.brake_on = below
        self.cur_lev = 1.0 if below else self.leverage
        self.brake_log.append((self.time.date(), "ON" if below else "OFF"))
        self.resize_to(self.cur_lev, "brake on" if below else "brake off")

    def resize_to(self, lev, why):
        h = self.held
        if h is None or not self.portfolio[h["sym"]].invested:
            return
        sec = self.securities[h["sym"]]
        S = self.securities[self.spy].price
        if sec.bid_price <= 0 or sec.ask_price <= 0:
            return
        T = (h["exp"] - self.time.date()).days / 365.0
        d = call_delta_from_mid(S, h["K"], T, RATES.get(self.time.year, 0.03), 0.016, 0.5 * (sec.bid_price + sec.ask_price)) or 0.85
        target = int(lev * self.portfolio.total_portfolio_value / (d * S * 100))
        cur = self.portfolio[h["sym"]].quantity
        diff = target - cur
        if diff < 0:
            self.market_order(h["sym"], diff, tag=f"{why} sell")
        elif diff > 0:
            if self.portfolio[self.shy].invested:
                self.liquidate(self.shy)
            afford = int(0.97 * self.portfolio.cash / (sec.ask_price * 100))
            if min(diff, afford) > 0:
                self.market_order(h["sym"], min(diff, afford), tag=f"{why} buy")
        self.log(f"BRAKE {why} {self.time.date()} SPY {S:.2f} delta {d:.2f} contracts {cur} -> {target}")

    def park_cash(self):
        # keep idle cash in short Treasuries (QC cash earns nothing); leave 1% as a buffer
        spare = self.portfolio.cash - 0.01 * self.portfolio.total_portfolio_value
        px = self.securities[self.shy].price
        if spare > 0.01 * self.portfolio.total_portfolio_value and px > 0:
            self.market_order(self.shy, int(spare / px), tag="park cash in SHY")

    def on_end_of_algorithm(self):
        self.log(f"===== LEAPS SLEEVE SUMMARY ===== RUN {self.run_name} leverage={self.leverage} delta={TARGET_DELTA} "
                 f"target_dte={TARGET_DTE} min_hold={MIN_HOLD_DAYS} roll_dte={ROLL_DTE} rolls={len(self.rolls)} skips={self.skips}")
        if RUN_BRAKE:
            self.log(f"brake switches ({len(self.brake_log)}): {self.brake_log}")
