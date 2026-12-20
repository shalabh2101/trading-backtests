# region imports
from AlgorithmImports import *
import math
# endregion
"""
Weekly SPY condor, symmetric vs asymmetric (put-skewed) - Sam's rules A-F, REAL option prices, one backtest.

Sam's script (2026-12-20) ran one variant per backtest and logged only entry credits. This version keeps his
rules but simulates every variant side by side as virtual books at natural bid/ask, so one run answers all six
plus the method checks, and only aggregates go to the log (free tier caps logs at 10 KB).

RULES (Sam's, unchanged)
  * Entry check every Monday (first hourly bar, 10:00 ET). One open position per book.
  * Expiry: the standard monthly closest to 35 days out (25-50 days).
  * Strikes by Black-Scholes delta (IV solved from each quote mid). Wings $5.
  * Exits: 50% of credit, or the position costs 3x the credit to close, or 21 days to expiry. Both sides together.
  * Sizing: max loss = 5% of the book's equity. Fills: sell at bid, buy at ask, open and close. $0.65/contract.
VARIANTS
  A symmetric 16/16 every week | B 25d put / 8d call every week | C B, skip downtrend (below a falling 200-day)
  D C + VIX in top half of its 252-day range | E 25d put spread only, uptrend only (above a rising 200-day)
  F uptrend only, RSI14/Bollinger %B skew: oversold 25/10, overbought 16/10, else 20/10
CHECKS: every variant again with Wednesday entries (suffix w); B's put leg alone (Bp) and call leg alone (Bc).
DEVIATION: hourly bars, so stops/targets are checked hourly instead of every 30 minutes.
OUTPUT: per book trades, R per trade +/- 95% CI, halves, without best 3 years, yearly R, standalone CAGR/DD
(cash idle at 0% and at T-bill), and as an overlay on 90% SPY (total return, rebalanced each January).
"""

TARGET_DTE = 35
WING = 5.0
RISK_PCT = 0.05
PROFIT_TAKE = 0.50
STOP_MULT = 3.0
EXIT_DTE = 21
FEE = 0.65
START = (2010, 3, 1)
END = (2026, 12, 18)
SPLIT = datetime(2018, 7, 1)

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
    for _ in range(50):
        m = 0.5 * (lo + hi)
        if bs(S, K, T, r, q, m, right)[0] > mid:
            hi = m
        else:
            lo = m
    return bs(S, K, T, r, q, 0.5 * (lo + hi), right)[1]


class Book:
    def __init__(self, name, variant, weekday, legs):
        self.name, self.variant, self.weekday, self.legs = name, variant, weekday, legs
        self.pos = None
        self.pending = None
        self.armed_week = None
        self.trades = []            # (entry_dt, year, R, reason)
        self.skips = {}
        self.eq = 100000.0          # standalone, idle cash at 0%
        self.eq_tb = 100000.0       # standalone, idle cash at T-bill
        self.peak = self.peak_tb = 100000.0
        self.dd = self.dd_tb = 0.0
        self.ov_units = 0.0         # overlay: SPY total-return units
        self.ov_cash = 0.0
        self.ov_peak = 0.0
        self.ov_dd = 0.0
        self.ov_year_start = None
        self.ov_years = {}
        self.capped = 0
        self.missing = 0


