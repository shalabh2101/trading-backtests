# region imports
from AlgorithmImports import *
from collections import deque, defaultdict
import bisect, math
# endregion
"""
Earnings drift event study (PEAD), phase 1.

Question: after a US stock reports earnings, does it keep drifting in the direction of the surprise,
by enough to trade after costs?  Two surprise measures, both known at the moment of entry:
  * EAR  = earnings-announcement return: stock return minus SPY over the market's reaction window
           (before-open report: close D-1 -> close D; after-close: close D -> close D+1; unknown: D-1 -> D+1).
  * SUE  = standardized unexpected earnings, seasonal random walk on Morningstar quarterly basic EPS:
           (EPS_q - EPS_q-4) / stdev of the last 4-8 such changes. Only used when Morningstar already has
           the new quarter on the entry day (point-in-time), otherwise the event has no SUE.
Entry: next open after the reaction window, 10 bps slippage each way (20 bps round trip subtracted).
Outcome: abnormal return vs SPY (SPY open at entry -> SPY close) after 5, 20, 40, 60 trading days.
Deciles/quintiles are set against the trailing distribution of past events (no look-ahead).

Data: EODHD Upcoming Earnings (report dates from 1998, free on QC) + Morningstar fundamentals.
Universe: the 1,500 most-traded US stocks with price > $5, split into L (rank 1-500) and M (501-1500).
Output: compact aggregate tables in the log (free tier log cap is 10 KB). No raw data is exported.
"""

START = (2000, 1, 1)
END = (2026, 9, 30)
UNIV = 1500
LARGE = 500
HORIZONS = (5, 20, 40, 60)
COST = 0.0020           # round trip
TRAIL = 3000            # trailing events per bucket used to set decile cut-offs
MIN_TRAIL = 800


def era_of(y):
    return "E1" if y <= 2005 else ("E2" if y <= 2012 else ("E3" if y <= 2019 else "E4"))


