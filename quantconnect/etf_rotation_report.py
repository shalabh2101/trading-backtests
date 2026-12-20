"""Report sections for the ETF rotation test (see etf_rotation_lib.py). Each section emits compact text lines."""
import numpy as np
import pandas as pd
from etf_rotation_lib import *

LOOKS = [(3, 6, 12), (1, 3, 6, 12), (6, 12), (12,), (3,)]
NS = [2, 3, 4, 5]
BS = [None, 4, 5, 6]
FILTS = ["cash12", "none", "cash6", "zero12"]


def f(x, d=1):
    return "nan" if x is None or not np.isfinite(x) else f"{100 * x:.{d}f}"


class Ctx:
    def __init__(self, mk):
        self.mk = mk
        sig_i, exe_i = mk.schedule("last")
        # first signal month-end with 12 months of history for the 9 original sectors
        k0 = next(k for k in range(len(sig_i)) if momentum_table(mk, sig_i, SECT9, (3, 6, 12), k))
        self.start = mk.days[sig_i[k0]]
        self.cash = pd.Series(mk.c[CASH].values, index=mk.days)
        self.cache = {}

    def sleeve(self, **kw):
        key = tuple(sorted((k, str(v)) for k, v in kw.items()))
        if key not in self.cache:
            self.cache[key] = run_sleeve(self.mk, start=self.start, **kw)
        return self.cache[key]

    def m(self, nav, **kw):
        return metrics(nav, self.cash, **kw)


def line(name, M, extra=""):
    return (f"{name}: CAGR {f(M['cagr'])} vol {f(M['vol'])} MDD {f(M['mdd'])} (m-end {f(M['mdd_m'])}) "
            f"MAR {M['mar']:.2f} (m {M['mar_m']:.2f}) Sh {M['sharpe']:.2f} So {M['sortino']:.2f} DDmo {M['ddmonths']}{extra}")


def signal_check(cx, emit):
    mk = cx.mk
    sig_i, _ = mk.schedule("last")
    for want in ["2026-06", "2026-07", "2026-08"]:
        ks = [k for k in range(len(sig_i)) if str(mk.days[sig_i[k]])[:7] == want]
        if not ks:
            emit(f"CHECK {want}: no data"); continue
        k = ks[0]
        tab = momentum_table(mk, sig_i, SECT11, (3, 6, 12), k)
        tgt, nc, order, ok = select(tab, [], 3, 4, "cash12", mk, sig_i, k)
        rows = " ".join(f"{t}:{f(tab[t][0])}/{f(tab[t][1][12])}{'' if ok[t] else 'F'}" for t in order)
        emit(f"CHECK {mk.days[sig_i[k]].date()} cash12 {f(cash_ret(mk, sig_i, k, 12), 2)} target {tgt}+{nc}cash | {rows}")


def benchmarks(cx):
    mk = cx.mk
    sig_i, exe_i = mk.schedule("last")
    e0 = mk.di[cx.start] + 1
    b = {}
    b["sleeve"] = cx.sleeve().nav
    b["ew11"] = cx.sleeve(mode="ew").nav
    b["ew9"] = cx.sleeve(mode="ew", universe=SECT9).nav
    b["spy"] = bh_nav(mk, "SPY", e0)
    b["nofilter"] = cx.sleeve(filt="none").nav
    b["nobuffer"] = cx.sleeve(B=3).nav
    b["6040"] = mix_nav(mk, {"SPY": 0.6, "AGG": 0.4}, "last", cx.start)
    return b


