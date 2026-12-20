"""S15 (RateTQ sleeve) vs S14 (UPRO trend sleeve) on the same frame: SPY core + sleeve, yearly rebalance,
sleeve gains taxed 35% yearly (losses carried), core taxed 21.4% at the end. python3 -I h2h.py DATA"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratetq import *
D = sys.argv[1]
df = build(D, f"{D}/ff9.csv"); sig = signals(df, dict(gate_open_after=pd.Timestamp("2023-09-15")))
spy = load_px(D, "SPY").reindex(df.index); upro = load_px(D, "UPRO").reindex(df.index)
sr = spy.c.pct_change(); cost = 2 * df.rfd + 0.02 / 252
simu = (1 + 3 * sr - cost).fillna(1).cumprod()
f0 = upro.c.first_valid_index()
u = simu * (upro.c.loc[f0] / simu.loc[f0]); u[df.index >= f0] = upro.c[df.index >= f0]
real = (u.loc["2025-12-31"] / u.loc["2009-06-26"]) ** (1 / 16.5) - 1
simg = (simu.loc["2025-12-31"] / simu.loc["2009-06-26"]) ** (1 / 16.5) - 1
print(f"UPRO check 2009-06-26..2025: simulated 3x {simg*100:.1f}%/yr vs real {real*100:.1f}%/yr")
# S14 signal on SPY close (proxy for the index): above 200-day SMA and 20-day vol of log returns < 20%
lr = np.log(spy.c / spy.c.shift(1))
s14 = ((spy.raw > spy.raw.rolling(200).mean()) & (lr.rolling(20).std() * np.sqrt(252) < 0.20)).astype(float)
pos = s14.shift(1).fillna(0)  # trade next day near the close
cashr = df.cc.pct_change().fillna(0); ur = u.pct_change().fillna(0)
sw = pos.diff().abs().fillna(0)
s14_eq = (1 + pos * ur + (1 - pos) * cashr - sw * 0.001).cumprod()

def sleeve(eq, st, en, w):
    e = eq.loc[st:en] / eq.loc[st]; s = spy.c.loc[st:en] / spy.c.loc[st]
    carry = 0; daily = []; basis = core = 1 - w; sl = w
    for y in sorted(set(e.index.year)):
        ee = e[e.index.year == y]; ss = s[s.index.year == y]
        e0 = e[e.index < ee.index[0]].iloc[-1] if (e.index < ee.index[0]).any() else ee.iloc[0]
        s0 = s[s.index < ss.index[0]].iloc[-1] if (s.index < ss.index[0]).any() else ss.iloc[0]
        daily += list(core * ss / s0 + sl * ee / e0)
        ce = core * ss.iloc[-1] / s0; se = sl * ee.iloc[-1] / e0
        g = se - sl + carry; se -= 0.35 * g if g > 0 else 0; carry = min(0, g)
        tot = ce + se; nc = tot * (1 - w)
        if nc < ce:
            gain = (ce - nc) * (1 - basis / ce); tot -= 0.214 * max(0, gain); basis *= nc / ce; nc = tot * (1 - w)
        else: basis += nc - ce
        core, sl = nc, tot * w
    final = core - 0.214 * max(0, core - basis) + sl
    c = pd.Series(daily); yrs = (e.index[-1] - e.index[0]).days / 365.25
    return (final ** (1 / yrs) - 1) * 100, (c / c.cummax() - 1).min() * 100

print("\nperiod | sleeve | S15 RateTQ after tax / DD | S14 UPRO-trend after tax / DD | SPY")
for st, en in [("2000-01-03", "2025-12-31"), ("2007-10-09", "2025-12-31"), ("2010-02-11", "2025-12-31"), ("2018-01-02", "2025-12-31"), ("2026-01-02", "2026-12-17")]:
    sp = sleeve(s14_eq, st, en, 0.0)
    for w in [0.1, 0.2, 0.3]:
        a = sleeve(eq_r := run(df, sig, "2000-01-03", "2026-12-17")[0], st, en, w); b = sleeve(s14_eq, st, en, w)
        print(f"{st[:4]}-{en[:4]} | {int(w*100)}% | {a[0]:5.1f} / {a[1]:4.0f} | {b[0]:5.1f} / {b[1]:4.0f} | {sp[0]:5.1f} / {sp[1]:4.0f}")
# sleeve-alone yearly, worst year
eq_r = run(df, sig, "2000-01-03", "2026-12-17")[0]
for name, e in [("RateTQ", eq_r), ("S14 sleeve", s14_eq.loc["2000-01-03":])]:
    y = e.resample("YE").last().pct_change().dropna()
    print(f"{name}: worst calendar year {y.min()*100:.0f}% ({y.idxmin().year}), years down {int((y<0).sum())} of {len(y)}")
print("S14 switches/yr 2000-26:", round(sw.loc['2000':].sum() / 27, 1))
print("today's RateTQ position (signal at 2026-12-17 close, gate assumed open):", int(sig.iloc[-1]))
