"""Candidate 5: turn monthly average put results (% of strike) into a cash-secured portfolio with T-bills and NJ tax.
Each month's puts get 1/1.5 of equity (45-day puts opened every 30 days). Drawdown is on monthly results only, so it understates.
Usage: python3 c5_portfolio.py DATA_DIR MONTHLY_FILE"""
import sys, numpy as np, pandas as pd
from common import px, rf_daily, ST
from c1_ibs_tilt import run, idx, N, bench
L = [l.split() for l in open(sys.argv[2])]; S = {r[0]: {x.split(":")[0]: float(x.split(":")[1].split("/")[0]) for x in r[1:]} for r in L}
rf = rf_daily(sys.argv[1], idx); m = sorted(set(S["SCREEN24"]) & set(S["SPY"])); T = pd.DataFrame({k: [S[k][x] for x in m] for k in S}, index=m)
print("months", len(m), m[0], m[-1]); print("per 45-day put, equal weight per month: mean", T.mean().round(3).to_dict(), "95% CI", (1.96 * T.std() / len(T) ** .5).round(3).to_dict(), "sd", T.std().round(2).to_dict(), "mean/sd", (T.mean() / T.std()).round(3).to_dict())
k = T.SCREEN24.std() / T.SPY.std(); d = T.SCREEN24 - k * T.SPY; print(f"SPY puts levered {k:.2f}x to equal risk: mean {k * T.SPY.mean():.3f}; screened minus that {d.mean():+.3f} +/- {1.96 * d.std() / len(d) ** .5:.3f}")
def port(x, tax):
    e, carry, pnl, out, yr = 1.0, 0.0, 0.0, [1.0], {}
    for i, k_ in enumerate(m):
        y, mo = 2000 + int(k_[:2]), int(k_[2:]); r = rf[(rf.index.year == y) & (rf.index.month == mo)].sum(); g = e * (x[i] / 100 / 1.5 + r); e += g; pnl += g
        if mo == 12 or i == len(m) - 1:
            t = pnl + carry; carry = min(t, 0); e -= ST * max(t, 0) * tax; pnl = 0
        out.append(e)
    o = pd.Series(out); return e ** (12 / len(m)) - 1, (o / o.cummax() - 1).min(), o
i0, i1 = int(np.searchsorted(idx, pd.Timestamp("2012-02-01"))), int(np.searchsorted(idx, pd.Timestamp("2026-09-01")))
b = run(1., 0., "SPY", np.zeros(N), i0=i0, i1=i1, tax=False)[0]; y = (idx[i1] - idx[i0]).days / 365.25; print(f"SPY {b.iloc[-1] ** (1 / y) - 1:.4f} pre-tax, after tax {bench(i0, i1)[1]:.4f}, daily DD {(b / b.cummax() - 1).min():.3f}")
for c in T:
    a, dd, o = port(T[c].values, 0); print(c, f"pre-tax {a:.4f} after tax {port(T[c].values, 1)[0]:.4f} monthly DD {dd:.3f}")
    h = o.iloc[::1]; yrs = pd.Series(h.values[1:], index=[x[:2] for x in m]).groupby(level=0).last(); print("   yearly pre-tax %", (yrs / yrs.shift(1).fillna(1) * 100 - 100).round(0).astype(int).to_dict())
