"""Report sections for the money-flow test. Each returns compact text lines (QC free tier logs <= 10 KB)."""
import numpy as np
import pandas as pd
from money_flow_lib import *


def pc(x, d=1):
    return "nan" if x is None or not np.isfinite(x) else f"{100 * x:.{d}f}"


def variants(mk):
    """(name, kwargs for monthly_scores, sched) for every variant the plan asks for."""
    v = [("comp", {}, "last"), ("g1only", {"only": "g1"}, "last")]
    v += [(f"only_{g}", {"only": g}, "last") for g in SCORED if g != "g1"]
    v += [(f"drop_{g}", {"drop": g}, "last") for g in SCORED]
    v += [("comp_first", {}, "first"), ("comp_mid", {}, "mid")]
    return v


# ----------------------------------------------------------------------------- MAIN: gauges as a dashboard
def section_main(mk, emit):
    sig_i, _ = mk.schedule("last")
    sc = monthly_scores(mk)
    d = mk.days[sig_i]
    # availability
    av = []
    for g in ALLG:
        first = next((mk.days[i].strftime("%Y-%m") for i in sig_i if np.isfinite(gauges(mk, i)[0][g])), None)
        av.append(f"{g}:{first}")
    emit("AVAIL " + " ".join(av))
    m = np.isfinite(sc) & (d >= pd.Timestamp("2000-01-01"))
    vc = pd.Series(sc[m]).value_counts().sort_index()
    emit("SCORE_DIST " + " ".join(f"{int(k)}:{v}" for k, v in vc.items()) + f" (months {m.sum()})")
    for g in ALLG:
        fl = np.array([gauges(mk, i)[0][g] for i in sig_i])
        mm = np.isfinite(fl) & (d >= pd.Timestamp("2000-01-01"))
        emit(f"OFFRATE {g} {pc(np.mean(fl[mm]))}% of {mm.sum()} months")
    # forward returns by bucket
    ft = fwd_table(mk, sc)
    ft = ft[ft.date >= pd.Timestamp("2000-01-01")]
    emit("FWD by score: bucket n | SPY-cash next 3m mean | next 12m mean | next 12m worst dd mean | P(dd12<-15%)")
    for nm, lo, hi in (("0-1", 0, 1), ("2-4", 2, 4), ("5-7", 5, 7), ("0", 0, 0), ("1", 1, 1), ("2", 2, 2),
                       ("3", 3, 3), ("4", 4, 4), ("5", 5, 5), ("6+", 6, 7)):
        s = ft[(ft.score >= lo) & (ft.score <= hi)]
        if len(s) == 0:
            continue
        x12 = s.x12.dropna()
        se = x12.std() / np.sqrt(max(len(x12) / 12, 1)) if len(x12) > 1 else np.nan
        emit(f" {nm} n{len(s)} | {pc(s.x3.mean())} | {pc(x12.mean())} +-{pc(1.96 * se)} | {pc(s.dd12.mean())} | "
             f"{pc((s.dd12 < -0.15).mean(), 0)}%")
    emit("FWD by gauge (risk-off vs risk-on): next 12m SPY-cash mean, next 12m worst dd mean")
    for g in ALLG:
        fl = np.array([gauges(mk, i)[0][g] for i in sig_i])
        f2 = pd.Series(fl, index=d)
        t2 = ft.set_index("date")
        t2["f"] = f2.reindex(t2.index).values
        on, off = t2[t2.f == 0], t2[t2.f == 1]
        emit(f" {g} off n{len(off)} x12 {pc(off.x12.mean())} dd {pc(off.dd12.mean())} | on n{len(on)} "
             f"x12 {pc(on.x12.mean())} dd {pc(on.dd12.mean())}")
    # episodes
    for nm, a, b in (("GFC", "2007-06", "2009-09"), ("COVID", "2019-12", "2020-09"), ("2022", "2021-10", "2023-06"),
                     ("DOTCOM", "2000-01", "2003-06")):
        mm = (d >= pd.Timestamp(a)) & (d <= pd.Timestamp(b) + pd.offsets.MonthEnd(0))
        s = "".join("-" if not np.isfinite(x) else str(int(x)) for x in sc[mm])
        emit(f"EP {nm} {a}..{b}: {s}")
    # SPY peaks/troughs for orientation
    # last readings with raw values
    for i in sig_i[-4:]:
        f, r = gauges(mk, i)
        emit(f"NOW {mk.days[i].date()} score {score_of(f)} flags " + "".join(
            "-" if not np.isfinite(f[g]) else str(int(f[g])) for g in ALLG))
        emit("  raw " + " ".join(f"{k}={(round(v, 4) if isinstance(v, float) else v)}" for k, v in r.items()))


