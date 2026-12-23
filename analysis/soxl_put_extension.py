"""Extends results of quantconnect/soxl_put_wheel_qc.py from 2026-09-24 (last SOXL bar on QC) to 2026-12-21.

Daily closes; option mids from Black-Scholes with IVs backed out of real Robinhood daily closes of four contracts
(Oct30 70P, Nov13 55P, Dec04 20P, Dec11 57C); bid/ask = mid -/+10% (QC average spread in 2026 was 20% of mid).
Books start flat, as they were on 24 Sep in the QC run. Strikes: $5 grid while SOXL > 110, $1 below.
Then prints full-period CAGR and a rough after-tax CAGR (35% short-term on yearly gains, losses carried forward).
Usage: python3 soxl_put_extension.py SOXL.csv SPY.csv BIL.csv SOXX.csv   (date, close, adj_close columns)
"""
import csv, math, sys, datetime as dt
D = dt.date
load = lambda f, c: {D.fromisoformat(x['date']): float(x[c]) for x in csv.DictReader(open(f))}
S, SPY, BIL, SOXX = load(sys.argv[1], 'close'), load(sys.argv[2], 'adj_close'), load(sys.argv[3], 'adj_close'), load(sys.argv[4], 'adj_close')
N = lambda x: 0.5 * (1 + math.erf(x / 2 ** 0.5))
def bs(s, k, t, v, put, r=0.037):
    if t <= 0: return max(k - s, 0) if put else max(s - k, 0)
    d = (math.log(s / k) + (r + v * v / 2) * t) / (v * t ** 0.5); e = d - v * t ** 0.5
    c = s * N(d) - k * math.exp(-r * t) * N(e)
    return c - s + k * math.exp(-r * t) if put else c
def iv(s, k, t, p, put):
    a, b = 0.1, 5
    for _ in range(60):
        m = (a + b) / 2
        if bs(s, k, t, m, put) > p: b = m
        else: a = m
    return a
real = [(D(2026,9,28),D(2026,10,30),70,True,.89),(D(2026,10,14),D(2026,10,30),70,True,.90),(D(2026,10,16),D(2026,11,13),55,True,1.36),(D(2026,11,2),D(2026,11,13),55,True,3.10),
        (D(2026,11,24),D(2026,12,4),20,True,.83),(D(2026,11,10),D(2026,12,11),57,False,10.0),(D(2026,11,24),D(2026,12,11),57,False,.76)]
cal = [(d, iv(S[d], k, (e - d).days / 365, p, put), put) for d, e, k, put, p in real] + [(D(2026,12,21), 1.72, True), (D(2026,12,21), 1.39, False)]   # last two: live quotes, 22 Dec close
print('IVs', [(str(d), round(v, 2), 'P' if p else 'C') for d, v, p in cal])
def vol(d, put):
    c = sorted((x, v) for x, v, p in cal if p == put)
    if not put: c = [(x, v) for x, v in c]
    if d <= c[0][0]: return c[0][1]
    for (a, va), (b, vb) in zip(c, c[1:]):
        if d <= b: return va + (vb - va) * (d - a).days / (b - a).days
    return c[-1][1]
days = [d for d in sorted(S) if D(2026,9,24) <= d <= D(2026,12,21)]
sx = sorted(SOXX); ma = {d: sum(SOXX[x] for x in sx[i-49:i+1]) / 50 for i, d in enumerate(sx) if i >= 49}
def sma(D_, n):
    k = sorted(D_); return {d: sum(D_[x] for x in k[i-n+1:i+1]) / n for i, d in enumerate(k) if i >= n-1}
X200, P200 = sma(SOXX, 200), sma(SPY, 200)
VIX = load(sys.argv[5], 'close') if len(sys.argv) > 5 else {}
def good(f, d):                                                          # same filters as FILTERS in the QC file
    if f == 'none': return True
    a, b, c, v = SOXX[d] > X200[d], SPY[d] > P200[d], SOXX[d] > ma[d], VIX[d] < 20
    return {'SOXX>200': a, 'SPY>200': b, 'SOXX>50': c, 'VIX<20': v, 'SOXX>200+VIX<20': a and v, 'all4': a and b and c and v, 'CONTROL SOXX<200': not a}[f]
