"""Shared loaders and a tax-aware daily sleeve simulator for the premium-seven free-data tests.
Data: clone of github.com/alm0421/alm0421 (data/prices/*.csv daily OHLC + adj_close, data/macro/DTB3.csv)."""
import numpy as np, pandas as pd
ST, LT = 0.35, 0.214

def px(D, t):
    a = pd.read_csv(f"{D}/prices/{t}.csv", parse_dates=["date"]).set_index("date")
    return a[~a.index.duplicated()]

def tr(a):
    """close-to-close, overnight and intraday total returns"""
    f = a.adj_close / a.close
    c, o = a.adj_close, a.open * f
    return c.pct_change().fillna(0), (o / c.shift(1) - 1).fillna(0), (c / o - 1).fillna(0)

def rf_daily(D, idx):
    r = pd.read_csv(f"{D}/macro/DTB3.csv", parse_dates=["date"], na_values=".").set_index("date").value.dropna()
    return (r.reindex(idx, method="ffill").bfill() / 100 / 252)

def tax_bill(st, lt, carry):
    tot = st + lt + carry
    if tot <= 0:
        return 0.0, tot
    s, l = st + carry, lt
    if s < 0: l, s = l + s, 0.0
    if l < 0: s, l = s + l, 0.0
    return ST * s + LT * l, 0.0

class Acct:
    """Units and FIFO lots per asset, cash at T-bills (or borrowed at T-bill + spread)."""
    def __init__(s, assets, cost, tax=True, borrow=0.01):
        s.nav = {a: 1.0 for a in assets}; s.u = {a: 0.0 for a in assets}; s.lots = {a: [] for a in assets}
        s.cash = 1.0; s.cost = cost; s.st = s.lt = s.carry = s.int = 0.0; s.tax = tax; s.borrow = borrow; s.n = 0
    def value(s): return s.cash + sum(s.u[a] * s.nav[a] for a in s.u)
    def accrue(s, rf):
        i = s.cash * (rf if s.cash > 0 else rf + s.borrow / 252)
        s.cash += i; s.int += i
    def to(s, a, dollars, day):
        dv = dollars - s.u[a] * s.nav[a]
        if abs(dv) < 1e-9: return
        s.n += 1
        if dv > 0:
            p = s.nav[a] * (1 + s.cost[a]); q = dv / s.nav[a]
            s.lots[a].append([day, q, p]); s.u[a] += q; s.cash -= q * p
        else:
            q = min(-dv / s.nav[a], s.u[a]); p = s.nav[a] * (1 - s.cost[a])
            s.cash += q * p; s.u[a] -= q
            while q > 1e-12 and s.lots[a]:
                L = s.lots[a][0]; k = min(q, L[1]); g = k * (p - L[2])
                if (day - L[0]).days > 365: s.lt += g
                else: s.st += g
                L[1] -= k; q -= k
                if L[1] <= 1e-12: s.lots[a].pop(0)
    def year_end(s):
        if s.tax:
            t, s.carry = tax_bill(s.st + s.int, s.lt, s.carry); s.cash -= t
        s.st = s.lt = s.int = 0.0
    def liquidate(s, day):
        for a in s.u: s.to(a, 0.0, day)
        s.year_end(); return s.cash

def stats(eq):
    y = (eq.index[-1] - eq.index[0]).days / 365.25
    r = eq.pct_change().dropna()
    return dict(cagr=(eq.iloc[-1] / eq.iloc[0]) ** (1 / y) - 1, dd=(eq / eq.cummax() - 1).min(), sharpe=r.mean() / r.std() * 252 ** .5)
