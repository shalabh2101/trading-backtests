"""Candidate 1 follow-up (Sam, 2026-12-25): trailing stop on the UPRO part. Usage: python3 c1_trailing_stop.py DATA_DIR
Grid fixed before running: 2, 3, 5, 7, 10, 15% below UPRO's highest price since entry, resting order, gaps fill at the open.
After a stop: 'wait' = no new buy until the old signal has ended; 'rebuy' = buy again at the next weak close.
High/low order inside a day is unknown: 'kind' trails yesterday's peak, 'harsh' assumes the day's high came before its low."""
from c1_ibs_tilt import *

pc = spy.close.shift(1)
O, H, L = ((1 + 3 * (spy[k] / pc - 1)) for k in ("open", "high", "low"))          # UPRO price / its previous close
upc = up.close.shift(1)
for s, k in ((O, "open"), (H, "high"), (L, "low")): s.loc[m] = (up[k] / upc).loc[m]
O, H, L = (x.fillna(1.0).values for x in (O, H, L)); C = 1 + A["UPRO"][0]

def sim(stop=None, again="wait", harsh=False, fill="close", i0=0, i1=None, tax=True):
    i1 = N - 1 if i1 is None else i1; X = ("CORE", "X")
    ac = Acct(X, {"CORE": .0005, "X": .001}, tax); ac.to("CORE", .8, DAYS[i0])
    held = blocked = want = False; peak = 1.0; eq = [1.0]; nst = 0; pnl = []; ent = 0.0
    def buy(px):
        nonlocal held, peak, ent
        d = min(.2 * ac.value(), ac.cash); ac.to("X", d * .999, DAYS[i]); held, peak, ent = True, px, ac.nav["X"]
    def sell():
        nonlocal held
        ac.to("X", 0.0, DAYS[i]); held = False; pnl.append(ac.nav["X"] / ent - 1 - .002)
    for i in range(i0 + 1, i1 + 1):
        ac.accrue(RF[i]); ac.nav["CORE"] *= 1 + A["SPY"][0][i]; base = ac.nav["X"]; px0 = 1.0
        peak = peak * 1.0                                    # peak is kept relative to yesterday's close
        if fill == "open":
            if held and not want: ac.nav["X"] = base * O[i]; sell()
            elif want and not held and not blocked: ac.nav["X"] = base * O[i]; buy(O[i]); px0 = O[i]
        if held and stop:
            fresh = fill == "open" and px0 != 1.0
            lvl = (max(peak, H[i]) if harsh else peak) * (1 - stop)
            if L[i] <= lvl:
                f = lvl if fresh else min(lvl, O[i])
                ac.nav["X"] = base * max(f, L[i]); sell(); nst += 1; blocked = again == "wait"
        peak = max(peak, H[i]) / C[i]
        ac.nav["X"] = base * C[i]
        if ibs[i] > .8: want = blocked = False
        elif ibs[i] < .2: want = True
        if fill == "close":
            if held and not want: sell()
            elif not held and not blocked and (ibs[i] < .2): buy(1.0)
        elif again == "rebuy" and not held and want: want = ibs[i] < .2
        if i < i1 and YR[i + 1] != YR[i]:
            ac.year_end(); ac.to("CORE", .8 * ac.value(), DAYS[i])
        eq.append(ac.value())
    e = pd.Series(eq, index=idx[i0:i1 + 1]); y = (idx[i1] - idx[i0]).days / 365.25
    return e, ac.liquidate(DAYS[i1]) ** (1 / y) - 1, nst, np.array(pnl)

if __name__ == "__main__":
    t0 = int(np.searchsorted(idx, pd.Timestamp("2010-01-04")))
    for lab, i0 in (("1993-2026", 0), ("2010-2026", t0)):
        b, bt, _ = run(1., 0., "SPY", np.zeros(N), i0=i0, tax=False)[0], run(1., 0., "SPY", np.zeros(N), i0=i0)[1], 0
        s = stats(b); print(f"== {lab}  SPY pre {s['cagr']*100:.2f} afterTax {bt*100:.2f} DD {s['dd']*100:.1f}")
        for fl in ("close", "open"):
            for ag in ("wait", "rebuy"):
                for st in (None, .02, .03, .05, .07, .10, .15):
                    if st is None and ag == "rebuy": continue
                    for hs in ((False,) if st is None else (False, True)):
                        e, _, n, p = sim(st, ag, hs, fl, i0, tax=False); at = sim(st, ag, hs, fl, i0)[1]; s = stats(e)
                        print(f"{fl:5s} {ag:5s} stop {st or 0:.2f} {'harsh' if hs else 'kind ':5s} pre {s['cagr']*100:5.2f} afterTax {at*100:5.2f} DD {s['dd']*100:6.1f} trades {len(p):4d} stopped {n/len(p)*100:3.0f}% avg {p.mean()*100:5.2f}% win {np.mean(p>0)*100:3.0f}% worst {p.min()*100:6.1f}%", flush=True)