def section_hist(mk, emit):
    sig_i, _ = mk.schedule("last")
    out = []
    for i in sig_i:
        if mk.days[i] < pd.Timestamp("1999-12-01"):
            continue
        f, _ = gauges(mk, i)
        out.append(mk.days[i].strftime("%y%m") + "".join("-" if not np.isfinite(f[g]) else str(int(f[g])) for g in ALLG))
    emit("HIST yymm+g1..g8 " + " ".join(out))


# ----------------------------------------------------------------------------- SIP
def section_sip(mk, emit):
    base = run_sip(mk, monthly_scores(mk), lambda s: 1.0)
    emit(f"SIP default 2000-: contrib {base['contrib']:.0f} final_at {base['final_at']:.0f} irr_at {pc(base['irr_at'], 2)} "
         f"irr_pre {pc(base['irr_pre'], 2)} dd {pc(base['dd'])}")
    res = {}
    for name, kw, sched in variants(mk):
        sc = monthly_scores(mk, sched=sched, **kw)
        b = base if sched == "last" else run_sip(mk, sc, lambda s: 1.0, sched=sched)
        r = run_sip(mk, sc, sip_mult_rule(), sched=sched)
        res[name] = r
        emit(f" {name}: irr_at {pc(r['irr_at'], 2)} diff {100 * (r['irr_at'] - b['irr_at']):+.2f} final_at {r['final_at']:.0f} "
             f"({r['final_at'] - b['final_at']:+.0f}) dd {pc(r['dd'])} vs {pc(b['dd'])} slow {r['slow']} fast {r['fast']} buf {r['buf_end']:.0f}")
    sc = monthly_scores(mk)
    for lo in (0, 1, 2):
        for hi in (4, 5, 6):
            r = run_sip(mk, sc, sip_mult_rule(lo, hi))
            emit(f" cut {lo}/{hi}: diff {100 * (r['irr_at'] - base['irr_at']):+.2f} dd {pc(r['dd'])} final {r['final_at'] - base['final_at']:+.0f}")
    for a, b_ in (("2000-01-01", "2012-12-31"), ("2013-01-01", None)):
        bd = run_sip(mk, sc, lambda s: 1.0, start=a, end=b_)
        for nm, s2 in (("comp", sc), ("g1", monthly_scores(mk, only="g1"))):
            r = run_sip(mk, s2, sip_mult_rule(), start=a, end=b_)
            emit(f" half {a[:4]} {nm}: diff {100 * (r['irr_at'] - bd['irr_at']):+.2f} dd {pc(r['dd'])} vs {pc(bd['dd'])} final {r['final_at'] - bd['final_at']:+.0f}")
    # drop best 3 years (yearly TWR excess)
    r = res["comp"]
    ex = (r["yearly"] - base["yearly"]).dropna()
    emit(f" yearly excess mean {pc(ex.mean(), 2)} without best3 {pc(ex.sort_values().iloc[:-3].mean(), 2)} best3 {list(ex.sort_values().index[-3:])}")
    emit(" yearly comp-vs-default pts: " + " ".join(f"{y % 100:02d}:{100 * v:+.1f}" for y, v in ex.items()))
    # coin flip: permuted scores
    rng = np.random.default_rng(7)
    diffs = []
    fin = np.isfinite(sc)
    for _ in range(100):
        s2 = sc.copy()
        s2[fin] = rng.permutation(sc[fin])
        diffs.append(run_sip(mk, s2, sip_mult_rule())["irr_at"] - base["irr_at"])
    diffs = np.array(diffs)
    emit(f" coin (100 permutations): diff median {100 * np.median(diffs):+.2f} p90 {100 * np.percentile(diffs, 90):+.2f} "
         f"comp pct {100 * np.mean(diffs < res['comp']['irr_at'] - base['irr_at']):.0f}")


