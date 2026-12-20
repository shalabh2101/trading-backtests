# region imports
from AlgorithmImports import *
from collections import deque, defaultdict
import bisect, math
# endregion
"""
Earnings drift (PEAD) portfolio test, phase 2. Rules fixed BEFORE the phase 1 results were read.

RULES (base run A)
  * Universe: 1,500 most-traded US stocks, price > $5 (survivorship-free, weekly refresh).
  * Event: an earnings report (EODHD report dates). EAR = stock minus SPY return over the reaction window
    (before-open report: close D-1 -> close D; after-close: close D -> close D+1).
  * Buy: EAR in the top 10% of the trailing 3,000 events of the same size bucket (rank 1-500 / 501-1500),
    at the next open. Equal size, 1/20 of equity, at most 20 positions; if more signals than slots,
    the highest EAR percentile first. Long only, no margin (Bucket 2 is a cash account).
  * Sell: at the open after 60 trading days held (the classic drift window).
  * Costs: 10 bps slippage each way, no commission (Robinhood). Start $74,000.
VARIANTS (set VARIANT): "A" base, "B" idle cash parked in SPY, "C" large caps only (rank 1-500),
  "D" also needs SUE in the top 20% (Morningstar seasonal EPS surprise), "E" hold 20 trading days.
  "R" control: middle 10% of surprises instead of the top 10% (tests whether the signal adds anything).
  Letters combine, e.g. "BD" = SUE filter with idle cash in SPY.
Output: QC statistics + compact yearly table and per-trade stats in the log.
"""

VARIANT = "A"
# EXIT rule: "T60" sell after 60 trading days (base) | "STOP10" -10% stop on the close, else 60 days
#   "TRAIL15" / "TRAIL25" trailing stop 15% / 25% below the highest close, no time limit
#   "BE" -10% stop; once a close is +10% the stop moves to breakeven; trails 15% below the peak; no time limit
EXIT = "T60"
START = (2000, 1, 1)
END = (2026, 9, 30)
CASH = 74000
UNIV = 1500
LARGE = 500
SLOTS = 20
TRAIL = 3000
MIN_TRAIL = 800


