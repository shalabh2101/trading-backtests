"""Queue item 4 - Souvik Das vol-targeted index/gold trend rotation, US unlevered version.
Daily split-adjusted Robinhood closes 2007-10..2026-11 + approximate yearly distribution yields (Robinhood 'all'
adjustment found unreliable). Monthly rebalance, FIFO lot tax accounting."""
import numpy as np, pandas as pd
P = pd.read_pickle('d_close.pkl')
YLD = {  # approx trailing distribution yield by year
 'SPY': dict(zip(range(2007, 2027), [1.8, 2.3, 2.4, 1.9, 1.9, 2.1, 2.0, 1.9, 2.0, 2.1, 1.9, 2.0, 1.8, 1.6, 1.3, 1.6, 1.5, 1.3, 1.2, 1.1])),
 'QQQ': dict(zip(range(2007, 2027), [0.2, 0.4, 0.6, 0.6, 0.8, 1.0, 1.0, 1.1, 1.0, 0.9, 0.8, 0.8, 0.7, 0.6, 0.5, 0.8, 0.6, 0.6, 0.5, 0.5])),
 'GLD': {y: 0.0 for y in range(2007, 2027)},
 'TLT': dict(zip(range(2007, 2027), [4.6, 4.2, 3.9, 3.9, 3.5, 2.7, 3.0, 3.0, 2.7, 2.6, 2.6, 2.9, 2.4, 1.6, 1.8, 2.6, 3.8, 4.2, 4.4, 4.4]))}
TB = dict(zip(range(2007, 2027), [4.4, 1.4, .15, .14, .05, .09, .06, .03, .05, .32, .93, 1.94, 2.06, .37, .05, 2.0, 5.0, 5.0, 4.2, 3.7]))
DIVTAX = {'SPY': .214, 'QQQ': .214, 'GLD': 0, 'TLT': .24}

def weights(i, assets, mode, tvol, lb, trend):
    px = P.iloc[:i+1]
    vol = px[assets].pct_change().iloc[-lb:].std()*np.sqrt(252)
    ok = {a: (px[a].iloc[-1] > px[a].iloc[-200:].mean()) if trend else True for a in assets}
    w = {}
    if mode == 'buyhold':
        return {assets[0]: 1.0}
    if mode == 'rotate':          # hold the single trending asset with the best 6-month return, vol-scaled
        cands = [a for a in assets if ok[a]]
        if cands:
            best = max(cands, key=lambda a: px[a].iloc[-1]/px[a].iloc[-126] - 1)
            w[best] = min(1.0, tvol/vol[best]) if tvol else 1.0
        return w
    # 'riskbudget': each asset gets an equal vol budget tvol/N; trend-failing assets go to cash
    for a in assets:
        if ok[a]:
            w[a] = (tvol/len(assets))/vol[a] if tvol else 1/len(assets)
    s = sum(w.values())
    if s > 1: w = {k: v/s for k, v in w.items()}
    return w

def run(assets=('SPY', 'GLD'), mode='riskbudget', tvol=0.17, lb=60, trend=True, cost=0.0005,
        start='2008-08-01', end='2026-11-30', st=0.35, lt=0.214, cash_tax=0.35, taxmult=1.0):
    st, lt, cash_tax = st*taxmult, lt*taxmult, cash_tax*taxmult
    assets = list(assets); idx = P.index
    days = [i for i, t in enumerate(idx) if pd.Timestamp(start) <= t <= pd.Timestamp(end)]
    reb = {i for k, i in enumerate(days) if k == len(days)-1 or idx[days[k+1]].month != idx[i].month}
    cash = 1.0; lots = {a: [] for a in assets}  # (shares, cost/share, date)
    realized = {}; income = {}; nav = []; carry_st = carry_lt = 0.0; tax_paid = 0.0; turnover = 0.0
    def book(y, kind, amt): realized.setdefault(y, {'st': 0, 'lt': 0}); realized[y][kind] += amt
    for k, i in enumerate(days):
        t = idx[i]; y = t.year
        # daily accruals: cash interest, ETF distributions (paid into cash), taxed at year end
        ci = cash*TB[y]/100/252; cash += ci; income[y] = income.get(y, 0) + ci*cash_tax
        for a in assets:
            sh = sum(l[0] for l in lots[a])
            if sh:
                dv = sh*P[a].iloc[i]*YLD[a][y]/100/252; cash += dv; income[y] = income.get(y, 0) + dv*DIVTAX[a]*taxmult
        val = {a: sum(l[0] for l in lots[a])*P[a].iloc[i] for a in assets}
        tot = cash + sum(val.values())
        if i in reb:
            w = weights(i, assets, mode, tvol, lb, trend)
            for a in assets:
                target = w.get(a, 0)*tot; diff = target - val[a]
                if abs(diff) < 0.005*tot: continue
                px = P[a].iloc[i]; turnover += abs(diff)/tot
                if diff < 0:                        # sell FIFO
                    sell = -diff/px
                    while sell > 1e-12 and lots[a]:
                        s0, c0, d0 = lots[a][0]; q = min(s0, sell)
                        g = q*(px*(1-cost) - c0); book(y, 'st' if (t - d0).days < 365 else 'lt', g)
                        cash += q*px*(1-cost); sell -= q
                        if q >= s0 - 1e-12: lots[a].pop(0)
                        else: lots[a][0] = (s0 - q, c0, d0)
                else:
                    q = diff/(px*(1+cost)); lots[a].append((q, px*(1+cost), t)); cash -= diff
        last_of_year = (k == len(days)-1) or idx[days[k+1]].year != y
        if last_of_year:                            # pay the year's tax from cash
            r = realized.get(y, {'st': 0, 'lt': 0}); gst = r['st'] + carry_st; glt = r['lt'] + carry_lt
            if gst < 0 and glt > 0: glt += gst; gst = 0
            if glt < 0 and gst > 0: gst += glt; glt = 0
            tax = max(gst, 0)*st + max(glt, 0)*lt + income.get(y, 0)
            carry_st, carry_lt = min(gst, 0), min(glt, 0)
            cash -= tax; tax_paid += tax
        tot = cash + sum(sum(l[0] for l in lots[a])*P[a].iloc[i] for a in assets)
        nav.append((t, tot, 1 - cash/tot if tot else 0))
    n = pd.DataFrame(nav, columns=['date', 'nav', 'invested']).set_index('date')
    return n, turnover/((n.index[-1]-n.index[0]).days/365.25)

def stats(n, label, liq_lt=None):
    yrs = (n.index[-1]-n.index[0]).days/365.25
    cagr = (n.nav.iloc[-1]/n.nav.iloc[0])**(1/yrs) - 1
    r = n.nav.pct_change().dropna(); vol = r.std()*np.sqrt(252)
    dd = (1 - n.nav/n.nav.cummax()).max()
    m = n.nav.resample('ME').last().pct_change().dropna().values
    rng = np.random.default_rng(0); mc = []
    for _ in range(4000):
        x = np.cumprod(1 + rng.choice(m, len(m))); mc.append((1 - x/np.maximum.accumulate(x)).max())
    return dict(label=label, cagr_after_tax=round(100*cagr, 2), vol=round(100*vol, 1), ret_per_vol=round(cagr/vol, 2),
                maxdd=round(100*dd, 1), mc1_dd=round(100*np.percentile(mc, 99), 1), avg_invested=round(100*n.invested.mean()),
                kill20='breached' if dd > 0.2 else 'ok')
