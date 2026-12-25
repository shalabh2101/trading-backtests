"""Candidate 1 follow-up: how sure is the lead, and does it survive without 2020 or with later-only data?"""
from c1_ibs_tilt import *
if __name__ == "__main__":
    i0 = int(np.searchsorted(idx, pd.Timestamp("2010-01-04"))); base = run(1., 0., "SPY", np.zeros(N), tax=False)[0]
    fw = np.full(N, W.mean()); con = run(.8, .2, "UPRO", fw, tax=False)[0]
    for fl in ("close", "open"):
        e = run(.8, .2, "UPRO", W, fill=fl, tax=False)[0]
        for nm, b in (("SPY", base), ("constant", con)):
            for lab, sl in (("1993-2009", slice(None, "2009")), ("2010-2026", slice("2010", None)), ("2010-26 ex 2020", None), ("2013-19", slice("2013", "2019")), ("2021-26", slice("2021", None))):
                x = (np.log(e).diff() - np.log(b).diff()).dropna()
                x = x.loc["2010":][x.loc["2010":].index.year != 2020] if sl is None else x.loc[sl]
                m = x.groupby([x.index.year, x.index.month]).sum()
                print(f"fill={fl:5s} vs {nm:8s} {lab:16s} excess {m.mean()*1200:5.2f} pts/yr +/- {1.96*m.std()/len(m)**.5*1200:4.2f}")
    # after-tax final value on $74k, 2010-2026
    y = (idx[-1] - idx[i0]).days / 365.25
    for nm, a in (("SPY", run(1., 0., "SPY", np.zeros(N), i0=i0)[1]), ("80/20 same close", run(.8, .2, "UPRO", W, i0=i0)[1]), ("80/20 next open", run(.8, .2, "UPRO", W, fill="open", i0=i0)[1])):
        print(nm, f"$74k from 2010 -> ${74000*(1+a)**y:,.0f}")
    for c in (.0005, .001, .002, .003): print("UPRO cost per side", c, "2010 on after tax", round(run(.8, .2, "UPRO", W, i0=i0, cost3=c)[1]*100, 2), "next open", round(run(.8, .2, "UPRO", W, fill="open", i0=i0, cost3=c)[1]*100, 2))
    for e_ in (1e-9,):
        for dlo in (-.05, .05): print("signal noise: thresholds", .2+dlo, .8+dlo, round(run(.8, .2, "UPRO", signal(.2+dlo, .8+dlo), i0=i0)[1]*100, 2))
