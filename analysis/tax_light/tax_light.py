"""Funds that trade inside the wrapper, held for years, after NJ tax vs SPY. Rules: results/tax-light-prereg.md
Usage: python3 tax_light.py ALM_DATA_DIR MOMENTUM_DECILES_CSV"""
import sys, numpy as np, pandas as pd
D, MOM = sys.argv[1:3]
LT, ORD, MIX = .214, .35, .268
FIN = .005                                                      # financing above T-bills

def px(t):
    a = pd.read_csv(f"{D}/prices/{t}.csv", parse_dates=["date"]).set_index("date"); return a[~a.index.duplicated()]
def real(t):
    a = px(t); y = (a.dividend / a.close.shift(1)).fillna(0)
    return a.adj_close.pct_change().fillna(0), y
def held(r, dist, rate):
    """$1 bought once; distributions taxed when paid (from the reinvested cash), rest taxed at 21.4% at the end."""
    v = b = 1.0; out = []
    for x, d in zip(r, dist):
        v0 = v; v *= 1 + x; c = v0 * d; t = c * rate; v -= t; b += c - t; out.append(v)
    out[-1] -= LT * max(v - b, 0) if v > b else -LT * (b - v)
    return np.array(out)
def cagr(v, yrs): return (v ** (1 / yrs) - 1) * 100
def dd(r): e = np.cumprod(1 + np.asarray(r)); return ((e / np.maximum.accumulate(np.r_[1, e])[1:]) - 1).min() * 100
def monthly(r): return (1 + r).groupby(r.index.to_period("M")).prod() - 1

SPY, SPYd = real("SPY")
def sim(t): return monthly(px(t).adj_close.pct_change().fillna(0))
bill = sim("BILSIM"); spm = sim("SPYSIM")
yld = monthly(SPYd).reindex(spm.index); y12 = (1 + yld).rolling(12).apply(np.prod, raw=True) - 1
dy = (y12 / 12).where(spm.index >= "1994-01", .03 / 12).ffill()   # market dividend yield; 3% a year before 1994