def section_main(cx, emit):
    mk = cx.mk
    emit(f"START signal {cx.start.date()} END {mk.days[-1].date()}")
    signal_check(cx, emit)
    b = benchmarks(cx)
    M = {k: cx.m(v) for k, v in b.items()}
    for k in ["sleeve", "ew11", "ew9", "spy", "nofilter", "nobuffer", "6040"]:
        emit(line(k, M[k]))
    base = cx.sleeve()
    yrs = (base.nav.index[-1] - base.nav.index[0]).days / 365.25
    emit(f"sleeve trades/yr {base.trades / yrs:.1f} turnover/yr {100 * base.turnover / yrs:.0f}% cash-slot share {f(base.cash_frac)}")
    # halves
    s0, s1 = base.nav.index[0], base.nav.index[-1]
    mid = s0 + (s1 - s0) / 2
    half = {}
    for nm, kw in (("H1", dict(end=mid)), ("H2", dict(start=mid))):
        a, e = cx.m(b["sleeve"], **kw), cx.m(b["ew11"], **kw)
        sp = cx.m(b["spy"], **kw)
        half[nm] = (a["mar"], e["mar"])
        emit(f"{nm} sleeve CAGR {f(a['cagr'])} MDD {f(a['mdd'])} MAR {a['mar']:.2f} | EW CAGR {f(e['cagr'])} MDD {f(e['mdd'])} MAR {e['mar']:.2f} | SPY {f(sp['cagr'])} {f(sp['mdd'])} {sp['mar']:.2f}")
    # costs
    cst = {}
    for c in (0.0, 0.0025):
        a = cx.m(cx.sleeve(cost=c).nav); e = cx.m(cx.sleeve(mode="ew", cost=c).nav)
        cst[c] = (a["mar"], e["mar"])
        emit(f"cost {c * 100:.2f}%: sleeve CAGR {f(a['cagr'])} MAR {a['mar']:.2f} | EW CAGR {f(e['cagr'])} MAR {e['mar']:.2f}")
    a = cx.m(cx.sleeve(drift=True).nav)
    emit(line("drift", a))
    a = cx.m(cx.sleeve(universe=SECT9).nav)
    emit(line("sleeve9", a) + f" vs EW9 MAR {M['ew9']['mar']:.2f}")
    # random-3
    rng = np.random.default_rng(12345)
    mars, cagrs = [], []
    for i in range(1000):
        r = run_sleeve(mk, start=cx.start, mode="random", rng=rng, B=3)
        mm = cx.m(r.nav)
        mars.append(mm["mar"]); cagrs.append(mm["cagr"])
    mars = np.array(mars); cagrs = np.array(cagrs)
    p95 = np.percentile(mars, 95)
    pct = (mars < M["sleeve"]["mar"]).mean()
    emit(f"random3 (passers only, n=1000): MAR p5 {np.percentile(mars, 5):.2f} p50 {np.median(mars):.2f} p95 {p95:.2f}; "
         f"CAGR p50 {f(np.median(cagrs))} p95 {f(np.percentile(cagrs, 95))}; sleeve MAR percentile {100 * pct:.1f}")
    # after tax (crude)
    at = after_tax_cagr(b["sleeve"], 0.35)
    ats = bh_after_tax_cagr(b["spy"])
    ate = after_tax_cagr(b["ew11"], 0.35)
    emit(f"after-tax (crude): sleeve {f(at)} (all short-term 35%) | SPY {f(ats)} (21.4% at end, div drag) | EW11 monthly-rebal {f(ate)} (upper-bound tax)")
    # grid
    g = grid(cx)
    ew_mar = M["ew11"]["mar"]
    fac = [r for r in g if r[0] == "F"]
    oat = [r for r in g if r[0] == "O"]
    share_fac = np.mean([r[-2] > r[-1] for r in fac])
    share_all = np.mean([r[-2] > r[-1] for r in g])
    share_spy = np.mean([r[-2] > M["spy"]["mar"] for r in fac])
    emit(f"grid: {len(fac)} factorial cells beat EW MAR {100 * share_fac:.0f}%, beat SPY MAR {100 * share_spy:.0f}%; "
         f"with {len(oat)} one-at-a-time cells {100 * share_all:.0f}%; factorial MAR p10/50/90 "
         f"{np.percentile([r[-2] for r in fac], 10):.2f}/{np.median([r[-2] for r in fac]):.2f}/{np.percentile([r[-2] for r in fac], 90):.2f}")
    # bars
    S, E, P = M["sleeve"], M["ew11"], M["spy"]
    bars = {}
    bars[1] = S["mar"] > E["mar"] and half["H1"][0] > half["H1"][1] and half["H2"][0] > half["H2"][1]
    bars[2] = abs(S["mdd"]) <= 0.75 * abs(P["mdd"])
    bars[3] = S["cagr"] >= E["cagr"] - 0.01
    bars[4] = S["mar"] > p95
    bars[5] = share_all >= 0.75
    bars[7] = cst[0.0025][0] > cst[0.0025][1]
    emit("BARS " + " ".join(f"#{k}:{'PASS' if v else 'FAIL'}" for k, v in sorted(bars.items())) + " (#6 in PORT)")
    cx.bars = bars