class EarningsDriftPortfolio(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(CASH)
        self.hold_days = 20 if "E" in VARIANT else 60
        self.add_security_initializer(self.init_sec)
        self.universe_settings.resolution = Resolution.DAILY
        self.universe_settings.schedule.on(self.date_rules.week_start())
        self.add_universe(self.select)
        self.earn = self.add_data(EODHDUpcomingEarnings, "earnings").symbol
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.set_benchmark("SPY")

        self.rank = {}
        self.upcoming = {}
        self.closes = defaultdict(lambda: deque(maxlen=6))
        self.pending = {}
        self.done = set()
        self.spy_hist = deque(maxlen=6)
        self.eps = defaultdict(dict)
        self.trail = {"L": deque(maxlen=TRAIL), "M": deque(maxlen=TRAIL)}
        self.strail = {"L": deque(maxlen=TRAIL), "M": deque(maxlen=TRAIL)}
        self.last_month = -1
        self.pos = {}           # sym -> {"k": days held, "cost": $ basis, "qty", "closing", "y"}
        self.trades = []        # per-trade return (fraction, after costs)
        self.year = defaultdict(lambda: {"real": 0.0, "pnl": 0.0, "n": 0, "start": None})
        self.cnt = defaultdict(int)
        self.spy_cost = 0.0
        self.hold = []

    def init_sec(self, s):
        s.set_slippage_model(ConstantSlippageModel(0.001))
        s.set_fee_model(ConstantFeeModel(0))

    # ---------- universe ----------
    def select(self, fundamental):
        f = [x for x in fundamental if x.has_fundamental_data and x.price > 5 and x.dollar_volume > 0]
        f.sort(key=lambda x: x.dollar_volume, reverse=True)
        top = f[:UNIV]
        self.rank = {x.symbol: i for i, x in enumerate(top)}
        if "D" in VARIANT and self.time.month != self.last_month:
            self.last_month = self.time.month
            for x in top:
                self.record_eps(x.symbol, x)
        keep = set(x.symbol for x in top)
        keep.update(self.pos.keys())
        keep.update(k[0] for k in self.pending)
        return list(keep)

    def record_eps(self, sym, fobj):
        try:
            er = fobj.earning_reports
            eps = er.basic_eps.three_months
            pe = er.period_ending_date.three_months
            if eps is None or pe is None or (isinstance(eps, float) and math.isnan(eps)):
                return
            pe = pe.date()
            if pe.year >= 1990:
                self.eps[sym][pe] = float(eps)
        except Exception:
            self.cnt["eps_err"] += 1

    def sue(self, sym, report_date):
        h = self.eps.get(sym)
        if not h:
            return None
        ends = sorted(h)
        last = ends[-1]
        if not (0 <= (report_date - last).days <= 110):
            return None
        q = [(e, h[e]) for e in ends if (last - e).days < 365 * 3 + 40]
        diffs = []
        for e, v in q:
            prev = [p for p in q if 330 <= (e - p[0]).days <= 400]
            if prev:
                diffs.append((e, v - prev[-1][1]))
        if len(diffs) < 5 or diffs[-1][0] != last:
            return None
        past = [d for _, d in diffs[-9:-1]]
        m = sum(past) / len(past)
        sd = math.sqrt(sum((x - m) ** 2 for x in past) / (len(past) - 1))
        return diffs[-1][1] / sd if sd > 1e-6 else None

    # ---------- daily ----------
    def on_data(self, data: Slice):
        got = data.get(EODHDUpcomingEarnings)
        if got is not None:
            for _k, d in got.items():
                try:
                    t = str(d.report_time).lower()
                    self.upcoming[d.symbol] = (d.report_date.date(), "B" if "before" in t else ("A" if "after" in t else "U"))
                except Exception:
                    self.cnt["row_err"] += 1
        sb = data.bars.get(self.spy)
        if sb is None:
            return
        today = self.time.date()
        y = today.year
        if self.year[y]["start"] is None:
            self.year[y]["start"] = self.portfolio.total_portfolio_value
        spy_close = float(sb.close)

        # age positions and schedule exits
        for sym, p in list(self.pos.items()):
            if p["closing"]:
                continue
            if not self.portfolio[sym].invested:
                if p["k"] > 5:
                    self.cnt["gone"] += 1
                    del self.pos[sym]
                p["k"] += 1
                continue
            p["k"] += 1
            b = data.bars.get(sym)
            if b is not None and p["qty"] > 0:
                c = float(b.close)
                p["peak"] = max(p.get("peak", 0.0), c)
                p["last"] = c
            entry = p["cost"] / p["qty"] if p["qty"] > 0 else None
            c = p.get("last")
            sell = False
            if EXIT in ("T60", "STOP10") and p["k"] >= self.hold_days:
                sell = True
            if entry and c:
                pk = p["peak"]
                if EXIT == "STOP10" and c <= entry * 0.90:
                    sell = True
                elif EXIT == "TRAIL15" and c <= pk * 0.85:
                    sell = True
                elif EXIT == "TRAIL25" and c <= pk * 0.75:
                    sell = True
                elif EXIT == "BE":
                    if pk >= entry * 1.10:
                        p["be"] = True
                    stop = max(entry if p.get("be") else entry * 0.90, pk * 0.85 if p.get("be") else 0.0)
                    if c <= stop:
                        sell = True
            if sell:
                self.market_on_open_order(sym, -self.portfolio[sym].quantity, tag="exit")
                p["closing"] = True

        # watch names reporting soon
        for sym, (rd, code) in list(self.upcoming.items()):
            b = data.bars.get(sym)
            if b is not None:
                self.closes[sym].append((today, float(b.close)))
            if (rd - today).days > 10:
                continue
            key = (sym, rd)
            if key not in self.pending and key not in self.done and today >= rd:
                self.pending[key] = (sym, rd, code)
            if (today - rd).days > 12:
                del self.upcoming[sym]
        self.spy_hist.append((today, spy_close))

        cands = []
        for key, (sym, rd, code) in list(self.pending.items()):
            if not ((today >= rd) if code == "B" else (today > rd)):
                continue
            b = data.bars.get(sym)
            if b is None and (today - rd).days <= 4:
                continue
            del self.pending[key]
            self.done.add(key)
            ch = self.closes.get(sym)
            if b is None or not ch:
                continue
            if code == "A":
                pre = [c for d, c in ch if d <= rd]; spre = [c for d, c in self.spy_hist if d <= rd]
            else:
                pre = [c for d, c in ch if d < rd]; spre = [c for d, c in self.spy_hist if d < rd]
            if not pre or not spre:
                continue
            ear = float(b.close) / pre[-1] - 1 - (spy_close / spre[-1] - 1)
            rnk = self.rank.get(sym)
            if rnk is None:
                continue
            bucket = "L" if rnk < LARGE else "M"
            tr = self.trail[bucket]
            pct = None
            if len(tr) >= MIN_TRAIL:
                srt = sorted(tr)
                pct = bisect.bisect_left(srt, ear) / len(srt)
            tr.append(ear)
            sq_ok = True
            if "D" in VARIANT:
                try:
                    self.record_eps(sym, self.securities[sym].fundamentals)
                except Exception:
                    pass
                s = self.sue(sym, rd)
                sq_ok = False
                if s is not None:
                    st = self.strail[bucket]
                    if len(st) >= MIN_TRAIL:
                        ss = sorted(st)
                        sq_ok = bisect.bisect_left(ss, s) / len(ss) >= 0.8
                    st.append(s)
            if pct is None or not sq_ok:
                continue
            if "R" in VARIANT:                 # control: middle 10% of surprises (no signal), same mechanics
                if not (0.45 <= pct < 0.55):
                    continue
            elif pct < 0.9:
                continue
            if "C" in VARIANT and bucket != "L":
                continue
            if sym in self.pos or sym == self.spy:
                continue
            cands.append((pct, sym, float(b.close)))
            self.cnt["signals"] += 1

        # entries
        free = SLOTS - len(self.pos)
        cands.sort(reverse=True)
        if len(cands) > max(free, 0):
            self.cnt["skipped_no_slot"] += len(cands) - max(free, 0)
        tv = self.portfolio.total_portfolio_value
        target = tv / SLOTS
        new_cost = 0.0
        avail = self.portfolio.cash + (self.portfolio[self.spy].holdings_value if "B" in VARIANT else 0.0)
        avail += sum(self.portfolio[s].holdings_value for s, p in self.pos.items() if p["closing"])
        for pct, sym, px in cands[:max(free, 0)]:
            qty = int(min(target, avail - new_cost) * 0.99 / px)
            if qty < 1:
                continue
            self.market_on_open_order(sym, qty, tag="entry")
            self.pos[sym] = {"k": 0, "cost": 0.0, "qty": 0, "closing": False}
            new_cost += qty * px
        # variant B: park idle cash in SPY (target = equity not in stock slots)
        if "B" in VARIANT:
            stock_val = sum(self.portfolio[s].holdings_value for s in self.pos) + new_cost
            stock_val -= sum(self.portfolio[s].holdings_value for s, p in self.pos.items() if p["closing"])
            want = max(0.0, tv * 0.98 - stock_val)
            have = self.portfolio[self.spy].holdings_value
            if abs(want - have) > tv * 0.03:
                q = int((want - have) / spy_close)
                if q != 0:
                    self.market_on_open_order(self.spy, q, tag="spy")

    # ---------- bookkeeping ----------
    def on_order_event(self, e: OrderEvent):
        if e.status != OrderStatus.FILLED:
            return
        sym, q, px = e.symbol, e.fill_quantity, e.fill_price
        y = self.time.year
        if sym == self.spy:
            if q > 0:
                self.spy_cost += q * px
            else:
                held = self.portfolio[sym].quantity - q   # quantity before this fill
                if held > 0:
                    basis = self.spy_cost * (-q) / held
                    self.year[y]["real"] += (-q) * px - basis
                    self.spy_cost -= basis
            return
        p = self.pos.get(sym)
        if q > 0:
            if p is None:
                p = self.pos[sym] = {"k": 0, "cost": 0.0, "qty": 0, "closing": False}
            p["cost"] += q * px; p["qty"] += q
            p.setdefault("t0", self.time)
        elif p is not None and p["qty"] > 0:
            basis = p["cost"] * (-q) / p["qty"]
            gain = (-q) * px - basis
            self.year[y]["real"] += gain
            lt = (self.time - p.get("t0", self.time)).days > 365
            self.year[y]["lt"] = self.year[y].get("lt", 0.0) + (gain if lt else 0.0)
            self.hold.append((self.time - p.get("t0", self.time)).days)
            self.year[y]["pnl"] += gain
            self.year[y]["n"] += 1
            self.trades.append(gain / basis if basis > 0 else 0.0)
            p["cost"] -= basis; p["qty"] += q
            if p["qty"] <= 0:
                del self.pos[sym]

    def on_end_of_algorithm(self):
        n = len(self.trades)
        m = sum(self.trades) / n if n else 0
        sd = math.sqrt(sum((x - m) ** 2 for x in self.trades) / (n - 1)) if n > 1 else 0
        w = sum(1 for x in self.trades if x > 0)
        hs = sorted(self.hold)
        med = hs[len(hs) // 2] if hs else 0
        self.log(f"HOLD median_days={med} over1yr={sum(1 for h in hs if h > 365)} of {len(hs)} open_end={len(self.pos)}")
        self.log(f"PORT {VARIANT} exit={EXIT} hold={self.hold_days} trades={n} mean={m*100:.2f}% ci95=+-{1.96*sd/math.sqrt(max(n,1))*100:.2f}% win={w/max(n,1)*100:.1f}% counts={dict(self.cnt)}")
        ys = sorted(self.year)
        for i, y in enumerate(ys):
            d = self.year[y]
            end = self.year[ys[i + 1]]["start"] if i + 1 < len(ys) else self.portfolio.total_portfolio_value
            self.log(f"Y {y} start={d['start']:.0f} end={end:.0f} real={d['real']:.0f} lt={d.get('lt', 0):.0f} tradepnl={d['pnl']:.0f} n={d['n']}")