def compare(name, r, d, rate, s, sd, b, ann, show=True):
    """r fund, s SPY, b bills: aligned arrays, same frequency (ann periods a year)"""
    yrs = len(r) / ann; a = cagr(held(r, d, rate)[-1], yrs); m = cagr(held(s, sd, LT)[-1], yrs)
    x, z = np.asarray(r) - b, np.asarray(s) - b
    k = pd.Series(x).groupby(np.arange(len(x)) // (21 if ann > 12 else 1)).sum(); q = pd.Series(z).groupby(np.arange(len(x)) // (21 if ann > 12 else 1)).sum()
    beta = np.cov(k, q)[0, 1] / q.var(); vol = k.std() / q.std(); e = k - beta * q; al = e.mean() * 1200; t = e.mean() / e.std() * len(e) ** .5
    def gear(g):
        lr = np.asarray(s) * g - (g - 1) * (b + (FIN if g > 1 else 0) / ann); return cagr(held(lr, np.asarray(sd) * min(g, 1), LT)[-1], yrs)
    gb, gv = gear(beta), gear(vol); P = (np.prod(1 + np.asarray(r)) ** (1 / yrs) - 1) * 100; Q = (np.prod(1 + np.asarray(s)) ** (1 / yrs) - 1) * 100
    if show: print(f"{name:34s} yrs {yrs:4.1f} pre {P:5.1f} vs {Q:5.1f} | afterTax {a:5.2f} vs {m:5.2f} = {a-m:+5.2f} | DD {dd(r):6.1f} vs {dd(s):6.1f} | beta {beta:.2f} vol x{vol:.2f} alpha {al:+5.2f} t {t:+4.1f} | vs SPY at same beta {a-gb:+5.2f}, same vol {a-gv:+5.2f}")
    return a - m

def best3(r, s, idx):
    f = lambda x: (1 + pd.Series(np.asarray(x), idx)).groupby(idx.year).prod() - 1
    T = pd.DataFrame(dict(f=f(r), s=f(s))); e = (np.log1p(T.f) - np.log1p(T.s)) * 100; k = e.drop(e.nlargest(3).index)
    return e, f"pre-tax lead a year {e.mean():+5.2f}, without best 3 years {k.mean():+5.2f}, years ahead {np.mean(e>0)*100:.0f}% of {len(e)}"

bd = px("BILSIM").adj_close.pct_change().fillna(0)
print("== REAL FUNDS, whole life"); RF = {}
for t, rate in [(x, LT) for x in "SPMO MTUM JMOM FDMO QMOM XMMO PDP QUAL SPHQ USMV SPLV VLUE MOAT COWZ AVUV RSP".split()] + [("GDE", ORD), ("NTSX", ORD), ("RSST", ORD)]:
    r, d = real(t); i = r.index.intersection(SPY.index)[1:]; r, d = r.loc[i], d.loc[i]; RF[t] = r
    compare(t, r.values, d.values, rate, SPY.loc[i].values, SPYd.loc[i].values, bd.reindex(i).fillna(0).values, 252)
    print("   ", best3(r, SPY.loc[i], i)[1])

# ---- long models (monthly)
P = pd.read_csv(MOM, comment="#").set_index("date") / 100; P.index = pd.PeriodIndex(P.index.astype(str), freq="M")
W = {"winners top 30%": P[["PRIOR8", "PRIOR9", "HiPRIOR"]].mean(axis=1), "winners top 20%": P[["PRIOR9", "HiPRIOR"]].mean(axis=1), "winners top 10%": P["HiPRIOR"]}
gold, tlt, ief, dbc = (sim(x) for x in ("GLDSIM", "TLTSIM", "IEFSIM", "DBCSIM"))
M = pd.DataFrame(dict(spy=spm, bill=bill, gold=gold, tlt=tlt, ief=ief, dbc=dbc, dy=dy))
print("\n== momentum model vs real funds on the overlap (monthly)")
drag = {}
for w, x in W.items():
    gaps = []
    for t in ("SPMO", "MTUM", "PDP", "JMOM"):
        f = monthly(RF[t]).iloc[1:]; i = f.index.intersection(x.index); g = (np.prod(1 + x[i]) ** (12 / len(i)) - np.prod(1 + f[i]) ** (12 / len(i))) * 100; gaps.append(g)
        print(f"  {w:16s} vs {t:5s} corr {np.corrcoef(x[i], f[i])[0,1]:.2f} model minus fund {g:+.2f}%/yr  ({len(i)} months)")
    drag[w] = max(1.0, np.mean(gaps)); print(f"  -> yearly cost used {drag[w]:.2f}%")

def model(kind):
    m = M.copy()
    if kind in W:
        r = W[kind] - drag[kind] / 1200; return r, None, LT
    if kind == "gold 90/90": o = .9 * m.gold - .8 * (m.bill + FIN / 12); return .9 * m.spy + o - .0020 / 12, o + .0 * m.gold, ORD
    if kind == "bonds 90/60": o = .6 * m.ief - .5 * (m.bill + FIN / 12); return .9 * m.spy + o - .0020 / 12, o, MIX
    ex = m[["spy", "tlt", "gold", "dbc"]].sub(m.bill, axis=0); sg = np.sign((1 + ex).rolling(12).apply(np.prod, raw=True) - 1)
    pos = (sg * (.10 / ex.rolling(36).std() / 12 ** .5)).shift(1); raw = (pos * ex).mean(axis=1, skipna=False)
    sc = (.10 / (raw.rolling(36).std() * 12 ** .5)).shift(1).clip(upper=4); o = raw * sc - .015 / 12
    return m.spy + o, o, ORD

def ann_dist(o, kind):
    """overlay gains paid out in December when the year is positive; bond futures losses carry forward, others are lost"""
    y = o.groupby(o.index.year).sum(); c = 0.0; out = pd.Series(0.0, o.index)
    for k, v in y.items():
        v += c if kind.startswith("bonds") else 0; c = min(v, 0)
        if v > 0: out[out.index[out.index.year == k][-1]] = v
    return out
starts = {"winners top 30%": "1927-01", "winners top 20%": "1927-01", "winners top 10%": "1927-01", "gold 90/90": "1975-01", "bonds 90/60": "1962-02", "trend 100/100": "1975-01"}
print("\n== LONG MODELS after tax (monthly)")
for k, s0 in starts.items():
    r, o, rate = model(k); r = r.dropna(); extra = None if o is None else ann_dist(o.reindex(r.index), k)
    for a, z in ((s0, "2026-09"), (s0, "1992-12"), ("1993-01", "2009-12"), ("2010-01", "2026-09")):
        i = r.loc[max(pd.Period(a), r.index[0]):z].index; i = i[i.isin(M.index)]; d = M.dy[i].values
        # dividends at 21.4%; overlay payouts at their own rate, expressed as an equivalent amount
        dist = d if extra is None else d * .9 + extra[i].values * rate / LT
        name = f"{k} {i[0]}..{i[-1]}"
        compare(name, r[i].values, dist, LT, M.spy[i].values, d, M.bill[i].values, 12)
    i = r.index[r.index.isin(M.index)]; i = i[i >= "1993-01"]
    e, txt = best3(r[i], M.spy[i], i); print("    1993 on:", txt)
    lo = r.index[r.index.isin(M.index)]; R = (np.log1p(r[lo]) - np.log1p(M.spy[lo])).rolling(120).sum().dropna(); print(f"    behind SPY before tax in {np.mean(R<0)*100:.0f}% of 10-year windows, worst {(np.exp(R.min()/10)-1)*100:+.1f}%/yr ending {R.idxmin()}")
print("\n== RANDOM CONTROL: other prior-return groups, 1993-01..2026-09, no cost")
for c in P.columns:
    i = P.loc["1993-01":"2026-09"].index; compare(c, P[c][i].values, M.dy[i].values, LT, M.spy[i].values, M.dy[i].values, M.bill[i].values, 12)
