# region imports
from AlgorithmImports import *
import math
# endregion
"""
Options With Ravish - weekly three-trade income system, SPY version (YouTube Strategy Library, 2026-12-16).

The source gives the structure but not the numbers (delta, DTE, weekday are in his paid course), so simple
fixed rules are used, as the card's backtest spec suggests. All three legs open every Friday at 10:30 ET on
SPY weekly options and are tagged A / B / C, so one run gives each leg alone and the combined system.

  A. PUT CREDIT SPREAD: short put ~18 delta (0.15-0.22), expiry ~7 days out (next Friday), long put the
     highest strike at or below short - 1% of SPY. Exit at 50% of the credit, else at expiry.
     A_STOP = True adds a stop at a loss of 2x the credit (spread costs 3x the credit).
  B. PUT BROKEN-WING BUTTERFLY (SPX 25/50 points scaled to SPY: 0.5% / 1% of price): sell 2 puts at a
     center 1% below SPY, buy 1 put 0.5% above the center and 1 put 1% below it. Opened only for a credit.
     Exit when the value gained reaches 50% of max profit, else at expiry.
  C. DOUBLE CALENDAR: put calendar at SPY - 1 expected weekly move and call calendar at SPY + 1 move
     (move = SPY x ATM implied vol x sqrt(7/365)); sell the ~7-day options, buy the ~14-day ones. Debit.
     Exit at +25% of the debit, else close Thursday 15:50, the day before the short options expire.

Size: each trade's max loss (A, B) or debit (C) = RISK x account (2%). Fills at bid/ask (combo market orders).
IB-style option fees. No early assignment. Real SPY minute prices, hourly SPY option quotes.
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY these lines, then press Backtest.
# =====================================================================================
LEGS = "ABC"          # any of "A", "B", "C" (e.g. "ABC" = the full system)
A_STOP = False        # True = put credit spread with a 2x-credit stop
NO_MARGIN_CHECK = True  # True = skip QC's margin model (trades are defined-risk, sized by max loss)
# =====================================================================================

RISK = 0.02
RATES = {2012: 0.001, 2013: 0.001, 2014: 0.001, 2015: 0.002, 2016: 0.005, 2017: 0.01, 2018: 0.02, 2019: 0.02,
         2020: 0.005, 2021: 0.001, 2022: 0.02, 2023: 0.05, 2024: 0.05, 2025: 0.043, 2026: 0.038}


def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs(S, K, T, r, q, v, call):
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * v * v) * T) / sq
    d2 = d1 - sq
    if call:
        return S * math.exp(-q * T) * ncdf(d1) - K * math.exp(-r * T) * ncdf(d2), math.exp(-q * T) * ncdf(d1)
    return K * math.exp(-r * T) * ncdf(-d2) - S * math.exp(-q * T) * ncdf(-d1), -math.exp(-q * T) * ncdf(-d1)


def implied(S, K, T, r, q, mid, call):
    """(iv, delta) solved from the mid quote by bisection, or (None, None)."""
    if mid <= 0 or T <= 0:
        return None, None
    lo, hi = 0.01, 3.0
    if bs(S, K, T, r, q, lo, call)[0] > mid or bs(S, K, T, r, q, hi, call)[0] < mid:
        return None, None
    for _ in range(50):
        m = 0.5 * (lo + hi)
        if bs(S, K, T, r, q, m, call)[0] > mid:
            hi = m
        else:
            lo = m
    v = 0.5 * (lo + hi)
    return v, bs(S, K, T, r, q, v, call)[1]


def mid(c):
    return 0.5 * (c.bid_price + c.ask_price)


class RavishWeekly3(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2012, 1, 1)
        self.set_end_date(2026, 11, 27)
        self.set_cash(100000)
        self.add_security_initializer(self.no_early_assignment)
        eq = self.add_equity("SPY", Resolution.MINUTE)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        opt = self.add_option("SPY", Resolution.HOUR)
        opt.set_filter(lambda u: u.include_weeklys().strikes(-60, 60).expiration(0, 18))  # wide: held legs stay in the universe after big moves (Feb 2020 bug)
        opt.set_option_assignment_model(NullOptionAssignmentModel())
        self.opt_sym = opt.symbol
        self.set_benchmark("SPY")
        if NO_MARGIN_CHECK:
            self.portfolio.margin_call_model = MarginCallModel.NULL
        self.chain, self.chain_day = None, None
        self.open = []          # dicts: id, leg, legs [(symbol, ratio)], qty, entry_value, target, stop, close_date
        self.next_id = 1
        self.counts = {k: 0 for k in ["A_open", "B_open", "C_open", "A_skip", "B_skip", "C_skip", "no_chain"]}
        self.schedule.on(self.date_rules.every(DayOfWeek.FRIDAY), self.time_rules.at(10, 30), self.entry)
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.every(timedelta(minutes=60)), self.check_exits)
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, 10), self.time_exits)

    def no_early_assignment(self, security):
        if security.type == SecurityType.OPTION:
            security.set_option_assignment_model(NullOptionAssignmentModel())
        if NO_MARGIN_CHECK:
            # every trade here is defined-risk and sized by its own max loss; QC's margin model rejected
            # double calendars (it treats the short weekly as naked) and forced margin-call sales
            security.set_buying_power_model(BuyingPowerModel.NULL)

    def on_data(self, data: Slice):
        if self.portfolio[self.spy].invested and self.securities[self.spy].exchange.exchange_open:
            self.liquidate(self.spy, tag="clear stock from exercise")
        c = data.option_chains.get(self.opt_sym)
        if c is not None:
            self.chain, self.chain_day = c, self.time.date()

    # ---------- helpers ----------
    def value(self, legs):
        """Mid value of a position (per 1 unit of the combo, in $ per share)."""
        v = 0.0
        for s, k in legs:
            sec = self.securities[s]
            if sec.ask_price <= 0:
                return None
            v += k * 0.5 * (max(sec.bid_price, 0.0) + sec.ask_price)
        return v

    def submit(self, legs, qty, tag):
        return self.combo_market_order([Leg.create(s, k) for s, k in legs], qty, tag=tag)

    def close(self, p, reason):
        legs = [(s, k) for s, k in p["legs"] if self.securities.contains_key(s) and self.securities[s].is_tradable]
        if len(legs) == len(p["legs"]):
            self.submit(legs, -p["qty"], f"T{p['id']} {p['leg']} close {reason}")
        else:
            for s, k in p["legs"]:
                if self.portfolio[s].invested and self.securities[s].is_tradable:
                    self.liquidate(s, tag=f"T{p['id']} {p['leg']} close {reason} leg")
        self.open.remove(p)

    # ---------- entry ----------
    def entry(self):
        if self.chain is None or self.chain_day != self.time.date():
            self.counts["no_chain"] += 1
            return
        S = self.securities[self.spy].price
        today = self.time.date()
        exps = sorted({c.expiry.date() for c in self.chain})
        near = [e for e in exps if 5 <= (e - today).days <= 9]
        far = [e for e in exps if 12 <= (e - today).days <= 17]
        if not near:
            for L in LEGS:
                self.counts[f"{L}_skip"] += 1
            return
        e1 = min(near, key=lambda e: abs((e - today).days - 7))
        r = RATES.get(today.year, 0.03)
        T1 = ((e1 - today).days + 0.3) / 365.0
        puts = sorted([c for c in self.chain if c.expiry.date() == e1 and c.right == OptionRight.PUT and c.bid_price > 0 and c.ask_price > 0], key=lambda c: c.strike)
        if "A" in LEGS:
            self.open_A(puts, S, T1, r, e1)
        if "B" in LEGS:
            self.open_B(puts, S, e1)
        if "C" in LEGS:
            self.open_C(S, today, e1, far, T1, r)

    def nearest(self, opts, k):
        return min(opts, key=lambda c: abs(c.strike - k)) if opts else None

    def open_A(self, puts, S, T, r, e1):
        best = None
        for c in puts:
            if c.strike >= S:
                continue
            iv, d = implied(S, c.strike, T, r, 0.013, mid(c), False)
            if d is not None and 0.15 <= abs(d) <= 0.22:
                if best is None or abs(abs(d) - 0.18) < abs(abs(best[1]) - 0.18):
                    best = (c, d)
        if best is None:
            self.counts["A_skip"] += 1; return
        sc, d = best
        longs = [c for c in puts if c.strike <= sc.strike - 0.01 * S]
        if not longs:
            self.counts["A_skip"] += 1; return
        lc = max(longs, key=lambda c: c.strike)
        credit = sc.bid_price - lc.ask_price
        width = sc.strike - lc.strike
        if credit <= 0.02:
            self.counts["A_skip"] += 1; return
        maxloss = (width - credit) * 100
        qty = int(RISK * self.portfolio.total_portfolio_value / maxloss)
        if qty < 1:
            self.counts["A_skip"] += 1; return
        legs = [(sc.symbol, -1), (lc.symbol, 1)]
        tid = self.next_id; self.next_id += 1
        self.submit(legs, qty, f"T{tid} A open R={maxloss * qty:.0f} credit={credit:.2f} width={width:.2f} delta={d:.3f}")
        self.open.append(dict(id=tid, leg="A", legs=legs, qty=qty, entry=-credit,
                              target=-0.5 * credit, stop=(-3 * credit if A_STOP else None), close_date=e1))
        self.counts["A_open"] += 1

    def open_B(self, puts, S, e1):
        cen = self.nearest(puts, S * 0.99)
        up = self.nearest([c for c in puts if c.strike > (cen.strike if cen else 0)], (cen.strike if cen else 0) + 0.005 * S) if cen else None
        dn = self.nearest([c for c in puts if c.strike < (cen.strike if cen else 0)], (cen.strike if cen else 0) - 0.01 * S) if cen else None
        if not (cen and up and dn):
            self.counts["B_skip"] += 1; return
        narrow, wide = up.strike - cen.strike, cen.strike - dn.strike
        credit = 2 * cen.bid_price - up.ask_price - dn.ask_price
        if credit <= 0 or wide <= narrow:
            self.counts["B_skip"] += 1; return
        maxloss = (wide - narrow - credit) * 100
        maxprofit = narrow + credit
        if maxloss <= 0:
            self.counts["B_skip"] += 1; return
        qty = int(RISK * self.portfolio.total_portfolio_value / maxloss)
        if qty < 1:
            self.counts["B_skip"] += 1; return
        legs = [(up.symbol, 1), (cen.symbol, -2), (dn.symbol, 1)]
        tid = self.next_id; self.next_id += 1
        self.submit(legs, qty, f"T{tid} B open R={maxloss * qty:.0f} credit={credit:.2f} narrow={narrow:.2f} wide={wide:.2f}")
        # position value (long legs +, short legs -) starts at -credit; target = gain of 50% of max profit
        self.open.append(dict(id=tid, leg="B", legs=legs, qty=qty, entry=-credit,
                              target=-credit + 0.5 * maxprofit, stop=None, close_date=e1, up=True))
        self.counts["B_open"] += 1

    def open_C(self, S, today, e1, far, T1, r):
        if not far:
            self.counts["C_skip"] += 1; return
        e2 = min(far, key=lambda e: abs((e - today).days - 14))
        near_opts = [c for c in self.chain if c.expiry.date() == e1 and c.bid_price > 0 and c.ask_price > 0]
        atm = [c for c in near_opts if c.right == OptionRight.PUT]
        a = self.nearest(atm, S)
        iv = implied(S, a.strike, T1, r, 0.013, mid(a), False)[0] if a else None
        if not iv:
            self.counts["C_skip"] += 1; return
        move = S * iv * math.sqrt(7 / 365.0)
        kp, kc = S - move, S + move
        def pick(exp, right, k):
            o = [c for c in self.chain if c.expiry.date() == exp and c.right == right and c.bid_price > 0 and c.ask_price > 0]
            return self.nearest(o, k)
        p1 = pick(e1, OptionRight.PUT, kp)
        if p1 is None:
            self.counts["C_skip"] += 1; return
        c1 = pick(e1, OptionRight.CALL, kc)
        if c1 is None:
            self.counts["C_skip"] += 1; return
        p2 = [c for c in self.chain if c.expiry.date() == e2 and c.right == OptionRight.PUT and c.strike == p1.strike and c.ask_price > 0]
        c2 = [c for c in self.chain if c.expiry.date() == e2 and c.right == OptionRight.CALL and c.strike == c1.strike and c.ask_price > 0]
        if not p2 or not c2:
            self.counts["C_skip"] += 1; return
        p2, c2 = p2[0], c2[0]
        debit = p2.ask_price + c2.ask_price - p1.bid_price - c1.bid_price
        if debit <= 0.05:
            self.counts["C_skip"] += 1; return
        qty = int(RISK * self.portfolio.total_portfolio_value / (debit * 100))
        if qty < 1:
            self.counts["C_skip"] += 1; return
        legs = [(p1.symbol, -1), (p2.symbol, 1), (c1.symbol, -1), (c2.symbol, 1)]
        tid = self.next_id; self.next_id += 1
        self.submit(legs, qty, f"T{tid} C open R={debit * 100 * qty:.0f} debit={debit:.2f} move={move:.2f}")
        close_day = e1 - timedelta(days=1)
        self.open.append(dict(id=tid, leg="C", legs=legs, qty=qty, entry=debit, target=1.25 * debit, stop=None,
                              close_date=close_day, up=True))
        self.counts["C_open"] += 1

    # ---------- exits ----------
    def check_exits(self):
        tod = self.time.hour * 60 + self.time.minute
        if tod < 10 * 60 or tod > 15 * 60 + 45:
            return
        for p in list(self.open):
            v = self.value(p["legs"])
            if v is None:
                continue
            if p["leg"] == "A":
                # value is negative (short spread): -credit at entry, rises toward 0 as it decays
                if v >= p["target"]:
                    self.close(p, "profit")
                elif p["stop"] is not None and v <= p["stop"]:
                    self.close(p, "stop")
            elif v >= p["target"]:
                self.close(p, "profit")

    def time_exits(self):
        nxt = self.securities[self.spy].exchange.hours.get_next_market_open(self.time, False).date()
        for p in list(self.open):
            if self.time.date() >= p["close_date"] or nxt > p["close_date"]:
                self.close(p, "time")

    def on_end_of_algorithm(self):
        self.log(f"===== RAVISH WEEKLY3 SUMMARY ===== legs={LEGS} a_stop={A_STOP} risk={RISK} counts={self.counts} open_at_end={len(self.open)}")