# ----------------------------------------------------------------------------- lump sum
def lump_line(t):
    dn = (t.sig - t.now) / 50000
    dd = (t.sig - t.dca) / 50000
    st = t[t.staged]
    dns = (st.sig - st.now) / 50000
    by = dn.groupby(t.date.dt.year).mean()
    nb3 = by.sort_values().iloc[:-3].mean() if len(by) > 3 else np.nan
    dca_vs_now = (t.dca - t.now) / 50000
    return (f"n{len(t)} staged {len(st)} | all: med {pc(dn.median())} mean {pc(dn.mean())} win {pc((dn > 0).mean(), 0)}% "
            f"| staged: med {pc(dns.median())} mean {pc(dns.mean())} win {pc((dns > 0).mean(), 0)}% worst {pc(dns.min())} best {pc(dns.max())} "
            f"| vs dca12 med {pc(dd.median())} | dca-vs-now med {pc(dca_vs_now.median())} win {pc((dca_vs_now > 0).mean(), 0)}% "
            f"| mean w/o best3 start-yrs {pc(nb3)}")


def section_lump(mk, emit):
    for H in (36, 60):
        emit(f"LUMP H={H}m (after-tax value diff as % of $50k; win = signal beats all-in-now)")
        sc = monthly_scores(mk)
        for name, kw, sched in variants(mk):
            s2 = sc if (sched == "last" and not kw) else monthly_scores(mk, sched=sched, **kw)
            t = lump_table(mk, s2, H, sched=sched)
            emit(f" {name}: " + lump_line(t))
        for cut in (1, 3):
            emit(f" cut{cut}: " + lump_line(lump_table(mk, sc, H, cut=cut)))
        t = lump_table(mk, sc, H)
        for a, b in (("2000", "2012"), ("2013", "2026")):
            tt = t[(t.date.dt.year >= int(a)) & (t.date.dt.year <= int(b))]
            emit(f" half {a}-{b}: " + lump_line(tt))
        if H == 36:
            st = t[t.staged]
            emit(" staged starts (yymm:diff%): " + " ".join(
                f"{r.date.strftime('%y%m')}:{100 * (r.sig - r.now) / 50000:+.0f}" for r in st.itertuples()))
            rng = np.random.default_rng(11)
            fin = np.isfinite(sc)
            meds = []
            for _ in range(100):
                s2 = sc.copy()
                s2[fin] = rng.permutation(sc[fin])
                tt = lump_table(mk, s2, H)
                meds.append(((tt.sig - tt.now) / 50000).mean())
            real = ((t.sig - t.now) / 50000).mean()
            emit(f" coin (100 perms) mean diff: median {pc(np.median(meds))} p90 {pc(np.percentile(meds, 90))} comp pct {100 * np.mean(np.array(meds) < real):.0f}")


# ----------------------------------------------------------------------------- LEAP gate
def gate_from(sc, cut=2):
    return [None if not np.isfinite(s) else bool(s <= cut) for s in sc]


def leap_line(nm, r, ref=None):
    s = f" {nm}: pre {pc(r['cagr_pre'])} at {pc(r['cagr_at'])} dd {pc(r['dd'])} sw {r['switches']} final_at {r['final_at']:.0f}"
    if ref is not None:
        s += f" | vs SPY at {100 * (r['cagr_at'] - ref['cagr_at']):+.2f}"
    return s


def section_leap(mk, emit):
    never = run_leap(mk, "never")
    always = run_leap(mk, None)
    emit("LEAP $74k sleeve, 2000-01..end, model-priced calls (VIX x 1.0, 1% half-spread)")
    emit(leap_line("never(SPY)", never))
    emit(leap_line("always", always, never))
    cal = run_leap(mk, None, start="2010-03-01")
    cals = run_leap(mk, "never", start="2010-03-01")
    emit(f" calib 2010-03..: always pre {pc(cal['cagr_pre'])} dd {pc(cal['dd'])} SPY pre {pc(cals['cagr_pre'])} (S11 real QC: 18.1 / 14.2, dd 39)")
    res = {}
    for name, kw, sched in variants(mk):
        sc = monthly_scores(mk, sched=sched, **kw)
        r = run_leap(mk, gate_from(sc), sched=sched)
        res[name] = r
        emit(leap_line(name, r, never) + f" | vs always {100 * (r['cagr_at'] - always['cagr_at']):+.2f}")
    sc = monthly_scores(mk)
    for cut in (1, 3):
        emit(leap_line(f"cut{cut}", run_leap(mk, gate_from(sc, cut)), never))
    g1 = monthly_scores(mk, only="g1")
    for a, b in (("2000-01-01", "2012-12-31"), ("2013-01-01", None)):
        n2 = run_leap(mk, "never", start=a, end=b)
        a2 = run_leap(mk, None, start=a, end=b)
        c2 = run_leap(mk, gate_from(sc), start=a, end=b)
        h2 = run_leap(mk, gate_from(g1), start=a, end=b)
        emit(f" half {a[:4]}: SPY at {pc(n2['cagr_at'])} dd {pc(n2['dd'])} | always at {pc(a2['cagr_at'])} dd {pc(a2['dd'])} | "
             f"comp at {pc(c2['cagr_at'])} dd {pc(c2['dd'])} | g1 at {pc(h2['cagr_at'])} dd {pc(h2['dd'])}")
    yc = pd.DataFrame({"spy": never["yearly"], "always": always["yearly"], "comp": res["comp"]["yearly"],
                       "g1": res["g1only"]["yearly"]})
    emit(" yearly % spy/always/comp/g1: " + " ".join(
        f"{y % 100:02d}:{100 * r.spy:.0f}/{100 * r.always:.0f}/{100 * r.comp:.0f}/{100 * r.g1:.0f}" for y, r in yc.iterrows()))
    for nm in ("comp", "g1only"):
        ex = (res[nm]["yearly"] - never["yearly"]).dropna()
        emit(f" {nm} yearly excess vs SPY mean {pc(ex.mean(), 2)} w/o best3 {pc(ex.sort_values().iloc[:-3].mean(), 2)} best3 {list(ex.sort_values().index[-3:])}")
    rng = np.random.default_rng(5)
    fin = np.isfinite(sc)
    outs = []
    for _ in range(40):
        s2 = sc.copy()
        s2[fin] = rng.permutation(sc[fin])
        outs.append(run_leap(mk, gate_from(s2))["cagr_at"])
    outs = np.array(outs)
    emit(f" coin (40 perms) at: median {pc(np.median(outs))} p90 {pc(np.percentile(outs, 90))} comp pct {100 * np.mean(outs < res['comp']['cagr_at']):.0f}")


