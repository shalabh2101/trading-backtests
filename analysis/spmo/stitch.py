"""QuantConnect accounts to 25 Sep 2026 carried to now with the free-price extension (approximate). Usage: python3 stitch.py ALM_DATA_DIR"""
import sys, os, re; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmo_checks as K, pandas as pd
F, Fy = K.px("SPMO"); T = open("results/spmo/qc_spy.txt").read(); end = pd.Timestamp("2026-12-21")
q4 = {"S12 d1": -.321, "S12 d15": -.302, "S12 d1 nofilter": -.332}   # extension.txt, 25 Sep to 24 Dec
for name, start in (("S12 d1", "2015"), ("S12 d15", "2015"), ("S12 d1 nofilter", "2015")):
    g = re.search(rf"BOOK {name}\|gross\|{start} first (\S+) v (\S+)", T); n = re.search(rf"BOOK {name}\|net\|{start} first \S+ v (\S+) net (\S+)", T)
    a = pd.Timestamp(g[1]); d = (end - a).days; v, w = float(n[1]), float(n[2]); loss = -q4[name] * v
    net = w - loss * (1 - .35)      # the fall first cancels this year's short-term gains, taxed at 35%
    f = lambda r: K.cagr((1 + r.loc[a:end][1:]).prod(), d); h = lambda r, y: K.cagr(K.held(r.loc[a:end][1:], y.loc[a:end][1:]), d)
    print(f"{name:16s} from {a.date()}: pre-tax S12 {K.cagr(float(g[2])*(1+q4[name]), d):.1f} SPMO {f(F):.1f} SPY {f(K.S):.1f} | after tax S12 {K.cagr(net, d):.1f} SPMO {h(F, Fy):.1f} SPY {h(K.S, K.Sy):.1f} | $15,000 after tax: {15*net:.0f}k / {15*K.held(F.loc[a:end][1:],Fy.loc[a:end][1:]):.0f}k / {15*K.held(K.S.loc[a:end][1:],K.Sy.loc[a:end][1:]):.0f}k")
s = F.loc["2026-06":]; e = (1 + s).cumprod(); print("SPMO drop from its 2026 high", round((e / e.cummax() - 1).min() * 100, 1))
