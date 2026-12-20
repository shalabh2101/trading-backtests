# region imports
from AlgorithmImports import *
from money_flow_lib import *
from money_flow_report import *
# endregion
"""
Money-flow gauges and deployment tests (SIP pacing, lump-sum staging, LEAP gate), 2026-12-20.

Project files: main.py (this), money_flow_lib.py (engine), money_flow_report.py (report sections).
No orders are placed. The algorithm pulls QC's daily split+dividend adjusted bars (total return) for ~34 ETFs,
CBOE VIX / VIX3M and the Treasury yield curve, runs every simulation in Python and logs only aggregates
(QC caps logs at 10 KB: SECTION picks which report runs).
"""
SECTION = "MAIN"        # MAIN | HIST | SIP | LUMP | LEAP
END = (2026, 9, 18)     # QC holds back the last ~90 days
TBILL_FALLBACK = {1998: 4.8, 1999: 4.64, 2000: 5.82, 2001: 3.39, 2002: 1.60, 2003: 1.01, 2004: 1.37, 2005: 3.15,
                  2006: 4.73, 2007: 4.36}


class MoneyFlowTest(QCAlgorithm):

    def initialize(self):
        self.set_start_date(END[0], END[1], END[2] - 4)
        self.set_end_date(*END)
        self.set_cash(100000)
        self.syms = {t: self.add_equity(t, Resolution.DAILY).symbol for t in TICKERS}
        self.ty = None
        try:
            self.ty = self.add_data(USTreasuryYieldCurveRate, "USTYCR", Resolution.DAILY).symbol
        except Exception as e:
            self.log(f"no treasury dataset: {e}")
        self.cboe = {}
        for t in ("VIX", "VIX3M", "VXV"):
            try:
                self.cboe[t] = self.add_data(CBOE, t, Resolution.DAILY).symbol
            except Exception as e:
                self.log(f"no CBOE {t}: {e}")

    def on_data(self, data):
        pass

    def cboe_series(self, t, start, end, emit):
        if t not in self.cboe:
            return None
        try:
            h = self.history(CBOE, self.cboe[t], start, end, Resolution.DAILY)
            s = h["close"].droplevel(0) if isinstance(h.index, pd.MultiIndex) else h["close"]
            s.index = pd.to_datetime(s.index).normalize()
            s = s[~s.index.duplicated(keep="last")].astype(float)
            s = s[s > 0]
            return s if len(s) else None
        except Exception as e:
            emit(f"cboe {t} failed: {e}")
            return None

    def build_market(self, emit):
        start, end = datetime(1998, 12, 1), datetime(END[0], END[1], END[2] + 1)
        h = self.history(list(self.syms.values()), start, end, Resolution.DAILY)
        names = {str(s): t for t, s in self.syms.items()}
        o = h["open"].unstack(level=0); c = h["close"].unstack(level=0)
        o.columns = [names.get(str(x), str(x)) for x in o.columns]
        c.columns = [names.get(str(x), str(x)) for x in c.columns]
        o.index = pd.to_datetime(o.index).normalize(); c.index = pd.to_datetime(c.index).normalize()
        o = o[~o.index.duplicated(keep="last")]; c = c[~c.index.duplicated(keep="last")]
        for t in TICKERS:
            if t not in c.columns:
                c[t] = np.nan; o[t] = np.nan
        days = c.index
        ext = pd.DataFrame(index=days)
        y = None
        src = "fallback-yearly"
        if self.ty is not None:
            try:
                th = self.history(USTreasuryYieldCurveRate, self.ty, start, end, Resolution.DAILY)
                if isinstance(th.index, pd.MultiIndex):
                    th = th.droplevel(0)
                th.index = pd.to_datetime(th.index).normalize()
                th = th[~th.index.duplicated(keep="last")]
                c3 = [x for x in th.columns if "three" in x.lower() and "month" in x.lower()][0]
                c10 = [x for x in th.columns if "ten" in x.lower() and "year" in x.lower()][0]
                y = th[c3].astype(float).reindex(days).ffill()
                ext["y3m"] = y
                ext["y10"] = th[c10].astype(float).reindex(days).ffill()
                src = f"treasury ({th.index[0].date()}..)"
            except Exception as e:
                emit(f"treasury history failed: {e}")
        if y is None or y.isna().all():
            y = pd.Series([TBILL_FALLBACK.get(d.year, 4.0) for d in days], index=days)
            ext["y3m"] = y
        y = y.bfill().fillna(4.0)
        vix = self.cboe_series("VIX", start, end, emit)
        v3 = self.cboe_series("VIX3M", start, end, emit)
        if v3 is None:
            v3 = self.cboe_series("VXV", start, end, emit)
        if vix is not None:
            ext["vix"] = vix.reindex(days).ffill()
        if v3 is not None:
            ext["vix3m"] = v3.reindex(days).ffill()
        # cash index: T-bills until BIL exists, then BIL, then SGOV from 2020-06
        cash = np.empty(len(days)); cash[0] = 100.0
        bil, sg = c["BIL"].values, c["SGOV"].values
        bil0 = c["BIL"].first_valid_index(); sg0 = pd.Timestamp("2020-06-01")
        for i in range(1, len(days)):
            d, dp = days[i], days[i - 1]
            if d >= sg0 and np.isfinite(sg[i]) and np.isfinite(sg[i - 1]):
                r = sg[i] / sg[i - 1]
            elif bil0 is not None and dp >= bil0 and np.isfinite(bil[i]) and np.isfinite(bil[i - 1]):
                r = bil[i] / bil[i - 1]
            else:
                r = 1 + y.iloc[i - 1] / 100 * (d - dp).days / 360
            cash[i] = cash[i - 1] * r
        c[CASH] = cash
        o[CASH] = np.r_[cash[0], cash[:-1]]
        firsts = {t: (c[t].first_valid_index().strftime("%Y-%m") if c[t].first_valid_index() is not None else None) for t in TICKERS}
        emit(f"DATA days {len(days)} {days[0].date()}..{days[-1].date()} yields={src} "
             f"vix={'none' if vix is None else str(vix.index[0].date())} vix3m={'none' if v3 is None else str(v3.index[0].date())}")
        emit("FIRST " + " ".join(f"{t}:{v}" for t, v in firsts.items()))
        return Market(o[c.columns], c, ext)

    def on_end_of_algorithm(self):
        lines = []
        try:
            mk = self.build_market(lines.append if SECTION == "MAIN" else (lambda s: None))
            SECTIONS[SECTION](mk, lines.append)
        except Exception as e:
            import traceback
            lines.append(f"ERR {e} {traceback.format_exc()[-1500:]}")
        txt = "\n".join(lines)
        head, rest = txt[:9300], txt[9300:]
        for i in range(0, len(head), 3000):
            self.log(head[i:i + 3000])
        for n in range(48):
            chunk = rest[n * 200:(n + 1) * 200]
            if not chunk:
                break
            self.set_runtime_statistic(f"Z{n:02d}", chunk)
