# region imports
from AlgorithmImports import *
from etf_rotation_lib import *
from etf_rotation_report import *
# endregion
"""
ETF Rotation Runbook v2 (monthly dual momentum) - independent test, 2026-12-20.

Project files: main.py (this), etf_rotation_lib.py (engine), etf_rotation_report.py (report sections).
No orders are placed. The algorithm pulls QuantConnect's daily split+dividend adjusted bars (total return) for the
11 SPDR sector ETFs, SPY, QQQ, GLD, AGG, BIL, SGOV and the 3-month T-bill yield, runs the whole simulation in
Python, and logs only aggregated results (QC caps logs at 10 KB: SECTION picks which report runs).
"""
SECTION = "MAIN"        # MAIN | GRID | DETAIL | PORT | CURVES
END = (2026, 9, 18)     # QC holds back the last ~90 days

TICKERS = SECT11 + ["SPY", "QQQ", "GLD", "AGG", "BIL", "SGOV"]
# Fallback only if the Treasury yield dataset is unavailable: yearly average 3-month T-bill yields (%), from memory.
TBILL_FALLBACK = {1998: 4.8, 1999: 4.64, 2000: 5.82, 2001: 3.39, 2002: 1.60, 2003: 1.01, 2004: 1.37, 2005: 3.15,
                  2006: 4.73, 2007: 4.36}


class EtfRotationTest(QCAlgorithm):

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

    def on_data(self, data):
        pass

    def build_market(self, emit):
        start, end = datetime(1998, 12, 1), datetime(END[0], END[1], END[2] + 1)
        h = self.history(list(self.syms.values()), start, end, Resolution.DAILY)
        names = {str(s): t for t, s in self.syms.items()}
        o = h["open"].unstack(level=0); c = h["close"].unstack(level=0)
        o.columns = [names.get(str(x), str(x)) for x in o.columns]
        c.columns = [names.get(str(x), str(x)) for x in c.columns]
        o.index = pd.to_datetime(o.index).normalize(); c.index = pd.to_datetime(c.index).normalize()
        o = o[~o.index.duplicated(keep="last")]; c = c[~c.index.duplicated(keep="last")]
        days = c.index
        # 3-month T-bill yield (percent) per day
        y = None
        src = "fallback-yearly"
        if self.ty is not None:
            try:
                th = self.history(USTreasuryYieldCurveRate, self.ty, start, end, Resolution.DAILY)
                col = [x for x in th.columns if "three" in x.lower() and "month" in x.lower()][0]
                ys = th[col].droplevel(0) if isinstance(th.index, pd.MultiIndex) else th[col]
                ys.index = pd.to_datetime(ys.index).normalize()
                ys = ys[~ys.index.duplicated(keep="last")].astype(float)
                y = ys.reindex(days).ffill()
                src = f"treasury-3m ({ys.index[0].date()}..)"
            except Exception as e:
                emit(f"treasury history failed: {e}")
        if y is None or y.isna().all():
            y = pd.Series([TBILL_FALLBACK.get(d.year, 4.0) for d in days], index=days)
        y = y.bfill().fillna(4.0)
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
        firsts = {t: (c[t].first_valid_index().date() if c[t].first_valid_index() is not None else None) for t in TICKERS}
        emit(f"DATA days {len(days)} {days[0].date()}..{days[-1].date()} cash={src}, BIL from {bil0.date() if bil0 is not None else None}, SGOV from {sg0.date()}")
        emit("FIRST " + " ".join(f"{t}:{v}" for t, v in firsts.items()))
        return Market(o[c.columns], c)

    def on_end_of_algorithm(self):
        lines = []
        try:
            mk = self.build_market(lines.append if SECTION == "MAIN" else (lambda s: None))
            cx = Ctx(mk)
            SECTIONS[SECTION](cx, lines.append)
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