class EarningsDriftStudy(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(100000)
        self.universe_settings.resolution = Resolution.DAILY
        self.universe_settings.schedule.on(self.date_rules.week_start())
        self.add_universe(self.select)
        self.earn = self.add_data(EODHDUpcomingEarnings, "earnings").symbol
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol

        self.rank = {}            # symbol -> dollar-volume rank at last selection
        self.upcoming = {}        # symbol -> (report_date, time_code)
        self.closes = defaultdict(lambda: deque(maxlen=6))   # symbol -> (date, close) for watched names
        self.pending = {}         # (sym, report_date) -> dict waiting for reaction window to close
        self.entering = []        # events whose entry is next open
        self.active = []          # entered events being tracked
        self.eps = defaultdict(dict)   # symbol -> {period_end_date: eps}
        self.trail = {"L": deque(maxlen=TRAIL), "M": deque(maxlen=TRAIL)}
        self.strail = {"L": deque(maxlen=TRAIL), "M": deque(maxlen=TRAIL)}
        self.acc = defaultdict(lambda: [0, 0.0, 0.0])
        self.cnt = defaultdict(int)
        self.last_month = -1
        self.spy_open = None
        self.samples = 0
        self.done = set()
        self.spy_hist = deque(maxlen=6)

    # ---------------- universes ----------------
    def select(self, fundamental):
        f = [x for x in fundamental if x.has_fundamental_data and x.price > 5 and x.dollar_volume > 0]
        f.sort(key=lambda x: x.dollar_volume, reverse=True)
        top = f[:UNIV]
        self.rank = {x.symbol: i for i, x in enumerate(top)}
        if self.time.month != self.last_month:          # monthly EPS sweep for the SUE history
            self.last_month = self.time.month
            for x in top:
                self.record_eps(x.symbol, x)
        keep = set(x.symbol for x in top)
        keep.update(e["sym"] for e in self.active)
        keep.update(e["sym"] for e in self.entering)
        keep.update(k[0] for k in self.pending)
        return list(keep)

    def on_upcoming(self, rows):
        self.cnt["rows"] += len(rows)
        self.cnt["days_with_rows"] += 1
        for d in rows:
            try:
                rd = d.report_date.date()
            except Exception:
                self.cnt["bad_date"] += 1
                continue
            t = str(d.report_time).lower()
            code = "B" if "before" in t else ("A" if "after" in t else "U")
            sym = d.symbol
            if self.samples < 3:
                self.samples += 1
                self.log(f"SAMPLE {sym} {sym.security_type} rd={rd} t={d.report_time} est={d.estimate}")
            self.upcoming[sym] = (rd, code)
            try:
                if d.estimate is not None and float(d.estimate) != 0:
                    self.cnt["est_nonzero"] += 1
            except Exception:
                pass

    # ---------------- helpers ----------------
    def record_eps(self, sym, fobj):
        try:
            er = fobj.earning_reports
            eps = er.basic_eps.three_months
            pe = er.period_ending_date.three_months
            if eps is None or pe is None or (isinstance(eps, float) and math.isnan(eps)):
                return
            pe = pe.date()
            if pe.year < 1990:
                return
            if pe not in self.eps[sym]:
                self.cnt["eps_rec"] += 1
            self.eps[sym][pe] = float(eps)
        except Exception:
            self.cnt["eps_err"] += 1

    def sue(self, sym, report_date):
        h = self.eps.get(sym)
        if not h:
            return None
        ends = sorted(h)
        last = ends[-1]
        if (report_date - last).days > 110 or (report_date - last).days < 0:
            return None                     # Morningstar has not got this quarter yet
        # map to quarters by order; require roughly quarterly spacing
        q = [(e, h[e]) for e in ends if (last - e).days < 365 * 3 + 40]
        diffs = []
        for i in range(len(q)):
            e, v = q[i]
            prev = [p for p in q if 330 <= (e - p[0]).days <= 400]
            if prev:
                diffs.append((e, v - prev[-1][1]))
        if len(diffs) < 5 or diffs[-1][0] != last:
            return None
        cur = diffs[-1][1]
        past = [d for _, d in diffs[-9:-1]]
        m = sum(past) / len(past)
        sd = math.sqrt(sum((x - m) ** 2 for x in past) / (len(past) - 1)) if len(past) > 1 else 0
        if sd <= 1e-6:
            return None
        return cur / sd

    def add(self, key, x):
        a = self.acc[key]
        a[0] += 1; a[1] += x; a[2] += x * x

    # ---------------- daily ----------------
    def on_data(self, data: Slice):
        try:
            got = data.get(EODHDUpcomingEarnings)
            if got is not None and len(got) > 0:
                rows = []
                for _k, v in got.items():
                    if hasattr(v, "report_date"):
                        rows.append(v)
                    else:
                        try:
                            rows.extend(list(v))
                        except Exception:
                            self.cnt["row_shape"] += 1
                self.on_upcoming(rows)
        except Exception as ex:
            self.cnt["earn_err"] += 1
            if self.cnt["earn_err"] < 3:
                self.log(f"earn_err {ex}")
        sb = data.bars.get(self.spy)
        if sb is None:
            return
        today = self.time.date()
        spy_open, spy_close = float(sb.open), float(sb.close)

        # 1) fill entries at today's open
        for e in self.entering:
            b = data.bars.get(e["sym"])
            if b is None or b.open <= 0:
                self.cnt["no_entry_bar"] += 1
                continue
            e["px"] = float(b.open); e["spy"] = spy_open; e["k"] = 0; e["last"] = float(b.close); e["miss"] = 0
            self.active.append(e)
        self.entering = []

        # 2) advance active events
        still = []
        for e in self.active:
            e["k"] += 1
            b = data.bars.get(e["sym"])
            if b is not None:
                e["last"] = float(b.close); e["miss"] = 0
            else:
                e["miss"] += 1
            if e["k"] in HORIZONS or e["miss"] >= 15:
                ks = [h for h in HORIZONS if h >= e["k"]] if e["miss"] >= 15 else [e["k"]]
                if e["miss"] >= 15:
                    self.cnt["vanished"] += 1
                for h in ks:
                    raw = e["last"] / e["px"] - 1 - COST
                    ab = raw - (spy_close / e["spy"] - 1)
                    self.score(e, h, ab, raw)
                if e["miss"] >= 15 or e["k"] >= HORIZONS[-1]:
                    continue
            still.append(e)
        self.active = still

        # 3) watch closes of names reporting soon, and close reaction windows
        for sym, (rd, code) in list(self.upcoming.items()):
            b = data.bars.get(sym)
            if b is not None:
                self.closes[sym].append((today, float(b.close)))
            if (rd - today).days > 10:
                continue
            key = (sym, rd)
            if key not in self.pending and key not in self.done and today >= rd:
                self.pending[key] = {"sym": sym, "rd": rd, "code": code, "pre": None}
            if (today - rd).days > 12:
                del self.upcoming[sym]
        self.spy_hist.append((today, spy_close))

        for key, p in list(self.pending.items()):
            sym, rd, code = p["sym"], p["rd"], p["code"]
            ch = self.closes.get(sym)
            if not ch:
                del self.pending[key]; self.done.add(key); self.cnt["no_closes"] += 1; continue
            # reaction window end: B -> rd, A/U -> first trading day after rd
            end_ok = (today >= rd) if code == "B" else (today > rd)
            if not end_ok:
                continue
            b = data.bars.get(sym)
            if b is None and (today - rd).days <= 4:
                continue                      # wait for the first bar after the report
            del self.pending[key]
            self.done.add(key)
            if b is None:
                self.cnt["no_bar_end"] += 1; continue
            start_before = rd if code in ("B", "U") else rd + timedelta(days=1)   # start = last close before this date
            pre = [c for d, c in ch if d < start_before]
            spre = [c for d, c in self.spy_hist if d < start_before]
            if code == "A":
                pre = [c for d, c in ch if d <= rd]; spre = [c for d, c in self.spy_hist if d <= rd]
            if not pre or not spre:
                self.cnt["no_pre"] += 1; continue
            ear = float(b.close) / pre[-1] - 1 - (spy_close / spre[-1] - 1)
            rnk = self.rank.get(sym)
            if rnk is None:
                self.cnt["not_in_univ"] += 1; continue
            bucket = "L" if rnk < LARGE else "M"
            tr = self.trail[bucket]
            dec = None
            if len(tr) >= MIN_TRAIL:
                srt = sorted(tr)
                dec = min(9, int(10 * bisect.bisect_left(srt, ear) / len(srt)))
            tr.append(ear)
            self.add(("ABS", code), abs(ear))
            self.cnt["ev_" + code] += 1
            # SUE from point-in-time fundamentals
            try:
                self.record_eps(sym, self.securities[sym].fundamentals)
            except Exception:
                self.cnt["fund_err"] += 1
            s = self.sue(sym, rd)
            sq = None
            if s is not None:
                st = self.strail[bucket]
                if len(st) >= MIN_TRAIL:
                    ss = sorted(st)
                    sq = min(4, int(5 * bisect.bisect_left(ss, s) / len(ss)))
                st.append(s)
                self.cnt["sue_ok"] += 1
            else:
                self.cnt["sue_none"] += 1
            if dec is None:
                continue
            self.entering.append({"sym": sym, "b": bucket, "dec": dec, "sq": sq, "y": rd.year,
                                  "era": era_of(rd.year), "ear": ear})

    def score(self, e, h, ab, raw):
        b, era, dec, sq, y = e["b"], e["era"], e["dec"], e["sq"], e["y"]
        self.add(("D", b, era, dec, h), ab)
        self.add(("DA", b, "ALL", dec, h), ab)
        if dec in (0, 9) and h in (20, 60):
            self.add(("Y", b, y, dec, h), ab)
            self.add(("R", b, era, dec, h), raw)
        if sq is not None:
            self.add(("S", b, era, sq, h), ab)
            self.add(("SA", b, "ALL", sq, h), ab)
            if dec == 9 and sq == 4:
                self.add(("C", b, era, "top", h), ab)
                if h == 60:
                    self.add(("CY", b, y, "top", h), ab)
            if dec == 9:
                self.add(("T9", b, era, "hasSUE", h), ab)

    # ---------------- report ----------------
    def fmt(self, key):
        a = self.acc.get(key)
        if not a or a[0] == 0:
            return "-"
        n, s, ss = a
        m = s / n
        sd = math.sqrt(max(ss / n - m * m, 0))
        return f"{m*1e4:.0f}/{n}"

    def on_end_of_algorithm(self):
        L = self.log
        L(f"EDS counts {dict(self.cnt)}")
        L("ABS EAR by report time (mean bp/n): " + " ".join(f"{c}:{self.fmt(('ABS', c))}" for c in "BAU"))
        eras = ["E1", "E2", "E3", "E4"]
        for b in ("L", "M"):
            for h in (20, 60):
                L(f"D {b} h{h} rows=decile0..9 mean_abn_bp/n")
                for era in eras + ["ALL"]:
                    k = "DA" if era == "ALL" else "D"
                    L(f" {era} " + " ".join(self.fmt((k, b, era, d, h)) for d in range(10)))
        for b in ("L", "M"):
            L(f"H {b} all-eras by horizon dec0|dec9: " + " ".join(
                f"h{h}:{self.fmt(('DA', b, 'ALL', 0, h))}|{self.fmt(('DA', b, 'ALL', 9, h))}" for h in HORIZONS))
            L(f"RAW {b} h60 dec9 by era: " + " ".join(f"{e}:{self.fmt(('R', b, e, 9, 60))}" for e in eras))
        for b in ("L", "M"):
            L(f"S {b} h60 SUE quintile0..4")
            for era in eras + ["ALL"]:
                k = "SA" if era == "ALL" else "S"
                L(f" {era} " + " ".join(self.fmt((k, b, era, q, 60)) for q in range(5)))
            L(f"C {b} h60 EARtop+SUEtop by era: " + " ".join(f"{e}:{self.fmt(('C', b, e, 'top', 60))}" for e in eras)
              + " | EARtop with SUE: " + " ".join(f"{e}:{self.fmt(('T9', b, e, 'hasSUE', 60))}" for e in eras))
        for b in ("L", "M"):
            yrs = sorted(set(k[2] for k in self.acc if k[0] == "Y" and k[1] == b))
            L(f"Y {b} h60 dec9 by year: " + " ".join(f"{y % 100:02d}:{self.fmt(('Y', b, y, 9, 60))}" for y in yrs))
            L(f"Y {b} h60 dec0 by year: " + " ".join(f"{y % 100:02d}:{self.fmt(('Y', b, y, 0, 60))}" for y in yrs))
            L(f"CY {b} h60 combo by year: " + " ".join(f"{y % 100:02d}:{self.fmt(('CY', b, y, 'top', 60))}" for y in yrs))