def grid(cx):
    if hasattr(cx, "_grid"):
        return cx._grid
    mk = cx.mk
    ewm = cx.m(cx.sleeve(mode="ew").nav)
    rows = []
    for L in LOOKS:
        for N in NS:
            seen = set()
            for B in BS:
                Bv = N if B is None else max(B, N)
                if Bv in seen:
                    continue
                seen.add(Bv)
                for fl in FILTS:
                    r = run_sleeve(mk, start=cx.start, lookbacks=L, N=N, B=Bv, filt=fl)
                    mm = cx.m(r.nav)
                    rows.append(("F", "-".join(map(str, L)), N, Bv, fl, mm["cagr"], mm["mdd"], mm["mar"], ewm["mar"]))
    for sc in ("first", "mid"):
        a = cx.m(cx.sleeve(sched=sc).nav); e = cx.m(cx.sleeve(mode="ew", sched=sc).nav)
        rows.append(("O", "sched-" + sc, 3, 4, "cash12", a["cagr"], a["mdd"], a["mar"], e["mar"]))
    for c in (0.0, 0.0025):
        a = cx.m(cx.sleeve(cost=c).nav); e = cx.m(cx.sleeve(mode="ew", cost=c).nav)
        rows.append(("O", f"cost-{c}", 3, 4, "cash12", a["cagr"], a["mdd"], a["mar"], e["mar"]))
    a = cx.m(cx.sleeve(universe=SECT9).nav); e = cx.m(cx.sleeve(mode="ew", universe=SECT9).nav)
    rows.append(("O", "univ9", 3, 4, "cash12", a["cagr"], a["mdd"], a["mar"], e["mar"]))
    a = cx.m(cx.sleeve(drift=True).nav)
    rows.append(("O", "drift", 3, 4, "cash12", a["cagr"], a["mdd"], a["mar"], ewm["mar"]))
    cx._grid = rows
    return rows


def section_grid(cx, emit):
    emit("GRID type,look,N,B,filter,CAGR,MDD,MAR,EW_MAR")
    for r in grid(cx):
        emit(f"{r[0]},{r[1]},{r[2]},{r[3]},{r[4]},{f(r[5])},{f(r[6])},{r[7]:.2f},{r[8]:.2f}")


