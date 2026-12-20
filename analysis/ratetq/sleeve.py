"""(curve and drawdown are after the yearly sleeve tax) SPY core + RateTQ sleeve, rebalanced each year end. Sleeve gains taxed yearly at 35% (losses carried),
SPY core taxed 21.4% on its gain at the end (rebalance trades in the core ignored). python3 -I sleeve.py DATA"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratetq import *
D = sys.argv[1]
df = build(D, f"{D}/ff9.csv"); sig = signals(df, dict(gate_open_after=pd.Timestamp("2023-09-15")))
spy = load_px(D, "SPY").c.reindex(df.index)
for st, en in [("2000-01-03", "2025-12-31"), ("2007-10-09", "2025-12-31"), ("2010-02-11", "2025-12-31")]:
    eq, _ = run(df, sig, st, en); s = spy.loc[st:en] / spy.loc[st]
    for w in [0.0, 0.1, 0.2, 0.3, 1.0]:
        v = 1.0; carry = 0; daily = []; basis = 1 - w; core = 1 - w; sl = w
        years = sorted(set(eq.index.year))
        for y in years:
            e = eq[eq.index.year == y]; ss = s[s.index.year == y]
            e0 = eq[eq.index < e.index[0]].iloc[-1] if (eq.index < e.index[0]).any() else e.iloc[0]
            s0 = s[s.index < ss.index[0]].iloc[-1] if (s.index < ss.index[0]).any() else ss.iloc[0]
            daily += list(core * ss / s0 + sl * e / e0)
            core_end = core * ss.iloc[-1] / s0; sl_end = sl * e.iloc[-1] / e0
            g = sl_end - sl + carry
            tax = 0.35 * g if g > 0 else 0; carry = min(0, g)
            sl_end -= tax
            tot = core_end + sl_end
            # rebalance: move money between core and sleeve; buying core adds basis, selling core realises proportional gain (taxed LT)
            new_core = tot * (1 - w)
            if new_core < core_end:  # sell core
                sold = core_end - new_core; gain = sold * (1 - basis / core_end); tot -= 0.214 * max(0, gain)
                basis *= new_core / core_end; new_core = tot * (1 - w)
            else:
                basis += new_core - core_end
            core, sl = new_core, tot * w
        final = core - 0.214 * max(0, core - basis) + sl
        curve = pd.Series(daily); dd = (curve / curve.cummax() - 1).min()
        yrs = (eq.index[-1] - eq.index[0]).days / 365.25
        pre = curve.iloc[-1] ** (1 / yrs) - 1
        print(f"{st[:4]}-{en[:4]} sleeve {int(w*100):2d}%: before final sale {pre*100:5.1f}%/yr, after all tax {(final**(1/yrs)-1)*100:5.1f}%/yr, max DD {dd*100:4.0f}%")
