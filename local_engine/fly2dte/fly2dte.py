"""Queue item 8 - Kirubakaran 2DTE ATM straddle, wrapped as SPY iron butterfly. Wed open -> Fri close expiry.
100% stop per leg (side closed when short leg value >= 2x entry). Daily bars + BS from VIX (proxy)."""
import math, numpy as np, pandas as pd
from cpr import load, bs, ivK, rate, FOMC
d = load('SPY', 1.0)
def leg(S, K, Kw, T, atm, call, r, q, slope):   # short K, long wing Kw
    return bs(S, K, T, ivK(atm, S, K, slope), r, q, call) - bs(S, Kw, T, ivK(atm, S, Kw, slope), r, q, call)
def run(volmult=0.85, slope=8.0, wing=0.02, slip=0.02, stop=2.0, intraday=False, fomc=False, start='2018-01-01'):
    q = 0.013; out = []
    for wk, g in d.groupby('wk'):
        g = g.set_index(g.date.dt.dayofweek)
        if not all(k in g.index for k in (2, 3, 4)) or g.date.iloc[0] < pd.Timestamp(start): continue
        if fomc and any(x.date() in FOMC for x in g.date): continue
        W, Th, F = g.loc[2], g.loc[3], g.loc[4]; S0 = W.o; r = rate(W.date)
        K = round(S0); w = max(1, round(wing*S0)); atm0 = W.iv*volmult   # entry IV from prior close VIX approx
        atm0 = d.iv.shift(1)[d.date == W.date].iloc[0]*volmult
        sides = {}
        for call in (False, True):
            Kw = K + w if call else K - w
            T0 = (2 + 6.5/24)/365
            sh = bs(S0, K, T0, ivK(atm0, S0, K, slope), r, q, call)
            sides[call] = dict(Kw=Kw, short0=sh, credit=leg(S0, K, Kw, T0, atm0, call, r, q, slope) - 2*slip, open=True, pnl=0.0)
        checks = [(W, 2/365), (Th, 1/365)]
        for bar, T in checks:
            for call, sd in sides.items():
                if not sd['open']: continue
                pts = ([bar.h] if call else [bar.l]) if intraday else []
                pts.append(bar.c)
                for Sx in pts:
                    shv = bs(Sx, K, T, ivK(bar.iv*volmult, Sx, K, slope), r, q, call)
                    if shv >= stop*sd['short0']:
                        v = min(leg(Sx, K, sd['Kw'], T, bar.iv*volmult, call, r, q, slope) + 2*slip, w)
                        sd['pnl'] = sd['credit'] - v; sd['open'] = False; break
        for call, sd in sides.items():          # Friday: pessimistic intraday stop, else settle at close
            if not sd['open']: continue
            if intraday:
                Sx = F.h if call else F.l; intr = max(0, (Sx-K) if call else (K-Sx)); shv = intr + 0.0
                if shv >= stop*sd['short0'] and shv > 0:
                    v = min(min(intr, w) + 2*slip, w); sd['pnl'] = sd['credit'] - v; sd['open'] = False; continue
            Sx = F.c; v = min(max(0, (Sx-K) if call else (K-Sx)), w); sd['pnl'] = sd['credit'] - v
        cr = sum(s['credit'] for s in sides.values()); risk = w - cr
        pnl = sum(s['pnl'] for s in sides.values())
        out.append(dict(date=W.date, S=S0, w=w, credit=cr*100, risk=risk*100, pnl=pnl*100, R=pnl/risk,
                        stops=sum(not s['open'] and s['pnl'] < s['credit'] - 1e-9 for s in sides.values())))
    return pd.DataFrame(out)
def st(t, lab):
    w = t[t.pnl > 0]; l = t[t.pnl <= 0]; eq = t.pnl.cumsum()
    return dict(label=lab, trades=len(t), win=round(100*len(w)/len(t), 1), be_win=round(100*-l.pnl.mean()/(w.pnl.mean()-l.pnl.mean()), 1),
                avg_win=round(w.pnl.mean()), avg_loss=round(l.pnl.mean()), exp=round(t.pnl.mean(), 1), ci=round(1.96*t.pnl.std()/math.sqrt(len(t)), 1),
                avgR=round(t.R.mean(), 3), total=round(t.pnl.sum()), worst=round(t.pnl.min()), maxdd=round((eq.cummax().clip(lower=0)-eq).max()),
                avg_credit=round(t.credit.mean()), avg_risk=round(t.risk.mean()))
if __name__ == '__main__':
    rows = []
    for lab, kw in [('base: 2% wings, vol .85xVIX, slip .02, close-only stops', {}),
                    ('pessimistic intraday stops', dict(intraday=True)), ('no stop (hold to expiry)', dict(stop=99)),
                    ('1% wings', dict(wing=0.01)), ('3% wings', dict(wing=0.03)),
                    ('vol 0.75xVIX', dict(volmult=0.75)), ('vol 1.0xVIX', dict(volmult=1.0)),
                    ('slip 0', dict(slip=0)), ('slip .05 (Saddam haircut)', dict(slip=0.05)), ('skip FOMC weeks', dict(fomc=True)),
                    ('2018-2022 only', dict()), ('best case: vol 1.0, slip 0, no stop', dict(volmult=1.0, slip=0, stop=99))]:
        t = run(**kw)
        if lab.startswith('2018-2022'): t = t[t.date < '2023-01-01']
        rows.append(st(t, lab))
        if lab.startswith('base'):
            base = t
    print(pd.DataFrame(rows).set_index('label').to_string())
    base['yr'] = base.date.dt.year; print('\nBase P&L by year $:', base.groupby('yr').pnl.sum().round().to_dict())
    from cpr_report import sim  # noqa (not used)
