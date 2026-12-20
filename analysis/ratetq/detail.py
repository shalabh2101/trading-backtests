"""RateTQ detail: sim calibration, yearly table, trades CI, best-3-years, after-tax vs SPY, sleeve.
python3 -I detail.py DATA_DIR"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratetq import *
D = sys.argv[1]
ST, LT = 0.35, 0.214
df = build(D, f"{D}/ff9.csv")
base = dict(gate_open_after=pd.Timestamp("2023-09-15"))
sig = signals(df, base)
spy = load_px(D, "SPY").reindex(df.index)

# 1. synthetic 3x vs real TQQQ over the real fund's life
q = df.qc; r = q.pct_change(); cost = 2 * df.rfd + 0.02 / 252
sim = (1 + 3 * r - cost).loc["2010-02-12":"2025-12-31"].prod() ** (1 / 15.89) - 1
real = (df.lc.loc["2025-12-31"] / df.lc.loc["2010-02-11"]) ** (1 / 15.89) - 1
print(f"synthetic 3x {sim*100:.1f}%/yr vs real TQQQ {real*100:.1f}%/yr 2010-25 (sim overstates by {(sim-real)*100:.1f} pts)")

def taxed(eq, trades, start, end, d):
    """after-tax value of 1: realise gain on every switch (both legs), net per calendar year,
    ST if spell < 365 days, losses carried forward, tax paid at year end, final liquidation taxed."""
    pts = [pd.Timestamp(start)] + [t for t, _ in trades] + [eq.index[-1]]
    v = 1.0; carry = 0.0; yearly_gain = {}; spells = []
    for a, b in zip(pts[:-1], pts[1:]):
        g = eq.loc[b] / eq.loc[a] - 1
        spells.append((a, b, g))
    # simulate tax by scaling: track after-tax value multiplicatively per spell, tax at year end
    v = 1.0; pend = {"st": 0.0, "lt": 0.0}; cur_year = pts[0].year; out = []
    for a, b, g in spells:
        if b.year != cur_year:
            # pay tax for years in between
            net = pend["st"] + pend["lt"] + carry
            if net > 0:
                stp = max(0, pend["st"] + min(0, carry + pend["lt"]))
                tax = ST * max(0, min(stp, net)) + LT * max(0, net - max(0, min(stp, net)))
                v -= tax; carry = 0
            else:
                carry = net
            pend = {"st": 0.0, "lt": 0.0}; cur_year = b.year
        gain = v * g
        pend["st" if (b - a).days < 365 else "lt"] += gain
        v += gain
    net = pend["st"] + pend["lt"] + carry
    if net > 0:
        v -= ST * min(net, max(0, pend["st"])) + LT * max(0, net - max(0, pend["st"]))
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    return v ** (1 / yrs) - 1

def spy_after(start, end):
    s = spy.c.loc[start:end]; yrs = (s.index[-1] - s.index[0]).days / 365.25
    g = s.iloc[-1] / s.iloc[0]
    return g ** (1 / yrs) - 1, (1 + (g - 1) * (1 - LT)) ** (1 / yrs) - 1, (s / s.cummax() - 1).min()

print("\nperiod | RateTQ pre/after-tax/DD | SPY pre/after-tax/DD | switches/yr")
for st, en in [("2000-01-03", "2025-12-31"), ("2003-01-02", "2025-12-31"), ("2007-10-09", "2025-12-31"), ("2010-02-11", "2025-12-31"), ("2018-01-02", "2025-12-31")]:
    eq, tr = run(df, sig, st, en)
    c, dd = stats(eq); at = taxed(eq, tr, st, en, df)
    sc, sat, sdd = spy_after(st, en)
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    print(f"{st[:4]}-{en[:4]} | {c*100:5.1f} / {at*100:5.1f} / {dd*100:4.0f} | {sc*100:5.1f} / {sat*100:5.1f} / {sdd*100:4.0f} | {len(tr)/yrs:.1f}")

# yearly table (sim before 2010)
eq, tr = run(df, sig, "2000-01-03", "2026-12-17")
ye = eq.resample("YE").last(); ye = pd.concat([pd.Series([1.0], index=[pd.Timestamp("1999-12-31")]), ye])
yr = ye.pct_change().dropna()
by = bh(df, "2000-01-03", "2026-12-17").resample("YE").last()
by = pd.concat([pd.Series([1.0], index=[pd.Timestamp("1999-12-31")]), by]).pct_change().dropna()
sy = spy.c.loc["1999-12-31":"2026-12-17"].resample("YE").last().pct_change().dropna()
inv = sig.loc["2000":"2026-12-17"].resample("YE").mean()
print("\nyear | RateTQ | 3x hold | SPY | % days in")
for y in yr.index:
    print(f"{y.year} | {yr[y]*100:7.1f} | {by.get(y, float('nan'))*100:7.1f} | {sy.get(y, float('nan'))*100:6.1f} | {inv.get(y)*100:3.0f}")

# best 3 years removed (2010-25 real fund)
y2 = yr.loc["2010":"2025"]; y2.iloc[0] = eq.loc["2010-12-31"] / eq.loc["2010-02-11"] - 1
best = y2.sort_values().index[-3:]
rest = (1 + y2.drop(best)).prod() ** (1 / (len(y2) - 3)) - 1
sb = sy.loc["2010":"2025"]; sbest = sb.sort_values().index[-3:]
print(f"\n2010-25 without best 3 years ({[b.year for b in best]}): {rest*100:.1f}%/yr; SPY without its best 3: {((1+sb.drop(sbest)).prod()**(1/(len(sb)-3))-1)*100:.1f}%/yr")
# without 2020 and 2022 (the two saves)
for drop in [[2020], [2022], [2020, 2022]]:
    k = y2.drop([pd.Timestamp(f"{d}-12-31") for d in drop]); kb = by.loc["2010":"2025"].drop([pd.Timestamp(f"{d}-12-31") for d in drop])
    print(f"  excluding {drop}: RateTQ {((1+k).prod()**(1/len(k))-1)*100:.1f}%/yr vs TQQQ hold {((1+kb).prod()**(1/len(kb))-1)*100:.1f}%/yr")

# trade level (2010-25)
eq, tr = run(df, sig, "2010-02-11", "2025-12-31")
pts = [t for t, _ in tr]
ins = [(a, b) for (a, pa), (b, pb) in zip(tr, tr[1:] + [(eq.index[-1], 0)]) if pa == 1]
g = np.array([eq.loc[b] / eq.loc[a] - 1 for a, b in ins])
print(f"\n{len(g)} TQQQ spells 2010-25: mean {g.mean()*100:.1f}% ± {1.96*g.std(ddof=1)/np.sqrt(len(g))*100:.1f}% (95% CI), median {np.median(g)*100:.1f}%, wins {np.mean(g>0)*100:.0f}%")
gs = np.sort(g)[::-1]
tot = np.prod(1 + g); top5 = np.prod(1 + gs[:5]); print(f"  top 5 spells multiply x{top5:.1f} of total x{tot:.1f}; without them x{tot/top5:.1f}")
hold = [(b - a).days for a, b in ins]; print(f"  calendar days per spell: median {np.median(hold):.0f}, {np.mean(np.array(hold) >= 365)*100:.0f}% held a year+")