def section_detail(cx, emit):
    mk = cx.mk
    b = benchmarks(cx)
    M = {k: cx.m(v) for k, v in b.items()}
    emit("YEAR sleeve,ew11,spy,6040")
    ys = M["sleeve"]["years"].index
    for y in ys:
        emit(f"{y},{f(M['sleeve']['years'].get(y))},{f(M['ew11']['years'].get(y))},{f(M['spy']['years'].get(y))},{f(M['6040']['years'].get(y))}")
    base = cx.sleeve(keep_log=True)
    # worst months with holdings (holding = target set at the exec before that month)
    mr = M["sleeve"]["monthly"]
    worst = mr.nsmallest(5)
    logs = base.log
    for d, r in worst.items():
        held = [l for l in logs if l[0] <= d]
        h = held[-1] if held else None
        emit(f"WORST {d.date()} {f(r)} SPY {f(M['spy']['monthly'].get(d))} held {h[1] if h else '?'}+{h[2] if h else 0}cash")
    tot = sum(base.holdcount.values())
    n_m = len(logs)
    emit("HELD% (share of months each sector held): " + " ".join(f"{t}:{100 * v / n_m:.0f}" for t, v in sorted(base.holdcount.items(), key=lambda x: -x[1])))
    # contribution check: rerun without XLK / without XLE in the universe
    for drop in ("XLK", "XLE"):
        a = cx.m(cx.sleeve(universe=[t for t in SECT11 if t != drop]).nav)
        emit(f"without {drop}: CAGR {f(a['cagr'])} MDD {f(a['mdd'])} MAR {a['mar']:.2f}")
    # rolling 36m
    me = {k: v.resample("ME").last() for k, v in b.items()}
    def roll(x):
        return (x / x.shift(36)) ** (1 / 3) - 1
    rs, re_, rp = roll(me["sleeve"]), roll(me["ew11"]), roll(me["spy"])
    dE = (rs - re_).dropna(); dS = (rs - rp).dropna()
    emit(f"ROLL36 vs EW: won {100 * (dE > 0).mean():.0f}% of {len(dE)} windows, median diff {f(dE.median())}; "
         f"vs SPY: won {100 * (dS > 0).mean():.0f}%, median {f(dS.median())}; since 2013 vs SPY won {100 * (dS[dS.index >= '2013-01-01'] > 0).mean():.0f}%")
    # without best 3 years (excess vs EW and vs SPY)
    ys_ = M["sleeve"]["years"]
    exE = (ys_ - M["ew11"]["years"]).dropna(); exS = (ys_ - M["spy"]["years"]).dropna()
    emit(f"yearly excess vs EW mean {f(exE.mean())} (t {exE.mean() / exE.std() * np.sqrt(len(exE)):.2f}), without best 3 {f(exE.sort_values().iloc[:-3].mean())}; "
         f"vs SPY mean {f(exS.mean())} (t {exS.mean() / exS.std() * np.sqrt(len(exS)):.2f}), without best 3 {f(exS.sort_values().iloc[:-3].mean())}")
    # start-date spread
    out = []
    for y in range(2001, 2016):
        st = pd.Timestamp(f"{y - 1}-12-15")
        r = run_sleeve(mk, start=st)
        e = run_sleeve(mk, start=st, mode="ew")
        a, ee = cx.m(r.nav), cx.m(e.nav)
        sp = cx.m(bh_nav(mk, "SPY", mk.di[r.nav.index[0]]))
        out.append((y, a["cagr"], a["mar"], ee["mar"], sp["cagr"], sp["mar"]))
    cg = [o[1] for o in out]
    emit(f"STARTS 2001-2015: sleeve CAGR min {f(min(cg))} max {f(max(cg))} spread {f(max(cg) - min(cg))}; MAR>EW in {sum(o[2] > o[3] for o in out)}/15; MAR>SPY in {sum(o[2] > o[5] for o in out)}/15")
    emit("START y,CAGR,MAR,EW_MAR,SPY_CAGR,SPY_MAR " + " ".join(f"{o[0]},{f(o[1])},{o[2]:.2f},{o[3]:.2f},{f(o[4])},{o[5]:.2f}" for o in out))
    # BIL-era start (2007-06+)
    st = pd.Timestamp("2007-06-15")
    a = cx.m(run_sleeve(mk, start=st).nav); e = cx.m(run_sleeve(mk, start=st, mode="ew").nav)
    sp = cx.m(bh_nav(mk, "SPY", mk.di[run_sleeve(mk, start=st).nav.index[0]]))
    emit(f"FROM 2007-07 (real BIL): sleeve CAGR {f(a['cagr'])} MDD {f(a['mdd'])} MAR {a['mar']:.2f} | EW {f(e['cagr'])} {f(e['mdd'])} {e['mar']:.2f} | SPY {f(sp['cagr'])} {f(sp['mdd'])} {sp['mar']:.2f}")


def section_port(cx, emit):
    mk = cx.mk
    st = pd.Timestamp("2004-12-15")   # GLD from Nov 2004: first portfolio month Jan 2005
    sl = cx.sleeve().nav
    ew = cx.sleeve(mode="ew").nav
    res = {}
    variants = [("base", dict()), ("daily-check", dict(check="day")), ("refill-at-rebal", dict(refill="rebal")),
                ("rebal-quarterly", dict(rebal="quarterly")), ("rebal-never", dict(rebal="never")),
                ("daily+rebal-refill", dict(check="day", refill="rebal"))]
    for nm, kw in variants:
        nav, tl, cp = run_portfolio(mk, sl, st, **kw)
        res[nm] = nav
        M = cx.m(nav)
        emit(line("PORT " + nm, M, f" tranches {len(tl)}"))
        if nm in ("base", "daily-check"):
            emit(f"  tranches {nm}: {tl}")
    nav, _, _ = run_portfolio(mk, ew, st)
    res["static"] = nav
    emit(line("PORT static-sleeve(EW)", cx.m(nav)))
    nav, _, _ = run_portfolio(mk, sl, st, wts=(0.25, 0.15, 0.0, 0.60))
    emit(line("PORT no-war-chest(60% sleeve)", cx.m(nav)))
    e0 = res["base"].index[0]
    b6040 = mix_nav(mk, {"SPY": 0.6, "AGG": 0.4}, "last", st)
    spy = bh_nav(mk, "SPY", mk.di[e0])
    for nm, nav in (("60/40", b6040), ("SPY", spy)):
        emit(line("BENCH " + nm, cx.m(nav)))
    Mb, M64, Ms = cx.m(res["base"]), cx.m(b6040), cx.m(res["static"])
    bar6 = Mb["mar"] > M64["mar"] and Mb["mar"] > Ms["mar"]
    emit(f"BAR #6: {'PASS' if bar6 else 'FAIL'} (port MAR {Mb['mar']:.2f} vs 60/40 {M64['mar']:.2f}, static {Ms['mar']:.2f})")
    emit("PORT YEAR base,static,6040,spy")
    for y in Mb["years"].index:
        emit(f"{y},{f(Mb['years'].get(y))},{f(Ms['years'].get(y))},{f(M64['years'].get(y))},{f(cx.m(spy)['years'].get(y))}")
    slp = sl[sl.index >= e0]
    drag = metrics(slp, cx.cash)["cagr"] - after_tax_cagr(slp, 0.35)
    emit(f"after-tax (crude): sleeve tax drag {f(drag)} pts/yr since 2005 -> port pre-tax {f(Mb['cagr'])} minus ~{f(0.4 * drag)} | SPY after tax {f(bh_after_tax_cagr(spy))}")