SECTIONS = {"MAIN": section_main, "HIST": section_hist, "SIP": section_sip, "LUMP": section_lump, "LEAP": section_leap}


# ----------------------------------------------------------------------------- recheck (2026-12-20, after the fixed tests)
def section_sip2(mk, emit):
    """Post-hoc recheck, labelled as such: the opposite (contrarian) SIP rule, and the pre-tax (IRA) view."""
    sc = monthly_scores(mk)
    base = run_sip(mk, sc, lambda s: 1.0)
    emit(f"SIP2 default irr_at {pc(base['irr_at'], 2)} irr_pre {pc(base['irr_pre'], 2)}")
    def contra(lo, hi, fast=1.5, slow=0.5):
        def rule(s):
            if not np.isfinite(s):
                return 1.0
            if s >= hi:
                return fast
            if s <= lo:
                return slow
            return 1.0
        return rule
    for nm, rule in (("tested(slow when risk-off)", sip_mult_rule()),
                     ("contra 0-1:50% 5+:150%", contra(1, 5)), ("contra 0:75% 5+:150%", contra(0, 5, 1.5, 0.75)),
                     ("contra 0-1:75% 4+:150%", contra(1, 4, 1.5, 0.75)), ("contra 0-1:50% 5+:200%", contra(1, 5, 2.0, 0.5)),
                     ("contra 0-1:75% 6+:200%", contra(1, 6, 2.0, 0.75))):
        r = run_sip(mk, sc, rule)
        line = f" {nm}: at {100 * (r['irr_at'] - base['irr_at']):+.2f} pre {100 * (r['irr_pre'] - base['irr_pre']):+.2f} final {r['final_at'] - base['final_at']:+.0f} buf {r['buf_end']:.0f}"
        for a, b in (("2000-01-01", "2012-12-31"), ("2013-01-01", None)):
            bd = run_sip(mk, sc, lambda s: 1.0, start=a, end=b)
            rr = run_sip(mk, sc, rule, start=a, end=b)
            line += f" | {a[:4]} {100 * (rr['irr_at'] - bd['irr_at']):+.2f}"
        emit(line)
    g8 = monthly_scores(mk, only="g8")
    r = run_sip(mk, g8, contra(1, 5))
    emit(f" contra g8 alone: at {100 * (r['irr_at'] - base['irr_at']):+.2f}")
    # LEAP and lump pre-tax view
    nv, al = run_leap(mk, "never", tax=False), run_leap(mk, None, tax=False)
    cg = run_leap(mk, gate_from(sc), tax=False)
    emit(f" LEAP pre-tax (IRA): SPY {pc(nv['cagr_pre'])} always {pc(al['cagr_pre'])} comp {pc(cg['cagr_pre'])} dd {pc(nv['dd'])}/{pc(al['dd'])}/{pc(cg['dd'])}")


SECTIONS["SIP2"] = section_sip2
