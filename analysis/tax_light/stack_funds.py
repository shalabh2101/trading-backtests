"""Follow-up, chosen AFTER seeing the screen: can SPY + trend be held in a cash account with real funds?
SSO (2x S&P) or UPRO supplies the S&P exposure from part of the money; the rest goes into trend ETFs. Rebalanced once a year, NJ tax, 5 bps.
Usage: python3 stack_funds.py ALM_DATA_DIR MOMENTUM_DECILES_CSV"""
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from tax_light import *
R, Y = {}, {}
for t in "SPY SSO UPRO AQMIX WTMF FMF DBMF KMLM CTA RSST GLD IEF BIL".split(): R[t], Y[t] = real(t)
R, Y = pd.DataFrame(R).loc["2006":], pd.DataFrame(Y).loc["2006":]
R = R.where(R.notna()); T = ["AQMIX", "WTMF", "FMF", "DBMF", "KMLM", "CTA"]
for t in T:                                              # drop each fund's first day (no prior close)
    f = R[t].first_valid_index(); R.loc[f, t] = np.nan
R["AVG"], Y["AVG"] = R[T].mean(axis=1), Y[T].where(R[T].notna()).mean(axis=1)
RATE = dict.fromkeys(R.columns, ORD); RATE.update(SPY=LT, GLD=LT)

def port(w, a, z="2026-12-22", taxed=True):
    """average-cost basis, yearly rebalance on the first trading day (gains long-term), losses carried forward"""
    r, y = R.loc[a:z], Y.loc[a:z]; k = list(w); v = np.array([w[x] for x in k], float); b = v.copy(); W0 = v.copy()
    rr, yy = r[k].fillna(0).values, y[k].fillna(0).values; rt = np.array([RATE[x] for x in k]); yr = r.index.year; carry = 0.0; out = []
    for i in range(len(r)):
        if i and yr[i] != yr[i - 1] and len(k) > 1:
            V = v.sum(); tgt = W0 * V; tr = tgt - v; g = sum((-tr[j]) * (1 - b[j] / v[j]) for j in range(len(k)) if tr[j] < 0) + carry
            tax = LT * max(g, 0) if taxed else 0; carry = min(g, 0); c = np.abs(tr).sum() * .0005
            for j in range(len(k)): b[j] = b[j] * tgt[j] / v[j] if tr[j] < 0 else b[j] + tr[j]
            s = (V - tax - c) / V; v, b = tgt * s, b * s
        d = v * yy[i]; v = v * (1 + rr[i])
        if taxed: v -= d * rt; b += d * (1 - rt)
        out.append(v.sum())
    e = pd.Series(out, r.index); g = v.sum() - b.sum() + carry; fin = v.sum() - (LT * g if taxed else 0)
    n = (r.index[-1] - r.index[0]).days / 365.25; return e, cagr(fin, n), n
def row(n, w, a, z="2026-12-22", full=False):
    e, _, yrs = port(w, a, z, False); at = port(w, a, z)[1]; s, _, _ = port({"SPY": 1}, a, z, False); sa = port({"SPY": 1}, a, z)[1]
    D = lambda x: (x / x.cummax() - 1).min() * 100; x, q = (monthly(k.pct_change().fillna(0)) for k in (e, s)); vol = x.std() / q.std()
    f = lambda x: x.groupby(x.index.year).last().pipe(lambda h: h / h.shift(1).fillna(1) - 1) * 100
    d = (np.log1p(f(e) / 100) - np.log1p(f(s) / 100)) * 100; te = (x - q); t = te.mean() / te.std() * len(te) ** .5
    print(f"{n:34s} {a[:7]}..{z[:7]} pre {cagr(e.iloc[-1], yrs):5.1f} vs {cagr(s.iloc[-1], yrs):5.1f} | afterTax {at:5.2f} vs {sa:5.2f} = {at-sa:+5.2f} | DD {D(e):6.1f} vs {D(s):6.1f} | vol x{vol:.2f} lead t {t:+.1f} | without best 3 yrs {d.drop(d.nlargest(3).index).mean() if len(d) > 4 else np.nan:+5.2f}")
    if full: print((pd.DataFrame(dict(stack=f(e), spy=f(s)))).round(1).T.to_string())
mix = {"100/50 with SSO": lambda x: {"SSO": .5, x: .5}, "100/67 with UPRO": lambda x: {"UPRO": 1 / 3, x: 2 / 3}, "100/25 with SPY+SSO": lambda x: {"SPY": .5, "SSO": .25, x: .25}}
print("== average of every trend fund alive that day"); 
for m, f in mix.items():
    for a, z in (("2010-02-01", "2026-12-22"), ("2010-02-01", "2018-06-30"), ("2018-07-01", "2026-12-22")): row(m + " AVG", f("AVG"), a, z, m.startswith("100/50") and a[:4] == "2010" and z[:4] == "2026")
print("== controls: same S&P exposure, trend swapped for something else")
for x in ("BIL", "IEF", "GLD"): 
    for a in ("2010-02-01", "2018-07-01"): row(f"100/50 with SSO {x}", {"SSO": .5, x: .5}, a)
print("== each trend fund, 100/50 with SSO, since its start")
for t, a in dict(AQMIX="2010-02-01", WTMF="2011-02-01", FMF="2013-09-01", DBMF="2019-06-01", KMLM="2021-01-01", CTA="2022-04-01").items(): row(t, {"SSO": .5, t: .5}, a)
for t in ("AQMIX", "DBMF", "AVG", "WTMF"): row(t + " since DBMF", {"SSO": .5, t: .5}, "2019-06-01")
print("== start-date shift, 100/50 AVG"); [row(f"start {a}", {"SSO": .5, "AVG": .5}, a) for a in ("2011-01-03", "2012-01-03", "2013-01-02", "2015-01-02", "2016-01-04", "2019-01-02", "2020-01-02", "2023-01-03")]
