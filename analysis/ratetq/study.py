"""RateTQ robustness study. python3 -I study.py DATA_DIR"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratetq import *
D = sys.argv[1]
CUT = pd.Timestamp("2023-09-15")  # futures data end; gate left open afterwards
dfs = {m: build(D, f"{D}/ff{m}.csv") for m in [6, 7, 8, 9, 10, 11, 12]}
dfs["9x"] = build(D, f"{D}/ff9x.csv")
base = dict(gate_open_after=CUT)
P = [("2000-01-03", "2025-12-31"), ("2003-01-02", "2025-12-31"), ("2010-02-11", "2025-12-31"),
     ("2010-02-11", "2017-12-29"), ("2018-01-02", "2025-12-31"), ("2026-01-02", "2026-12-17")]

def row(name, df, p, asset="lev", delay=1, fee=0.001):
    sig = signals(df, {**base, **p}); out = [f"{name:38s}"]
    for st, en in P:
        eq, tr = run(df, sig, st, en, asset=asset, delay=delay, fee=fee)
        c, dd = stats(eq); out.append(f"{c*100:5.1f}/{dd*100:4.0f}")
    print(" | ".join(out))

print(f"{'variant (CAGR%/maxDD%)':38s} | 2000-25   | 2003-25   | 2010-25   | 2010-17   | 2018-25   | 2026ytd")
out = [f"{'TQQQ buy&hold (sim pre-2010)':38s}"]
for st, en in P:
    c, dd = stats(bh(dfs[9], st, en)); out.append(f"{c*100:5.1f}/{dd*100:4.0f}")
print(" | ".join(out))
out = [f"{'QQQ buy&hold':38s}"]
for st, en in P:
    c, dd = stats(bh(dfs[9], st, en, "qc")); out.append(f"{c*100:5.1f}/{dd*100:4.0f}")
print(" | ".join(out))
row("BASE", dfs[9], {})
row("BASE on QQQ (1x)", dfs[9], {}, asset="qqq")
print("-- futures contract months ahead")
for m in [6, 7, 8, 10, 11, 12]: row(f"{m} months ahead", dfs[m], {})
row("9m, stale 93.425 quotes dropped", dfs["9x"], {})
print("-- gate thresholds / days")
for hi, lo in [(0.40, 0.25), (0.60, 0.25), (0.75, 0.25), (0.50, 0.10), (0.50, 0.40), (0.40, 0.15), (0.60, 0.35)]:
    row(f"block>={hi:.2f} allow<={lo:.2f}", dfs[9], dict(hi=hi, lo=lo))
for nd in [1, 3, 10]: row(f"{nd} consecutive days", dfs[9], dict(ndays=nd))
print("-- trend averages")
for f, s in [(5, 20), (10, 30), (20, 50), (5, 10), (15, 30), (10, 15)]: row(f"SMA {f}/{s}", dfs[9], dict(fast=f, slow=s))
print("-- crash rules")
for d4 in [-0.03, -0.05]: row(f"one-day drop rule {d4*100:.0f}%", dfs[9], dict(d4=d4))
for vm in [2.5, 3.5]: row(f"vol drop rule {vm}x sd", dfs[9], dict(vm=vm))
for r5 in [-0.025, -0.05]: row(f"5-day re-entry floor {r5*100:.1f}%", dfs[9], dict(r5=r5))
print("-- each leg alone / removed")
row("no 3-sd rule", dfs[9], dict(sd3=False))
row("no -4% rule", dfs[9], dict(drop4=False))
row("no crash rules (gate+trend only)", dfs[9], dict(sd3=False, drop4=False))
row("crash rules only (no gate)", dfs[9], dict(gate=False))
row("10/20 trend exit always, no gate", dfs[9], dict(gate=False, trend_always=True))
row("10/20 trend always, no gate, no crash", dfs[9], dict(gate=False, trend_always=True, sd3=False, drop4=False))
row("gate + trend always", dfs[9], dict(trend_always=True))
print("-- execution")
row("trade one day later (open t+2)", dfs[9], {}, delay=2)
row("fee 0.30% per switch", dfs[9], {}, fee=0.003)
