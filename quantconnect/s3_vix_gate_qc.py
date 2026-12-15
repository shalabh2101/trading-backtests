# region imports
from AlgorithmImports import *
import math
import numpy as np
# endregion
"""
S3 (Sam's live rule) - QQQ put credit spreads, oversold-gated - with an optional VIX gate on top.

Question: does skipping new put sales when VIX is unusually high (Sanjay Baid: sell below ~75th percentile,
skip above ~85th; Sam's PS-04: skip above VIX 35) improve S3?

S3 RULES (claude/rulebook.md S3-01..S3-06)
  * Entry gate, checked at 15:40 ET with the live price as today's close (G-19); the spread is priced
    from the latest hourly option quotes and opened right away:
      QQQ above its 200-day average AND (IBS < 0.2 OR Wilder RSI(2) < 10).
  * One open spread at a time (G-12).
  * Expiry 30-45 DTE, closest to 35. Short put: delta closest to 0.25 within 0.20-0.30
    (Black-Scholes delta, implied vol solved from the mid quote), weekly or monthly expiries. Long put: highest
    strike at or below short strike - 3% of QQQ. Credit at mid >= 15% of the width (S3-06 as Sam sees it);
    the fill is at the natural price (short bid - long ask), which is conservative.
  * Exit: 50% of the credit captured, or the spread costs 3x the credit (a loss of 2x credit),
    checked hourly; otherwise close at 15:50 on the last trading day before expiry.
  * Size: max loss per spread = RISK x equity (default 5%), so results read in R units.

VIX GATE (switch below). Every trade's tag also records VIX and its 1-year percentile at entry, so all gates
can be compared from the "none" run; run a gate for real only to confirm.

Real QQQ minute prices, real QQQ option quotes (hourly), combo orders at bid/ask. No early assignment.
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY this line, then press Backtest.
#     "none"  : plain S3 (logs VIX at every entry)
#     "ps04"  : skip new spreads when VIX > 35 (rulebook PS-04)
#     "pct85" : skip when VIX is above its 85th percentile of the last 252 days
#     "pct75" : skip when VIX is above its 75th percentile of the last 252 days
# =====================================================================================
VIX_GATE = "none"
# =====================================================================================

START, END = 2012, 2026
RISK = 0.05
RATES = {2012: 0.001, 2013: 0.001, 2014: 0.001, 2015: 0.002, 2016: 0.005, 2017: 0.01, 2018: 0.02, 2019: 0.02,
         2020: 0.005, 2021: 0.001, 2022: 0.02, 2023: 0.05, 2024: 0.05, 2025: 0.043, 2026: 0.038}


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_put(S, K, T, r, q, v):
    sq = v * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * v * v) * T) / sq
    d2 = d1 - sq
    return (K * math.exp(-r * T) * norm_cdf(-d2) - S * math.exp(-q * T) * norm_cdf(-d1),
            -math.exp(-q * T) * norm_cdf(-d1))


def put_delta_from_mid(S, K, T, r, q, mid):
    if mid <= 0 or T <= 0:
        return None
    lo, hi = 0.01, 3.0
    if bs_put(S, K, T, r, q, lo)[0] > mid or bs_put(S, K, T, r, q, hi)[0] < mid:
        return None
    for _ in range(60):
        m = 0.5 * (lo + hi)
        if bs_put(S, K, T, r, q, m)[0] > mid:
            hi = m
        else:
            lo = m
    return bs_put(S, K, T, r, q, 0.5 * (lo + hi))[1]


def wilder_rsi(closes, n=2):
    d = np.diff(closes)
    up, dn = np.clip(d, 0, None), np.clip(-d, 0, None)
    au, ad = up[:n].mean(), dn[:n].mean()
    for i in range(n, len(d)):
        au = (au * (n - 1) + up[i]) / n
        ad = (ad * (n - 1) + dn[i]) / n
    return 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)


class S3VixGate(QCAlgorithm):

    def initialize(self):
        self.set_start_date(START, 1, 1)
        self.set_end_date(2026, 11, 27) if END >= 2026 else self.set_end_date(END, 12, 31)
        self.set_cash(100000)
        self.add_security_initializer(self.no_early_assignment)
        eq = self.add_equity("QQQ", Resolution.MINUTE)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.qqq = eq.symbol
        opt = self.add_option("QQQ", Resolution.HOUR)
        opt.set_filter(lambda u: u.include_weeklys().puts_only().strikes(-80, 2).expiration(28, 47))
        opt.set_option_assignment_model(NullOptionAssignmentModel())
        self.opt_sym = opt.symbol
        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.set_benchmark("QQQ")
        self.open = None
        self.next_id = 1
        self.last_chain, self.last_chain_day = None, None
        self.day_hi, self.day_lo, self.day = None, None, None
        self.counts = {"gate_days": 0, "vix_blocked": 0, "no_spread": 0, "opened": 0, "no_chain_today": 0, "no_expiry": 0, "no_delta": 0, "no_long": 0, "low_credit": 0, "qty0": 0, "fill_fail": 0}
        self.credit_pct = []
        self.schedule.on(self.date_rules.every_day(self.qqq), self.time_rules.before_market_close(self.qqq, 20), self.check_gate)
        self.schedule.on(self.date_rules.every_day(self.qqq), self.time_rules.before_market_close(self.qqq, 10), self.expiry_exit)
        self.schedule.on(self.date_rules.every_day(self.qqq), self.time_rules.every(timedelta(minutes=60)), self.check_exits)

    def no_early_assignment(self, security):
        if security.type == SecurityType.OPTION:
            security.set_option_assignment_model(NullOptionAssignmentModel())

    def tradable(self, s):
        return self.securities.contains_key(s) and self.securities[s].is_tradable

    # ---------- gate ----------
    def vix_state(self):
        h = self.history(self.vix, 260, Resolution.DAILY)
        if h.empty:
            return None, None
        c = h["close"].values
        now = self.securities[self.vix].price or c[-1]
        return float(now), float((c[-252:] < now).mean())

    def check_gate(self):
        if self.open is not None or self.day_hi is None:
            return
        h = self.history(self.qqq, 220, Resolution.DAILY)
        if h.empty or len(h) < 200:
            return
        closes = list(h["close"].values)
        if h.index[-1][1].date() == self.time.date():
            closes = closes[:-1]
        px = self.securities[self.qqq].price
        closes.append(px)
        sma200 = float(np.mean(closes[-200:]))
        rng = self.day_hi - self.day_lo
        ibs = (px - self.day_lo) / rng if rng > 0 else 0.5
        rsi2 = wilder_rsi(np.array(closes[-60:]), 2)
        if not (px > sma200 and (ibs < 0.2 or rsi2 < 10)):
            return
        self.counts["gate_days"] += 1
        vix, pct = self.vix_state()
        if vix is None:
            return
        blocked = (VIX_GATE == "ps04" and vix > 35) or (VIX_GATE == "pct85" and pct > 0.85) or (VIX_GATE == "pct75" and pct > 0.75)
        if blocked:
            self.counts["vix_blocked"] += 1
            return
        if self.last_chain is None or self.last_chain_day != self.time.date():
            self.counts["no_spread"] += 1; self.counts["no_chain_today"] += 1
            return
        self.open_spread(self.last_chain, dict(vix=vix, pct=pct, ibs=ibs, rsi2=rsi2))

    # ---------- data ----------
    def on_data(self, data: Slice):
        if self.portfolio[self.qqq].invested and self.securities[self.qqq].exchange.exchange_open:
            self.liquidate(self.qqq, tag="clear stock from exercise")
        b = data.bars.get(self.qqq)
        if b is not None:
            if self.day != self.time.date():
                self.day, self.day_hi, self.day_lo = self.time.date(), b.high, b.low
            else:
                self.day_hi, self.day_lo = max(self.day_hi, b.high), min(self.day_lo, b.low)
        chain = data.option_chains.get(self.opt_sym)
        if chain is not None:
            self.last_chain, self.last_chain_day = chain, self.time.date()

    def open_spread(self, chain, ctx):
        today = self.time.date()
        exps = sorted({c.expiry.date() for c in chain if 30 <= (c.expiry.date() - today).days <= 45})
        if not exps:
            self.counts["no_spread"] += 1; self.counts["no_expiry"] += 1; return
        exp = min(exps, key=lambda e: abs((e - today).days - 35))
        S = self.securities[self.qqq].price
        T = ((exp - today).days + 0.5) / 365.0
        r = RATES.get(today.year, 0.03)
        scored = []
        for c in chain:
            if c.expiry.date() == exp and c.strike < S and c.bid_price > 0 and c.ask_price > 0:
                d = put_delta_from_mid(S, c.strike, T, r, 0.006, 0.5 * (c.bid_price + c.ask_price))
                if d is not None and 0.20 <= abs(d) <= 0.30:
                    scored.append((abs(abs(d) - 0.25), d, c))
        if not scored:
            self.counts["no_spread"] += 1; self.counts["no_delta"] += 1; return
        _, delta, sc = min(scored, key=lambda x: x[0])
        longs = [c for c in chain if c.expiry.date() == exp and c.strike <= sc.strike - 0.03 * S and c.ask_price > 0]
        if not longs:
            self.counts["no_spread"] += 1; self.counts["no_long"] += 1; return
        lc = max(longs, key=lambda c: c.strike)
        width = sc.strike - lc.strike
        credit = sc.bid_price - lc.ask_price                      # natural fill (what the backtest pays)
        mid_credit = 0.5 * (sc.bid_price + sc.ask_price) - 0.5 * (lc.bid_price + lc.ask_price)
        self.credit_pct.append(mid_credit / width if width > 0 else 0)
        if mid_credit < 0.15 * width:                              # S3-06 judged at mid, as Sam sees it
            self.counts["no_spread"] += 1; self.counts["low_credit"] += 1; return
        max_loss = (width - credit) * 100
        qty = int(RISK * self.portfolio.total_portfolio_value / max_loss)
        if qty < 1:
            self.counts["no_spread"] += 1; self.counts["qty0"] += 1; return
        tid = self.next_id; self.next_id += 1
        tag = (f"T{tid} open vix={ctx['vix']:.1f} pct={ctx['pct']:.2f} ibs={ctx['ibs']:.2f} rsi2={ctx['rsi2']:.1f} "
               f"delta={delta:.3f} credit={credit:.2f} mid={mid_credit:.2f} width={width:.2f} qty={qty}")
        tk = self.buy(OptionStrategies.bull_put_spread(self.opt_sym, sc.strike, lc.strike, sc.expiry), qty, tag=tag)
        if not tk or any(x.status != OrderStatus.FILLED for x in tk):
            for s in (sc.symbol, lc.symbol):
                if self.portfolio[s].invested and self.tradable(s):
                    self.liquidate(s)
            self.counts["no_spread"] += 1; self.counts["fill_fail"] += 1; return
        self.open = dict(id=tid, exp=exp, exp_dt=sc.expiry, ks=sc.strike, kl=lc.strike, qty=qty, credit=credit,
                         short=sc.symbol, long=lc.symbol)
        self.counts["opened"] += 1

    # ---------- exits ----------
    def spread_mid(self, t):
        s, l = self.securities[t["short"]], self.securities[t["long"]]
        if s.bid_price <= 0 or s.ask_price <= 0:
            return None
        return 0.5 * (s.bid_price + s.ask_price) - (0.5 * (l.bid_price + l.ask_price) if l.ask_price > 0 else 0.0)

    def close(self, reason):
        t = self.open
        if self.tradable(t["short"]) and self.tradable(t["long"]):
            self.sell(OptionStrategies.bull_put_spread(self.opt_sym, t["ks"], t["kl"], t["exp_dt"]), t["qty"],
                      tag=f"T{t['id']} close {reason}")
        else:
            for s in (t["short"], t["long"]):
                if self.portfolio[s].invested and self.tradable(s):
                    self.liquidate(s, tag=f"T{t['id']} close {reason} leg")
        self.open = None

    def check_exits(self):
        if self.open is None:
            return
        tod = self.time.hour * 60 + self.time.minute
        if tod < 10 * 60 or tod > 15 * 60 + 45:
            return
        m = self.spread_mid(self.open)
        if m is None:
            return
        if m <= 0.5 * self.open["credit"]:
            self.close("profit")
        elif m >= 3 * self.open["credit"]:
            self.close("stop")

    def expiry_exit(self):
        if self.open is None:
            return
        nxt = self.securities[self.qqq].exchange.hours.get_next_market_open(self.time, False).date()
        if self.time.date() >= self.open["exp"] or nxt > self.open["exp"]:
            self.close("expiry")

    def on_end_of_algorithm(self):
        self.log(f"===== S3 VIX GATE SUMMARY ===== gate={VIX_GATE} {START}-{END} risk={RISK} counts={self.counts} open_at_end={self.open is not None}")
        if self.credit_pct:
            q = np.percentile(self.credit_pct, [10, 25, 50, 75, 90])
            self.log(f"credit/width percentiles 10/25/50/75/90: {np.round(q, 3).tolist()} n={len(self.credit_pct)}")
