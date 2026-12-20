"""Run the ETF rotation engine on synthetic data (debug only; real numbers come from QuantConnect)."""
import sys, time
sys.path.insert(0, sys.argv[1])
import numpy as np, pandas as pd
from etf_rotation_lib import *
from etf_rotation_report import *

rng = np.random.default_rng(1)
days = pd.bdate_range("1998-12-22", "2026-09-18")
incep = {t: "1998-12-22" for t in SECT9}
incep.update({"XLRE": "2015-10-08", "XLC": "2018-06-19", "SPY": "1998-12-22", "QQQ": "1999-03-10",
              "GLD": "2004-11-18", "AGG": "2003-09-29"})
C, O = {}, {}
for t, d0 in incep.items():
    r = rng.normal(0.0003, 0.013, len(days))
    p = 100 * np.exp(np.cumsum(r))
    o = p * np.exp(rng.normal(0, 0.003, len(days)))
    m = days < pd.Timestamp(d0)
    p[m] = np.nan; o[m] = np.nan
    C[t] = p; O[t] = o
cash = 100 * np.cumprod(np.full(len(days), 1 + 0.02 / 252))
C[CASH] = cash; O[CASH] = np.r_[cash[0], cash[:-1]]
mk = Market(pd.DataFrame(O, index=days), pd.DataFrame(C, index=days))
cx = Ctx(mk)
for name in sys.argv[2:]:
    t = time.time()
    lines = []
    SECTIONS[name](cx, lines.append)
    txt = "\n".join(lines)
    print(txt[:6000]); print(f"--- {name}: {len(txt)} chars, {time.time() - t:.1f}s")
