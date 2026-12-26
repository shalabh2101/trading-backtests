"""S12 from Oct to Dec 2026, which QuantConnect doesn't serve yet: the same code on free prices of today's S&P 500 members.
Usage: python3 s12_extension.py ALM_DATA_DIR"""
import sys, types, json, os, numpy as np, pandas as pd
D = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
mem = list(json.load(open(f"{D}/index_constituents.json"))["sp500"]); cols = {}
for t in mem + ["SPY", "SPMO"]:
    p = f"{D}/prices/{t}.csv"
    if os.path.exists(p):
        a = pd.read_csv(p, usecols=["date", "adj_close"], parse_dates=["date"]).drop_duplicates("date").set_index("date").adj_close; cols[t] = a["2022-06":]
W = pd.DataFrame(cols); W = W[W.SPY.notna()]; W.index += pd.Timedelta(hours=16); print("members with prices", W.shape[1] - 2, "last", W.index[-1])
class Any:
    def __getattr__(s, k): return Any()
    def __call__(s, *a, **k): return Any()
class Sym:
    def __init__(s, t): s.id = t
class QC(Any):
    def add_equity(s, t, r): o = Any(); o.symbol = Sym(t); return o
    def log(s, m): pass
    def history(s, l, n, r): return W[W.index < s.time.normalize()].iloc[-n:][[x.id for x in l]].stack().swaplevel().to_frame("close")
m = types.ModuleType("AlgorithmImports"); m.QCAlgorithm = QC; m.Resolution = Any(); m.OrderEvent = Any; sys.modules["AlgorithmImports"] = m
ns = {}; exec(open(f"{HERE}/../../quantconnect/spmo_vs_s12_qc.py").read(), ns); A = ns["SpmoVsS12"]
class RF:
    def get_interest_rate(s, d): return .04
A.risk_free_interest_rate_model = RF(); a = A(); a.time = pd.Timestamp("2024-01-02"); a.initialize()
B = ns["Book"]; a.books = [B("S12 day 1", "s12", 1, True, False, "2024-01-01"), B("S12 day 15", "s12", 15, True, False, "2024-01-01"), B("S12 no filter", "s12", 1, False, False, "2024-01-01")]
C = types.SimpleNamespace; a.etf_members([C(symbol=Sym(t), weight=1) for t in W.columns if t not in ("SPY", "SPMO")])
for d in W.index[W.index >= "2024-01-02"]:
    a.time = d.normalize() + pd.Timedelta(hours=10); a.daily()
a.time = W.index[-1].normalize() + pd.Timedelta(days=1); c = a.panel(); a.advance(c)
def seg(s, x, y): s = s.loc[:y]; return (s.iloc[-1] / s.loc[:x].iloc[-1] - 1) * 100
S = {b.name: pd.Series([n[1] for n in b.nav], pd.DatetimeIndex([n[0] for n in b.nav]).normalize()) for b in a.books}; S["SPMO"] = W.SPMO.set_axis(W.index.normalize()); S["SPY"] = W.SPY.set_axis(W.index.normalize())
print(pd.DataFrame({k: {"2025": seg(s, "2024-12-31", "2025-12-31"), "2026 to 25 Sep": seg(s, "2025-12-31", "2026-09-25"), "25 Sep to now": seg(s, "2026-09-25", "2026-12-31"), "2026": seg(s, "2025-12-31", "2026-12-31"), "drop from 2026 high": ((s.loc["2026"] / s.loc["2026"].cummax()) - 1).min() * 100} for k, s in S.items()}).round(1).T.to_string())
for b in a.books: print(b.name, "cash share %.2f" % (b.cash / b.value()), {s: round(p[0] / b.value(), 3) for s, p in b.pos.items()})
print("\nDrop check through 25 Sep:", {k: round(((s.loc[:"2026-09-25"] / s.loc[:"2026-09-25"].cummax()) - 1).loc["2026"].min() * 100, 1) for k, s in S.items()}, "peak", S["S12 day 1"].idxmax().date(), "trough", ((S["S12 day 1"] / S["S12 day 1"].cummax()).loc["2026"]).idxmin().date())
P = W.set_axis(W.index.normalize()); r = P.loc["2026-09-24"]; last = P.ffill().iloc[-1]; q = P.loc[:"2026-09-30"]
sc = sum(q.iloc[-1] / q.iloc[-1 - k] - 1 for k in (21, 63, 126, 252)) / 4; top = sc[mem_ := [x for x in P.columns if x not in ("SPY", "SPMO")]].nlargest(15).index
print("top 15 on 30 Sep and their return since:", ((last[top] / q.iloc[-1][top] - 1) * 100).round(0).to_dict(), "average %.1f" % ((last[top] / q.iloc[-1][top] - 1).mean() * 100))