class AsymCondorBooks(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(100000)
        eq = self.add_equity("SPY", Resolution.HOUR)
        eq.set_data_normalization_mode(DataNormalizationMode.RAW)
        self.spy = eq.symbol
        opt = self.add_option("SPY", Resolution.HOUR)
        opt.set_filter(lambda u: u.standards_only().strikes(-80, 80).expiration(20, 55))
        self.opt_sym = opt.symbol

        self.vix = self.add_index("VIX", Resolution.DAILY).symbol
        self.vix_max = self.max(self.vix, 252, Resolution.DAILY)
        self.vix_min = self.min(self.vix, 252, Resolution.DAILY)
        self.sma200 = self.sma(self.spy, 200, Resolution.DAILY)
        self.rsi14 = self.rsi(self.spy, 14, MovingAverageType.WILDERS, Resolution.DAILY)
        self.bb20 = self.bb(self.spy, 20, 2, MovingAverageType.SIMPLE, Resolution.DAILY)
        self.sma_hist = RollingWindow[float](25)
        self.sma200.updated += lambda s, e: self.sma_hist.add(e.value)
        self.set_warm_up(300, Resolution.DAILY)

        self.books = []
        for v in "ABCDEF":
            legs = "put" if v == "E" else "both"
            self.books.append(Book(v, v, 0, legs))
        for v in "ABCDEF":
            legs = "put" if v == "E" else "both"
            self.books.append(Book(v + "w", v, 2, legs))
        self.books.append(Book("Bp", "B", 0, "put"))
        self.books.append(Book("Bc", "B", 0, "call"))

        self.refs = {}              # contract symbol -> books holding it
        self.tri = 1.0               # SPY total-return index (dividends reinvested)
        self.last_px = None
        self.tr_start = None
        self.spy_peak = 0.0
        self.spy_dd = 0.0
        self.spy_years = {}
        self.base_units = 0.0; self.base_cash = 0.0; self.base_peak = 0.0; self.base_dd = 0.0
        self.last_day = None
        self.cur_year = None
        self.year_tr0 = None
        self.n_days = 0
        self.last_bar_day = None
        self.last_mark_day = None

    # ---------------- helpers ----------------
    def skip(self, b, why):
        b.skips[why] = b.skips.get(why, 0) + 1

    def q(self, sym):
        if not self.securities.contains_key(sym):
            return None, None
        s = self.securities[sym]
        bid, ask = s.bid_price, s.ask_price
        if bid <= 0 or ask <= 0 or bid > ask:
            return None, None
        return bid, ask

    def regime(self):
        if not self.sma200.is_ready or self.sma_hist.count < 21:
            return None
        S = self.securities[self.spy].price
        sma = self.sma200.current.value
        slope = self.sma_hist[0] - self.sma_hist[20]
        if S > sma and slope > 0:
            return "up"
        if S < sma and slope < 0:
            return "down"
        return "sideways"

    def vix_high(self):
        if not (self.vix_max.is_ready and self.vix_min.is_ready):
            return None
        return self.securities[self.vix].price > 0.5 * (self.vix_max.current.value + self.vix_min.current.value)

    def choose(self, b):
        reg = self.regime()
        if reg is None:
            self.skip(b, "not_ready"); return None
        v = b.variant
        if v == "A":
            return (0.16, 0.16)
        if v == "B":
            return (0.25, 0.08)
        if v == "C":
            if reg == "down": self.skip(b, "downtrend"); return None
            return (0.25, 0.08)
        if v == "D":
            if reg == "down": self.skip(b, "downtrend"); return None
            if not self.vix_high(): self.skip(b, "vix_low"); return None
            return (0.25, 0.08)
        if v == "E":
            if reg != "up": self.skip(b, "not_uptrend"); return None
            return (0.25, None)
        if v == "F":
            if reg != "up": self.skip(b, "not_uptrend"); return None
            r = self.rsi14.current.value
            pb = self.bb20.percent_b.current.value
            if r < 40 or pb < 0.2: return (0.25, 0.10)
            if r > 60 or pb > 0.8: return (0.16, 0.10)
            return (0.20, 0.10)

    def tb_rate(self):
        return RATES.get(self.time.year, 0.035)

    # ---------------- main loop ----------------
    def on_data(self, data: Slice):
        if data.dividends.contains_key(self.spy) and self.last_px:
            self.tri *= 1.0 + float(data.dividends[self.spy].distribution) / self.last_px
        bar = data.bars.get(self.spy)
        if bar is not None:
            if self.last_px:
                self.tri *= float(bar.close) / self.last_px
            self.last_px = float(bar.close)
        if self.is_warming_up or self.last_px is None:
            return
        today = self.time.date()
        hr = self.time.hour

        # arm entries on the first bar of an entry weekday
        if bar is not None and self.last_bar_day != today:
            self.last_bar_day = today
            wk = today.isocalendar()[:2]
            for b in self.books:      # first trading day on/after the entry weekday (Sam: week_start)
                if today.weekday() >= b.weekday and b.armed_week != wk:
                    b.armed_week = wk
                    b.pending = self.choose(b) if b.pos is None else None
            self.new_day(today)

        chain = data.option_chains.get(self.opt_sym)
        if chain is not None and any(b.pending for b in self.books):
            self.try_entries(chain, today)

        if 10 <= hr <= 15:
            for b in self.books:
                if b.pos is not None and b.pos["entry"] != self.time:
                    self.manage(b)
        if hr == 16 and bar is not None and self.last_mark_day != today:
            self.last_mark_day = today
            for b in self.books:
                if b.pos is not None and (b.pos["exp"] - today).days <= EXIT_DTE:
                    self.close(b, "time_exit", force=True)
            self.mark(today)

    def try_entries(self, chain, today):
        exps = sorted({c.expiry.date() for c in chain if 25 <= (c.expiry.date() - today).days <= 50})
        if not exps:
            for b in self.books:
                if b.pending: self.skip(b, "no_expiry"); b.pending = None
            return
        exp = min(exps, key=lambda e: abs((e - today).days - TARGET_DTE))
        S = self.securities[self.spy].price
        T = ((exp - today).days + 0.5) / 365.0
        r = self.tb_rate(); qd = 0.013
        legs = [c for c in chain if c.expiry.date() == exp and c.bid_price > 0 and c.ask_price > 0
                and c.bid_price <= c.ask_price]
        puts, calls = [], []
        for c in legs:
            if c.right == OptionRight.PUT and c.strike < S:
                d = delta_from_mid(S, c.strike, T, r, qd, 0.5 * (c.bid_price + c.ask_price), "put")
                if d is not None: puts.append((abs(d), c))
            elif c.right == OptionRight.CALL and c.strike > S:
                d = delta_from_mid(S, c.strike, T, r, qd, 0.5 * (c.bid_price + c.ask_price), "call")
                if d is not None: calls.append((abs(d), c))
        by_k = {(c.right, c.strike): c for c in legs}

        def side(right, target):
            cands = puts if right == OptionRight.PUT else calls
            if not cands: return None
            d, sh = min(cands, key=lambda x: abs(x[0] - target))
            if right == OptionRight.PUT:
                w = [c for c in legs if c.right == right and c.strike <= sh.strike - WING]
                if not w: return None
                lo = max(w, key=lambda c: c.strike)
            else:
                w = [c for c in legs if c.right == right and c.strike >= sh.strike + WING]
                if not w: return None
                lo = min(w, key=lambda c: c.strike)
            return (sh, lo, d)

        for b in self.books:
            if not b.pending:
                continue
            pdel, cdel = b.pending
            b.pending = None
            sides = []
            if b.legs in ("both", "put"):
                s = side(OptionRight.PUT, pdel)
                if s is None: self.skip(b, "no_put"); continue
                sides.append(s)
            if b.legs in ("both", "call") and cdel is not None:
                s = side(OptionRight.CALL, cdel)
                if s is None: self.skip(b, "no_call"); continue
                sides.append(s)
            credit = sum(sh.bid_price - lo.ask_price for sh, lo, _ in sides)
            width = max(abs(sh.strike - lo.strike) for sh, lo, _ in sides)
            if credit <= 0.05 * width:
                self.skip(b, "credit_too_small"); continue
            fees = FEE * 2 * len(sides) * 2 / 100.0       # per share-equivalent, open+close
            ml = (width - credit + fees) * 100.0
            syms = []
            for sh, lo, _ in sides:
                syms += [sh.symbol, lo.symbol]
            for s in syms:
                if s not in self.refs:
                    self.refs[s] = set()
                    self.add_option_contract(s, Resolution.HOUR)
                self.refs[s].add(b.name)
            qty = int(RISK_PCT * b.eq / ml); qty_tb = int(RISK_PCT * b.eq_tb / ml)
            ov_total = b.ov_units * self.tri + b.ov_cash
            qty_ov = int(RISK_PCT * ov_total / ml)
            b.pos = dict(entry=self.time, exp=exp, credit=credit, width=width, ml=ml, fees=fees, syms=syms,
                         qty=max(qty, 0), qty_tb=max(qty_tb, 0), qty_ov=max(qty_ov, 0))

    def pos_mid(self, p):
        tot = 0.0
        for i in range(0, len(p["syms"]), 2):
            sb, sa = self.q(p["syms"][i])
            if sb is None:
                return None
            lb, la = self.q(p["syms"][i + 1])
            tot += 0.5 * (sb + sa) - (0.5 * (lb + la) if lb is not None else 0.0)
        return tot

    def pos_close_cost(self, p):
        tot = 0.0
        for i in range(0, len(p["syms"]), 2):
            sb, sa = self.q(p["syms"][i])
            lb, la = self.q(p["syms"][i + 1])
            if sa is None:
                return None
            tot += sa - (lb if lb is not None else 0.0)
        return tot

    def manage(self, b):
        p = b.pos
        m = self.pos_mid(p)
        if m is None:
            return
        if m >= STOP_MULT * p["credit"]:
            self.close(b, "stop")
        elif m <= (1 - PROFIT_TAKE) * p["credit"]:
            self.close(b, "profit_take")

    def close(self, b, reason, force=False):
        p = b.pos
        cost = self.pos_close_cost(p)
        if cost is None:
            if not force:
                return
            m = self.pos_mid(p)
            if m is None:
                S = self.securities[self.spy].price
                m = 0.0
                for i in range(0, len(p["syms"]), 2):
                    ks, kl = p["syms"][i].id.strike_price, p["syms"][i + 1].id.strike_price
                    if p["syms"][i].id.option_right == OptionRight.PUT:
                        m += max(ks - S, 0) - max(kl - S, 0)
                    else:
                        m += max(S - ks, 0) - max(S - kl, 0)
            cost = m
            b.missing += 1
        if cost > p["width"]:
            cost = p["width"]; b.capped += 1
        pnl_sh = p["credit"] - cost - p["fees"]         # per share-equivalent per lot
        R = pnl_sh * 100.0 / p["ml"]
        b.trades.append((p["entry"], p["entry"].year, R, reason))
        b.eq += p["qty"] * pnl_sh * 100.0
        b.eq_tb += p["qty_tb"] * pnl_sh * 100.0
        b.ov_cash += p["qty_ov"] * pnl_sh * 100.0
        for s in p["syms"]:
            self.refs[s].discard(b.name)
        b.pos = None

    # ---------------- daily bookkeeping ----------------
    def new_day(self, today):
        if self.tr_start is None:
            self.tr_start = self.tri
            self.base_units = 0.9 * 100000 / self.tri; self.base_cash = 0.1 * 100000
            for b in self.books:
                b.ov_units = 0.9 * 100000 / self.tri; b.ov_cash = 0.1 * 100000
                b.ov_year_start = 100000.0
            self.cur_year = today.year; self.year_tr0 = self.tri
            return
        if today.year != self.cur_year:
            self.spy_years[self.cur_year] = self.tri / self.year_tr0 - 1
            self.year_tr0 = self.tri
            tot = self.base_units * self.tri + self.base_cash
            self.base_units = 0.9 * tot / self.tri; self.base_cash = 0.1 * tot
            for b in self.books:
                tot = b.ov_units * self.tri + b.ov_cash
                b.ov_years[self.cur_year] = tot / b.ov_year_start - 1
                b.ov_year_start = tot
                if b.pos is None:      # rebalance only when flat, so open risk stays funded
                    b.ov_units = 0.9 * tot / self.tri; b.ov_cash = 0.1 * tot
            self.cur_year = today.year

    def mark(self, today):
        self.n_days += 1
        dt = 1.0 / 252
        rr = self.tb_rate()
        self.base_cash *= 1 + rr * dt
        for b in self.books:
            b.ov_cash *= 1 + rr * dt
            coll = b.pos["qty_tb"] * b.pos["ml"] if b.pos else 0.0
            b.eq_tb += max(b.eq_tb - coll, 0) * rr * dt
        v = self.tri / self.tr_start
        self.spy_peak = max(self.spy_peak, v); self.spy_dd = max(self.spy_dd, 1 - v / self.spy_peak)
        bv = self.base_units * self.tri + self.base_cash
        self.base_peak = max(self.base_peak, bv); self.base_dd = max(self.base_dd, 1 - bv / self.base_peak)
        for b in self.books:
            open_pl = 0.0
            if b.pos:
                m = self.pos_mid(b.pos)
                if m is not None:
                    open_pl = min(max(b.pos["credit"] - m, -(b.pos["width"] - b.pos["credit"])), b.pos["credit"]) * 100.0
            e = b.eq + (b.pos["qty"] * open_pl if b.pos else 0)
            et = b.eq_tb + (b.pos["qty_tb"] * open_pl if b.pos else 0)
            ov = b.ov_units * self.tri + b.ov_cash + (b.pos["qty_ov"] * open_pl if b.pos else 0)
            b.peak = max(b.peak, e); b.dd = max(b.dd, 1 - e / b.peak)
            b.peak_tb = max(b.peak_tb, et); b.dd_tb = max(b.dd_tb, 1 - et / b.peak_tb)
            b.ov_peak = max(b.ov_peak, ov); b.ov_dd = max(b.ov_dd, 1 - ov / b.ov_peak)

    # ---------------- report ----------------
    def on_end_of_algorithm(self):
        if self.tr_start is None:
            self.log("no data"); return
        yrs = self.n_days / 252.0
        self.spy_years[self.cur_year] = self.tri / self.year_tr0 - 1
        spy_c = (self.tri / self.tr_start) ** (1 / yrs) - 1
        bv = self.base_units * self.tri + self.base_cash
        self.log(f"ASYM BOOKS {START}-{END} yrs={yrs:.2f} SPY_TR cagr={spy_c*100:.2f} dd={self.spy_dd*100:.1f} "
                 f"base90/10 cagr={((bv/1e5)**(1/yrs)-1)*100:.2f} dd={self.base_dd*100:.1f}")
        self.log("SPYyr " + " ".join(f"{y%100}:{v*100:.0f}" for y, v in sorted(self.spy_years.items())))
        self.log("book,n,meanR,ci,win%,h1,h2,ex3best,cagr0,dd0,cagrTB,ddTB,ovCagr,ovDD,worstR,bestR,n<-1.05,exits,miss,cap,skips")
        for b in self.books:
            if b.pos:   # mark-to-market the open position at the end
                self.close(b, "end", force=True)
            R = [t[2] for t in b.trades]
            n = len(R)
            if n < 2:
                self.log(f"{b.name},n={n} skips={b.skips}"); continue
            mu = sum(R) / n
            sd = (sum((x - mu) ** 2 for x in R) / (n - 1)) ** 0.5
            ci = 1.96 * sd / n ** 0.5
            h1 = [t[2] for t in b.trades if t[0] < SPLIT]; h2 = [t[2] for t in b.trades if t[0] >= SPLIT]
            ysum = {}
            for t in b.trades:
                ysum[t[1]] = ysum.get(t[1], 0) + t[2]
            best3 = sorted(ysum, key=lambda y: -ysum[y])[:3]
            ex = [t[2] for t in b.trades if t[1] not in best3]
            ex_mu = sum(ex) / len(ex) if ex else 0
            exits = {}
            for t in b.trades:
                exits[t[3]] = exits.get(t[3], 0) + 1
            ov = b.ov_units * self.tri + b.ov_cash
            f = lambda xs: (sum(xs) / len(xs)) if xs else 0
            self.log(f"{b.name},{n},{mu:+.3f},{ci:.3f},{100*sum(1 for x in R if x>0)/n:.0f},{f(h1):+.3f},{f(h2):+.3f},"
                     f"{ex_mu:+.3f},{((b.eq/1e5)**(1/yrs)-1)*100:.2f},{b.dd*100:.1f},"
                     f"{((b.eq_tb/1e5)**(1/yrs)-1)*100:.2f},{b.dd_tb*100:.1f},{((ov/1e5)**(1/yrs)-1)*100:.2f},"
                     f"{b.ov_dd*100:.1f},{min(R):+.2f},{max(R):+.2f},{sum(1 for x in R if x < -1.05)},"
                     f"{'/'.join(f'{k[:2]}{v}' for k, v in sorted(exits.items()))},{b.missing},{b.capped},"
                     f"{'/'.join(f'{k[:6]}{v}' for k, v in sorted(b.skips.items()))}")
        for b in self.books[:6] + self.books[12:]:
            ysum = {}
            for t in b.trades:
                ysum[t[1]] = ysum.get(t[1], 0) + t[2]
            self.log(f"Ryr {b.name} " + " ".join(f"{y%100}:{v:+.1f}" for y, v in sorted(ysum.items())))
        for b in self.books[:6]:
            self.log(f"OVyr {b.name} " + " ".join(f"{y%100}:{v*100:.0f}" for y, v in sorted(b.ov_years.items())))
