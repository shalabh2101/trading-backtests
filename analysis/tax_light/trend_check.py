"""Is the trend overlay's model result real? Leg by leg, smoothed-data check, start-month/lookback shifts, and real trend funds.
Usage: python3 trend_check.py ALM_DATA_DIR MOMENTUM_DECILES_CSV"""
import io, contextlib, os
with contextlib.redirect_stdout(io.StringIO()):
    from tax_light import *
ex = M[["spy", "tlt", "gold", "dbc"]].sub(M.bill, axis=0)
def sleeve(cols, look=12, lag=1, longonly=False, cost=.015, vt=.10):
    e = ex[cols]; sg = np.sign((1 + e).rolling(look).apply(np.prod, raw=True) - 1)
    if longonly: sg = sg.clip(lower=0)
    raw = ((sg * (.10 / e.rolling(36).std() / 12 ** .5)).shift(lag) * e).mean(axis=1, skipna=False)
    return raw * (vt / (raw.rolling(36).std() * 12 ** .5)).shift(1).clip(upper=4) - cost / 12
def show(n, o, a, z="2026-09"):
    i = o.dropna().loc[a:z].index; o = o[i]; r = M.spy[i] + o; d = M.dy[i].values + ann_dist(o, "x").values * ORD / LT
    m, s = o.mean() * 1200, o.std() * 12 ** .5 * 100
    print(f"{n:40s} {i[0]}..{i[-1]} overlay {m:+5.2f}%/yr vol {s:4.1f} t {m/s*(len(i)/12)**.5:+4.1f} corr SPY {np.corrcoef(o, M.spy[i])[0,1]:+.2f} | ", end="")
    compare("", r.values, d, LT, M.spy[i].values, M.dy[i].values, M.bill[i].values, 12)
print("autocorrelation of monthly returns, before / after the real fund starts (a smoothed series flatters trend rules)")
for c, cut in (("gold", "2004-12"), ("dbc", "2006-03"), ("tlt", "2002-08"), ("spy", "1993-02")):
    x = M[c].loc["1975-01":]; print(f"  {c}: {x[:cut].autocorr():+.2f} / {x[cut:].autocorr():+.2f}")
A4 = ["spy", "tlt", "gold", "dbc"]
print("\nall four legs, by period");  [show("4 legs", sleeve(A4), a, z) for a, z in (("1993-01", "2009-12"), ("2006-04", "2026-09"), ("2010-01", "2026-09"))]
print("\nskip one extra month (removes most smoothing)"); [show("4 legs, one month later", sleeve(A4, lag=2), a, z) for a, z in (("1975-01", "2026-09"), ("1993-01", "2009-12"), ("2006-04", "2026-09"), ("2010-01", "2026-09"))]
print("\nreal traded prices only (2006 on) one leg at a time"); [show(c, sleeve([c]), "2006-04") for c in A4]
print("\nlookbacks, 2006 on"); [show(f"{k} months", sleeve(A4, look=k), "2006-04") for k in (3, 6, 9, 12, 18)]
show("long only", sleeve(A4, longonly=True), "2006-04")
print("\nREAL trend funds stacked on 100% SPY (fund return minus T-bills minus 0.5% financing), 10% volatility scaling not applied")
for t in "RYMFX AMFAX AQMIX AQMNX PQTAX PQTIX ABYIX ASFYX EQCHX EBSIX CSAIX LFMIX LOTIX WTMF FMF DBMF KMLM CTA".split():
    if not os.path.exists(f"{D}/prices/{t}.csv"): print("  no data", t); continue
    f = monthly(real(t)[0]).iloc[1:].loc[:"2026-09"]
    if len(f) < 36: continue
    show(t, (f - M.bill.reindex(f.index) - FIN / 12), str(f.index[0]))