def run(frac=.5, tiers=3, red=True, take=.5, wheel=True, hedge=False, eq0=112700, show=False, lock=False, flt='none', log=None):
    cash = eq0; sh = 0; puts = {}; call = None; h = None; p0 = None; peak = eq0; dd = 0; low = eq0
    px = lambda d, p, put: bs(S[d], p[0], (p[1] - d).days / 365, vol(d, put), put)
    for i, d in enumerate(days[1:], 1):
        y = days[i-1]; s = S[d]
        cash += max(cash - (sum(p[0]*p[2]*100 for p in puts.values()) if lock else 0), 0) * (BIL[d] / BIL[y] - 1)
        for t in list(puts):                                            # expiry settled at the expiry close
            p = puts[t]
            if p[1] < d:
                x = max(p[0] - S[y], 0)
                if x and log is not None: log.append((p[0], round(100*(p[3] - x)/p[0])))
                if x and wheel: cash -= p[0]*p[2]*100; sh += p[2]*100
                else: cash -= x*p[2]*100
                if show: print(' ', d, 'expired', p[0], 'SOXL', S[y], 'ASSIGNED' if x else 'worthless')
                del puts[t]
        if call and call[1] < d:
            if S[y] > call[0]: cash += call[0]*sh; sh = 0
            call = None
        if h and h[1] < d: cash += max(h[0]-S[y], 0)*h[2]*100; h = None
        if take:
            for t in list(puts):
                a = px(d, puts[t], True) * 1.1
                if a <= take * puts[t][3]:
                    cash -= a*puts[t][2]*100
                    if show: print(' ', d, 'take', puts[t][0])
                    del puts[t]
        if h and not puts: cash += px(d, h, True)*.9*h[2]*100; h = None
        fr = [d + dt.timedelta(n) for n in range(21, 46) if (d + dt.timedelta(n)).weekday() == 4]
        e = min(fr, key=lambda z: abs((z - d).days - 30)); up = SOXX[d] > ma[d]; g = 5 if s > 110 else 1
        if sh and wheel and not up and not call:
            k = math.ceil(s / g) * g; m = bs(s, k, (e-d).days/365, vol(d, False), False)*.9
            cash += m*sh; call = (k, e, sh//100, m)
            if show: print(' ', d, 'sell call', k, round(m, 2))
        coll = sum(p[0]*p[2]*100 for p in puts.values())
        eq = lambda: cash + sh*s - sum(px(d, p, True)*p[2]*100 for p in puts.values()) - (px(d, call, False)*sh if call else 0) + (px(d, h, True)*h[2]*100 if h else 0)
        if (s < S[y] or not red) and good(flt, d):
            w = 1 if 1 not in puts else 2 if tiers == 3 and 2 not in puts and s <= .8*p0 else 3 if tiers == 3 and 3 not in puts and s <= .6*p0 else None
            if w:
                k = math.floor(frac*s/g)*g; b = bs(s, k, (e-d).days/365, vol(d, True), True)*.9
                q = int(min(eq()/tiers, cash-coll)/(k*100))
                if b >= .05 and q > 0:
                    cash += b*q*100; puts[w] = (k, e, q, b)
                    if w == 1: p0 = s
                    if show: print(' ', d, 'sell put tier', w, k, e, 'bid', round(b, 2), 'x', q, 'SOXL', s)
        if hedge and not h and len(puts) >= 2 and not up:
            k = math.floor(.75*s/g)*g; a = bs(s, k, (e-d).days/365, vol(d, True)*.9, True)*1.1
            q = int(min(sum(p[2] for p in puts.values()), max(cash-sum(p[0]*p[2]*100 for p in puts.values()), 0)/(a*100)))
            if q: cash -= a*q*100; h = (k, e, q, a)
        v = eq(); peak = max(peak, v); dd = max(dd, 1-v/peak)
    return v/eq0, dd
ev = []                                                                  # every red day: one 50%-below put held to expiry
for i, d in enumerate(days[1:], 1):
    if S[d] < S[days[i-1]]:
        fr = [d + dt.timedelta(n) for n in range(21, 46) if (d + dt.timedelta(n)).weekday() == 4]
        e = min(fr, key=lambda z: abs((z - d).days - 30)); g = 5 if S[d] > 110 else 1; k = math.floor(.5*S[d]/g)*g
        x = max([z for z in S if z <= e])
        if e <= days[-1]: ev.append((str(d), k, S[x], round(100*(bs(S[d], k, (e-d).days/365, vol(d, True), True)*.9 - max(k-S[x], 0))/k, 1), d))
r = [x[3] for x in ev]; print('EVENT ext n', len(r), 'mean%', round(sum(r)/len(r), 2), 'losers', sum(x < 0 for x in r), 'worst', min(r))
print('  combined with QC 823 @ +0.16%:', round((823*.16 + sum(r))/(823+len(r)), 2), '%')
# yearly % returns from the QC run (2026 = to 24 Sep), interest on all cash
Q = {'1 full': ([.7,.6,.3,.9,.9,.7,3.1,2.5,-7.3,.6,9.5,6.2,6.9,9.5,9.0], 112.7, {}),
 '2 puts only': ([.7,.6,.3,.9,.9,.7,3.1,2.5,-12.0,.6,9.4,6.2,6.9,9.5,9.1], 107.0, dict(wheel=False)),
 '3 one tier': ([2.2,2.0,1.0,3.2,2.7,1.4,4.5,3.3,-29.0,-.2,16.7,9.5,9.8,12.2,22.0], 123.0, dict(tiers=1)),
 '4 any day': ([.9,.6,.1,1.5,1.0,.9,3.1,2.4,-5.3,.9,11.4,7.0,7.8,11.2,12.3], 125.8, dict(red=False)),
 '5 hold': ([.7,.6,.3,.9,.9,.7,3.8,2.5,-6.3,1.2,8.7,6.2,7.4,8.6,10.9], 116.1, dict(take=None)),
 '6a 30% below': ([1.5,.8,.7,.4,-.8,4.4,7.0,9.0,-12.3,6.9,5.0,15.7,16.0,-7.5,20.1], 135.6, dict(frac=.7)),
 '6b 40% below': ([.9,.6,.4,2.4,-.8,3.9,4.8,4.2,-.8,2.7,17.1,10.3,11.1,5.2,15.1], 153.6, dict(frac=.6)),
 '7 hedge': ([.7,.6,.3,.9,.9,.7,-1.3,2.5,-15.5,-2.4,-9.5,6.2,3.6,1.1,-.3], 64.5, dict(hedge=True)),
 '1x full, collateral earns 0': (None, 107.4, dict(lock=True)), '3x one tier, collateral earns 0': (None, 106.2, dict(tiers=1, lock=True)),
 '2x puts, collateral earns 0': (None, 101.9, dict(wheel=False, lock=True)), '4x': (None, 118.4, dict(red=False, lock=True)), '5x': (None, 109.2, dict(take=None, lock=True)),
 '6ax': (None, 127.4, dict(frac=.7, lock=True)), '6bx': (None, 144.2, dict(frac=.6, lock=True)), '7x': (None, 61.5, dict(hedge=True, lock=True))}
Y = (D(2026,12,21) - D(2012,1,3)).days / 365.25
for n, (y, end, kw) in Q.items():
    if n.startswith('1 ') or n.startswith('3 '): print(n)
    g, dd = run(eq0=end*1000, show=n[:2] in ('1 ', '3 '), **kw)
    f = end*g; line = f"{n}: Sep24-Dec21 {100*(g-1):+.1f}% (dd {dd*100:.0f}%)  end ${f:.1f}k  CAGR {100*((f/74)**(1/Y)-1):.2f}%"
    if y:
        yy = y[:-1] + [100*((1+y[-1]/100)*g-1)]; at = 1; cf = 0
        for r in yy:
            r /= 100; tx = r + cf; cf = min(tx, 0); at *= 1 + r - .35*max(tx, 0)
        ex = sorted(yy)[:-3]; pr = lambda z: 100*(math.prod(1+r/100 for r in z)**(1/len(z))-1)
        line += f"  after-tax {100*(at**(1/Y)-1):.2f}%  2026 {yy[-1]:+.1f}%  halves {pr(yy[:7]):.1f}/{pr(yy[7:]):.1f}  ex-best-3 {pr(ex):.1f}"
    print(line)
a, b = SPY[min(d for d in SPY if d >= D(2012,1,3))], SPY[D(2026,12,21)]
c = (b/a)**(1/Y)-1; h = c - .019*.214; print(f"SPY CAGR {c*100:.2f}%  after-tax held {h*100:.2f}%  liquidated {(((1+h)**Y*(1-.214)+.214)**(1/Y)-1)*100:.2f}%")
a, b = BIL[min(d for d in BIL if d >= D(2012,1,3))], BIL[D(2026,12,21)]; print(f"BIL CAGR {((b/a)**(1/Y)-1)*100:.2f}%  $74k -> {74*b/a:.1f}k")
p = 0; m = 0
for d in sorted(SPY):
    if d >= D(2012,1,3): p = max(p, SPY[d]); m = max(m, 1-SPY[d]/p)
print(f"SPY max drawdown (closes) {m*100:.1f}%")

if VIX:
    print('--- good-market filters, 25 Sep to 21 Dec 2026 (estimate) ---')
    for f in ['none', 'SOXX>200', 'SPY>200', 'SOXX>50', 'VIX<20', 'SOXX>200+VIX<20', 'all4', 'CONTROL SOXX<200']:
        e = [x[3] for x in ev if good(f, x[4])]; o = []
        for kw in (dict(), dict(wheel=False), dict(tiers=1, take=None, wheel=False)):
            l = []; g, dd = run(eq0=110000, flt=f, log=l, **kw); o.append(f"{100*(g-1):+.1f}% dd{100*dd:.0f} {l}")
        print(f"{f}: every red day n{len(e)} sum{sum(e):+.1f} losers{sum(z < 0 for z in e)} | full {o[0]} | puts {o[1]} | hold one tier {o[2]}")
