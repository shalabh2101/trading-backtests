"""Smoke test for quantconnect/money_flow_lib.py on synthetic data (no real prices). Usage:
python analysis/money_flow_local_test.py [SECTION ...]"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "quantconnect"))
import numpy as np, pandas as pd
from money_flow_lib import *
from money_flow_report import SECTIONS

rng = np.random.default_rng(1)
days = pd.bdate_range("1998-12-01", "2026-09-18")
n = len(days)
mkt = rng.normal(0.0003, 0.012, n)
cols = {}
first = {"XLRE": "2015-10-08", "XLC": "2018-06-19", "INDA": "2012-02-03", "HYG": "2007-04-11", "UUP": "2007-03-01",
         "GLD": "2004-11-18", "TLT": "2002-07-30", "IEF": "2002-07-30", "SHY": "2002-07-30", "LQD": "2002-07-30",
         "DBC": "2006-02-06", "VNQ": "2004-09-29", "TIP": "2003-12-05", "EEM": "2003-04-14", "FXI": "2004-10-08",
         "RSP": "2003-05-01", "BIL": "2007-05-30", "SGOV": "2020-06-01", "IWM": "2000-05-26", "EFA": "2001-08-27",
         "QQQ": "1999-03-10"}
for t in TICKERS:
    b = rng.uniform(0.3, 1.3) if t not in ("SHY", "IEF", "TLT", "BIL", "SGOV", "UUP", "GLD") else rng.uniform(-0.2, 0.2)
    r = b * mkt + rng.normal(0.0001, 0.008, n)
    p = 100 * np.exp(np.cumsum(r))
    s = pd.Series(p, index=days)
    if t in first:
        s[s.index < pd.Timestamp(first[t])] = np.nan
    cols[t] = s
c = pd.DataFrame(cols)
o = c.shift(1).fillna(c)
y = pd.Series(np.clip(3 + np.cumsum(rng.normal(0, 0.03, n)), 0, 6), index=days)
cash = 100 * np.cumprod(1 + y.shift(1).fillna(3).values / 100 / 252)
c[CASH] = cash; o[CASH] = np.r_[cash[0], cash[:-1]]
vix = pd.Series(np.clip(18 - 600 * pd.Series(mkt).rolling(20).mean().fillna(0).values + rng.normal(0, 2, n), 9, 80), index=days)
ext = pd.DataFrame({"vix": vix, "vix3m": (vix.rolling(60).mean() + 1).where(days >= pd.Timestamp("2007-12-04")),
                    "y3m": y, "y10": y + np.sin(np.arange(n) / 900) * 2}, index=days)
mk = Market(o, c, ext)
for sec in (sys.argv[1:] or list(SECTIONS)):
    t0 = time.time()
    out = []
    SECTIONS[sec](mk, out.append)
    txt = "\n".join(out)
    print(f"==== {sec}: {len(txt)} chars, {time.time() - t0:.1f}s")
    print(txt[:3000])