def section_curves(cx, emit):
    mk = cx.mk
    b = benchmarks(cx)
    st = pd.Timestamp("2004-12-15")
    p, _, _ = run_portfolio(mk, b["sleeve"], st)
    ps, _, _ = run_portfolio(mk, b["ew11"], st)
    ser = {"sleeve": b["sleeve"], "ew11": b["ew11"], "spy": b["spy"], "6040": b["6040"], "port": p, "portstatic": ps,
           "6040p": mix_nav(mk, {"SPY": 0.6, "AGG": 0.4}, "last", st), "spyp": bh_nav(mk, "SPY", mk.di[p.index[0]])}
    for k, v in ser.items():
        me = v.resample("ME").last()
        me = me / me.iloc[0]
        emit(f"CURVE {k} {me.index[0].strftime('%Y-%m')} " + ",".join(f"{x:.3f}" for x in me.values))


def section_extra(cx, emit):
    """Simple alternatives the handoff did not list (reported, not used in any pass bar)."""
    mk = cx.mk
    b = benchmarks(cx)
    alts = {"SPY 12m>cash else cash": cx.sleeve(universe=["SPY"], N=1, B=1).nav,
            "EW11 + filter (all passers)": cx.sleeve(mode="ewf").nav,
            "sleeve": b["sleeve"], "ew11": b["ew11"], "spy": b["spy"]}
    for k, v in alts.items():
        M = cx.m(v)
        s0, s1 = v.index[0], v.index[-1]
        mid = s0 + (s1 - s0) / 2
        h1, h2 = cx.m(v, end=mid), cx.m(v, start=mid)
        p09 = cx.m(v, start=pd.Timestamp("2009-03-01"))
        emit(line(k, M) + f" | H1 MAR {h1['mar']:.2f} H2 MAR {h2['mar']:.2f} | from Mar-2009 CAGR {f(p09['cagr'])} MDD {f(p09['mdd'])} | after-tax {f(after_tax_cagr(v) if k != 'spy' else bh_after_tax_cagr(v))}")
        emit("  years " + " ".join(f"{y}:{f(x, 0)}" for y, x in M["years"].items()))
    # where the sleeve's max drawdown happened
    s = b["sleeve"]; dd = s / s.cummax() - 1; t = dd.idxmin(); pk = s[:t].idxmax()
    emit(f"sleeve MDD {f(dd.min())} peak {pk.date()} trough {t.date()}")
    for nm in ("ew11", "spy"):
        s = b[nm]; dd = s / s.cummax() - 1; t = dd.idxmin(); pk = s[:t].idxmax()
        emit(f"{nm} MDD {f(dd.min())} peak {pk.date()} trough {t.date()}")
    base = cx.sleeve(keep_log=True)
    emit("2020 holdings: " + " ".join(f"{l[0].date()}:{'/'.join(l[1])}+{l[2]}c" for l in base.log if l[0].year == 2020 or (l[0].year == 2019 and l[0].month == 12)))
    emit("2008 holdings: " + " ".join(f"{l[0].date()}:{'/'.join(l[1])}+{l[2]}c" for l in base.log if l[0].year == 2008))


SECTIONS = {"EXTRA": section_extra, "MAIN": section_main, "GRID": section_grid, "DETAIL": section_detail, "PORT": section_port,
            "CURVES": section_curves}
