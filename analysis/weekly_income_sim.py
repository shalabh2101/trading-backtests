"""
Weekly options income simulator on real SPY option quotes (logged by quantconnect/weekly_quote_logger_qc.py).

Usage: python analysis/weekly_income_sim.py results/raw_outputs/weekly_quotes_tags.json

Every week (last trading day, ~15:00-16:00 ET) it opens the next-week option at the logged BID (sells) / ASK (buys),
and settles at intrinsic value on SPY's close on expiry day (as if assigned/called and the shares sold at the
close, or bought back at intrinsic). Fees $0.05 per contract (Robinhood regulatory fees). Collateral cash earns
T-bills. Account starts at $74,000, cash only, no margin: a cash-secured put needs strike x 100 in cash.

Strategies (all variants are reported, not only the best):
  SPY      buy and hold, dividends reinvested weekly.
  CSP m    cash-secured put at moneyness m (0 = ATM, -0.02 = 2% OTM), as many contracts as cash covers.
  CC m     hold SPY, sell a covered call at +m each week.
  WHEEL m  CSP at -m until assigned, then covered calls at +m until called away.
  PCS m/w  put credit spread, short at m, long at m-w, sized to risk RISK of the account each week.
Filters (known at entry): VIX > 20; SPY above its 200-day average. When a filter says no, the CSP/PCS sits in
T-bills and the covered call is not written (shares held).
"""
import sys, re, math, statistics, datetime as dt
from collections import defaultdict

START_CASH = 74000.0
FEE = 0.05
RATES = {2010: 0.001, 2011: 0.001, 2012: 0.001, 2013: 0.001, 2014: 0.001, 2015: 0.002, 2016: 0.005, 2017: 0.01,
         2018: 0.02, 2019: 0.02, 2020: 0.005, 2021: 0.001, 2022: 0.02, 2023: 0.05, 2024: 0.05, 2025: 0.043, 2026: 0.038}
ST, LT, S1256 = 0.35, 0.214, 0.268


def parse(path):
    """path: JSON list of order tags (pulled from backtests/orders/read), one 'W,...' string per week."""
    import json
    tags = json.load(open(path))
    weeks, closes, divs = [], {}, defaultdict(float)
    prev_exp = None
    for t in tags:
        f = t.split(",", 8)
        d, exp = dt.date.fromisoformat(f[1]), dt.date.fromisoformat(f[2])
        S, vix, sma = float(f[3]), float(f[4]), float(f[5])
        if f[6] and prev_exp is not None:
            closes[prev_exp] = float(f[6])  # settlement close of the previous week's expiry
        if float(f[7]) > 0:
            divs[d] += float(f[7])
        ps, cs = f[8].split("|")
        def opts(s):
            out = {}
            for x in s.split(":", 1)[1].split(";"):
                if x:
                    k, b, a = x.split("/")
                    out[float(k)] = (float(b), float(a))
            return out
        weeks.append(dict(d=d, exp=exp, S=S, vix=vix, sma=sma, P=opts(ps), C=opts(cs)))
        prev_exp = exp
    weeks.sort(key=lambda w: w["d"])
    return weeks, closes, divs


def pick(book, target):
    return min(book, key=lambda k: abs(k - target)) if book else None


def settle_close(closes, exp):
    # SPY close on expiry day; if missing (holiday), the last close on or before it
    return closes.get(exp)


class Sim:
    def __init__(s, weeks, closes, divs):
        s.weeks, s.closes, s.divs = weeks, closes, divs
        s.sma = {w["d"]: w["sma"] for w in weeks if w["sma"] > 0}

    def div_between(s, a, b):
        return sum(v for d, v in s.divs.items() if a < d <= b)

    def ok(s, w, filt):
        if filt == "none":
            return True
        if filt == "vix20":
            return w["vix"] > 20
        if filt == "trend":
            sm = s.sma.get(w["d"])
            return sm is not None and w["S"] > sm
        if filt == "trend+vix20":
            return s.ok(w, "trend") and s.ok(w, "vix20")
        raise ValueError(filt)

    def run(s, kind, m=0.0, w_=0.01, risk=0.02, filt="none", opt_rate=None):
        """One book over all weeks. opt_rate None = pre-tax; else taxes are paid in cash every year-end:
        option P&L at opt_rate (net losses carried forward), interest at ST, dividends at LT, realized stock gains
        at ST/LT by holding period; at the end the remaining shares are sold and taxed.
        Returns weekly rows and trades (date, type, pnl, capital at risk)."""
        taxed = opt_rate is not None
        cash, shares, basis, bought = START_CASH, 0.0, 0.0, None
        S0 = s.weeks[0]["S"]
        if kind == "SPY":
            shares = cash / S0
        elif kind == "CC":
            shares = float(int(cash // (S0 * 100)) * 100)
        if shares:
            cash -= shares * S0; basis = S0; bought = s.weeks[0]["d"]
        acc = defaultdict(float); carry = 0.0; carry_st = 0.0
        rows, trades = [], []
        def pay_tax(px):
            nonlocal cash, shares, carry, carry_st, basis
            g = acc["opt"] + carry
            t = 0.0
            if g > 0:
                t += g * opt_rate; carry = 0.0
            else:
                carry = g
            gs = acc["st"] + carry_st
            if gs > 0:
                t += gs * ST; carry_st = 0.0
            else:
                carry_st = gs
            t += acc["lt"] * LT + acc["int"] * ST + acc["div"] * LT
            acc.clear()
            if kind == "SPY" and shares > 0:
                # sell shares to pay the dividend tax (tiny), keeping basis per share
                shares -= t / px
            else:
                cash -= t
        for i, w in enumerate(s.weeks[:-1]):
            nxt = s.weeks[i + 1]
            Sx = s.closes.get(w["exp"])
            S_end = nxt["S"]
            days = (nxt["d"] - w["d"]).days
            r = RATES.get(w["d"].year, 0.03)
            opt = 0.0
            dv = shares * s.div_between(w["d"], nxt["d"])
            acc["div"] += dv
            if kind == "SPY":
                basis = (basis * shares + dv) / (shares + dv / S_end)
                shares += dv / S_end
            else:
                cash += dv
            it = max(cash, 0) * r * days / 365.0
            acc["int"] += it; cash += it
            if Sx is not None and kind != "SPY":
                if kind == "CSP" or (kind == "WHEEL" and shares == 0):
                    k = pick(w["P"], w["S"] * (1 + m))
                    if k is not None and s.ok(w, filt):
                        n = int(cash // (k * 100)); bid = w["P"][k][0]
                        if n > 0 and bid > 0.01:
                            opt = n * (100 * bid - FEE) - 100 * n * max(k - Sx, 0)
                            cash += opt
                            trades.append((w["d"], "P", opt, k * 100 * n))
                            if kind == "WHEEL" and Sx < k:
                                shares = 100.0 * n; cash -= shares * Sx; basis = Sx; bought = w["exp"]
                elif kind == "CC" or (kind == "WHEEL" and shares > 0):
                    k = pick(w["C"], w["S"] * (1 + abs(m)))
                    n = int(shares // 100)
                    if k is not None and n > 0 and s.ok(w, filt if kind == "CC" else "none"):
                        bid = w["C"][k][0]
                        if bid > 0.01:
                            opt = n * (100 * bid - FEE) - 100 * n * max(Sx - k, 0)
                            cash += opt
                            trades.append((w["d"], "C", opt, w["S"] * 100 * n))
                            if kind == "WHEEL" and Sx > k:
                                g = (Sx - basis) * shares
                                acc["lt" if (w["exp"] - bought).days > 365 else "st"] += g
                                cash += shares * Sx; shares = 0.0
                elif kind == "PCS":
                    ks = pick(w["P"], w["S"] * (1 + m))
                    lows = {k: v for k, v in w["P"].items() if ks and k <= ks - w["S"] * w_ * 0.8}
                    kl = pick(lows, ks - w["S"] * w_) if ks else None
                    if ks and kl and s.ok(w, filt):
                        credit = w["P"][ks][0] - w["P"][kl][1]; width = ks - kl
                        if credit > 0.02 and width > credit:
                            n = int(risk * cash / ((width - credit) * 100))
                            if n > 0:
                                pay = min(max(ks - Sx, 0), width) * 100 * n
                                opt = credit * 100 * n - 2 * FEE * n - pay
                                cash += opt
                                trades.append((w["d"], "S", opt, (width - credit) * 100 * n))
            acc["opt"] += opt
            if taxed and nxt["d"].year != w["d"].year:
                pay_tax(S_end)
            rows.append(dict(d=nxt["d"], eq=cash + shares * S_end, opt=opt))
        if taxed:
            px = s.weeks[-1]["S"]
            if shares:
                g = (px - basis) * shares
                acc["lt" if bought and (s.weeks[-1]["d"] - bought).days > 365 else "st"] += g
                cash += shares * px; shares = 0.0
            pay_tax(px)
            rows[-1]["eq"] = cash
        return rows, trades


def stats(rows, start=START_CASH):
    eqs = [start] + [r["eq"] for r in rows]
    yrs = (rows[-1]["d"] - rows[0]["d"]).days / 365.25
    cagr = (eqs[-1] / start) ** (1 / yrs) - 1
    peak, mdd = eqs[0], 0
    for e in eqs:
        peak = max(peak, e)
        mdd = max(mdd, 1 - e / peak)
    rets = [eqs[i + 1] / eqs[i] - 1 for i in range(len(eqs) - 1)]
    sharpe = statistics.mean(rets) / statistics.pstdev(rets) * math.sqrt(52) if statistics.pstdev(rets) > 0 else 0
    return cagr, mdd, sharpe


def yearly(rows, start=START_CASH):
    out, prev = {}, start
    by = defaultdict(list)
    for r in rows:
        by[r["d"].year].append(r)
    for y in sorted(by):
        e = by[y][-1]["eq"]
        out[y] = e / prev - 1
        prev = e
    return out


def expectancy(trades, by_risk=True):
    xs = [t[2] / t[3] for t in trades if t[3] > 0]
    if len(xs) < 2:
        return None
    mu = statistics.mean(xs); ci = 1.96 * statistics.stdev(xs) / math.sqrt(len(xs))
    wins = sum(1 for x in xs if x > 0) / len(xs)
    return mu, ci, wins, len(xs)


def cagr_of(rows):
    yrs = (rows[-1]["d"] - rows[0]["d"]).days / 365.25
    return (rows[-1]["eq"] / START_CASH) ** (1 / yrs) - 1


if __name__ == "__main__":
    import json
    weeks, closes, divs = parse(sys.argv[1])
    sim = Sim(weeks, closes, divs)
    print(f"weeks {len(weeks)}: {weeks[0]['d']} .. {weeks[-1]['d']}; settlements found {sum(1 for w in weeks if w['exp'] in closes)}")
    variants = [("SPY", 0, "none")]
    for f in ["none", "vix20", "trend"]:
        for m in [0.0, -0.01, -0.02, -0.03]:
            variants.append(("CSP", m, f))
    for f in ["none", "vix20", "trend"]:
        for m in [0.0, 0.01, 0.02, 0.03]:
            variants.append(("CC", m, f))
    for m in [0.0, -0.01, -0.02]:
        variants.append(("WHEEL", m, "none"))
    for f in ["none", "vix20", "trend", "trend+vix20"]:
        variants.append(("PCS", -0.02, f))
    res = {}
    spy_y = None
    for kind, m, f in variants:
        rows, tr = sim.run(kind, m=m, filt=f)
        c, dd, sh = stats(rows)
        at = cagr_of(sim.run(kind, m=m, filt=f, opt_rate=ST)[0])
        at2 = cagr_of(sim.run(kind, m=m, filt=f, opt_rate=S1256)[0])
        ex = expectancy(tr)
        y = yearly(rows)
        if kind == "SPY":
            spy_y = y
        name = f"{kind} {m:+.0%} {f}" if kind != "SPY" else "SPY buy&hold"
        exc = {yy: y[yy] - spy_y[yy] for yy in y}
        yrs = sorted(exc)
        avg = lambda xs: statistics.mean(xs) if xs else float("nan")
        h1 = avg([exc[yy] for yy in yrs if yy <= 2017]); h2 = avg([exc[yy] for yy in yrs if yy >= 2018])
        wo3 = avg(sorted(exc.values())[:-3])
        res[name] = dict(cagr=c, mdd=dd, sharpe=sh, at=at, at1256=at2, ex=ex, yearly=y, n=len(tr), h1=h1, h2=h2, wo3=wo3)
        exs = f"{ex[0]*100:+.3f}%±{ex[1]*100:.3f} win {ex[2]:.0%} n={ex[3]}" if ex else ""
        print(f"{name:24s} CAGR {c:6.2%} DD {dd:5.1%} Sh {sh:4.2f} | AT {at:6.2%} AT1256 {at2:6.2%} | xs/yr H1 {h1:+.1%} H2 {h2:+.1%} w/o best3 {wo3:+.1%} | {exs}")
    json.dump({k: {**v, "yearly": {str(a): b for a, b in v["yearly"].items()}} for k, v in res.items()},
              open(sys.argv[2] if len(sys.argv) > 2 else "/tmp/weekly_income_res.json", "w"), indent=1, default=str)
