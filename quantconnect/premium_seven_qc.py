# region imports
from AlgorithmImports import *
from collections import defaultdict
import math, random
import numpy as np, pandas as pd
# endregion
"""
Premium seven, candidates 4-7, on real QuantConnect option quotes (rules fixed in results/premium-seven/prereg.md).

One event-study engine. It never subscribes to option chains: on an entry day it reads the previous close's chain
(strikes, IV, delta), picks contracts, and asks only for the bid/ask of those contracts in the last completed
hourly bar. Virtual trades, sell at bid, buy at ask, $0.65 a contract. Only aggregates are logged.

MODE "funds"    candidate 4: put spread / call spread / condor, 20d-10d, ~40 days, TLT GLD SLV USO UNG + SPY control
MODE "stocks"   candidates 5 and 6: 25d puts (28-60 days), 27.5d calls (5-9 and 28-45 days), >$1B, top 500 by volume
MODE "earnings" candidate 7: at-the-money call calendar over the earnings report
Expiry values use split-adjusted price ratios, so splits during a trade don't distort the payoff.
"""
MODE = "funds"
SMOKE = False
START = {"funds": (2010, 6, 1), "stocks": (2012, 1, 3), "earnings": (2012, 1, 3)}
END = (2026, 12, 11)
FEE = 0.0065                    # $0.65 per contract, per share
FUNDS = ["TLT", "GLD", "SLV", "USO", "UNG", "SPY"]
SAMPLE = {5: 40, 4: 30, 3: 12, 2: 12, 1: 12}   # names per realized-vol quintile each month (seeded)
MAX_EVENTS_DAY = 40


class PremiumSeven(QCAlgorithm):
    def initialize(self):
        s = START[MODE]
        if SMOKE: s = (2019, 1, 2)
        self.set_start_date(*s); self.set_end_date(*((2019, 4, 30) if SMOKE else END)); self.set_cash(100000)
        self.spy = self.add_equity("SPY", Resolution.HOUR).symbol
        self.settings.daily_precise_end_time = False
        self.rows = defaultdict(list); self.cnt = defaultdict(int); self.open = []; self.err = []
        self.cand = []; self.month = None; self.ev = defaultdict(list); self.up = {}; self.cal = []
        if MODE == "funds":
            self.syms = [self.add_equity(t, Resolution.HOUR).symbol for t in FUNDS]; self.done = set()
        else:
            self.universe_settings.resolution = Resolution.DAILY
            self.universe_settings.schedule.on(self.date_rules.month_start())
            self.add_universe(self.select)
        if MODE == "earnings":
            self.earn = self.add_data(EODHDUpcomingEarnings, "earnings").symbol
            self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.after_market_open(self.spy, 35), lambda: self.exit_calendars(10))
            self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.after_market_open(self.spy, 155), lambda: self.exit_calendars(12))
        self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.before_market_close(self.spy, 20), self.daily)

    # ---------------------------------------------------------------- data helpers
    def select(self, fs):
        cap, price = (1e9, 10) if MODE == "stocks" else (2e9, 20)
        f = [x for x in fs if x.has_fundamental_data and x.price > price and x.market_cap > cap and x.dollar_volume > 0]
        f.sort(key=lambda x: x.dollar_volume, reverse=True)
        self.cand = [x.symbol for x in f[:500]]; self.cset = set(self.cand)
        return Universe.UNCHANGED

    def chain(self, sym):
        try:
            c = self.option_chain(sym, flatten=True).data_frame
            if c is None or len(c) == 0: self.cnt["nochain"] += 1; return None
            c = c.reset_index(); c.columns = [str(z).lower().replace("_", "") for z in c.columns]
            if self.cnt["cols"] == 0: self.cnt["cols"] = 1; self.log("COLS " + ",".join(c.columns)[:300])
            c["cs"] = c["symbol"] if "symbol" in c.columns else c.iloc[:, 0]
            c["dte"] = [(e.date() - self.time.date()).days for e in c["expiry"]]
            c["call"] = [str(r).lower() in ("0", "call", "optionright.call") for r in c["right"]]
            return c[(c["dte"] > 0) & (c["impliedvolatility"] > 0)]
        except Exception as e:
            self.cnt["chainerr"] += 1
            if len(self.err) < 5: self.err.append("chain " + str(e)[:150])
            return None

    def quote(self, cs, hours=8):
        """last completed hourly bid/ask today; None when missing, crossed or zero ask"""
        try:
            t0 = self.time.replace(hour=9, minute=0, second=0, microsecond=0); b = None
            for x in self.history[QuoteBar](cs, t0, self.time, Resolution.HOUR): b = x
            if b is None or b.ask is None: self.cnt["noquote"] += 1; return None
            bid = float(b.bid.close) if b.bid is not None else 0.0; ask = float(b.ask.close)
            if ask <= 0 or bid > ask: self.cnt["badquote"] += 1; return None
            return bid, ask
        except Exception as e:
            self.cnt["quoteerr"] += 1
            if len(self.err) < 5: self.err.append("quote " + str(e)[:150])
            return None

    def closes(self, sym, a, b, mode):
        try:
            h = self.history[TradeBar](sym, a, b, Resolution.DAILY, data_normalization_mode=mode)
            return [(x.time.date(), float(x.close)) for x in h]   # bar START date: daily bars end at the next midnight here
        except Exception as e:
            self.cnt["histerr"] += 1
            if len(self.err) < 5: self.err.append("hist " + str(e)[:150])
            return []

    def spot(self, sym):
        t0 = self.time.replace(hour=9, minute=0, second=0, microsecond=0); p = None
        try:
            for x in self.history[TradeBar](sym, t0, self.time, Resolution.HOUR, data_normalization_mode=DataNormalizationMode.RAW): p = float(x.close)
        except Exception as e:
            self.cnt["spoterr"] += 1
        return p

    def pick(self, c, call, lo, hi, target_dte, delta, dlo, dhi, monthly=False):
        z = c[(c["call"] == call) & (c["dte"] >= lo) & (c["dte"] <= hi)]
        if len(z) == 0: return None
        ds = sorted(set(z["dte"]), key=lambda d: abs(d - target_dte))
        if monthly:
            ok = {d for d, e in zip(z["dte"], z["expiry"]) if (e.weekday() == 4 and 15 <= e.day <= 21) or (e.weekday() == 5 and 16 <= e.day <= 22) or (e.weekday() == 3 and 14 <= e.day <= 20)}
            ds = [d for d in ds if d in ok]
        for d in ds[:2]:
            y = z[z["dte"] == d]; y = y[(y["delta"].abs() >= dlo) & (y["delta"].abs() <= dhi)]
            if len(y): return y.loc[(y["delta"].abs() - delta).abs().idxmin()]
        return None

    # ---------------------------------------------------------------- daily driver
    def daily(self):
        self.settle()
        if MODE == "funds": self.enter_funds()
        elif MODE == "stocks" and self.time.month != self.month and self.cand:
            self.month = self.time.month; self.enter_stocks()
        elif MODE == "earnings": self.enter_calendars()

    def settle(self):
        today = self.time.date()
        for p in [x for x in self.open if x["exp"] < today]:
            self.open.remove(p); a = p["t"] - timedelta(days=6); b = datetime.combine(p["exp"], datetime.min.time()) + timedelta(days=1, hours=1)
            sp = [x for x in self.closes(p["sym"], a, b, DataNormalizationMode.SPLIT_ADJUSTED)]
            pre = [x[1] for x in sp if x[0] < p["t"].date()]; post = [x for x in sp if x[0] >= p["t"].date()]
            if not pre or not post: self.cnt["nosettle"] += 1; continue
            if (p["exp"] - post[-1][0]).days > 5: self.cnt["delisted"] += 1
            # entry spot is intraday raw; scale: raw entry x (adjusted expiry close / adjusted entry-day close) x (entry-day close / spot)
            day0 = [x[1] for x in post if x[0] == p["t"].date()]
            raw0 = [x[1] for x in self.closes(p["sym"], p["t"].replace(hour=0), p["t"].replace(hour=0) + timedelta(days=1, hours=1), DataNormalizationMode.RAW)]
            if not day0 or not raw0: self.cnt["nosettle"] += 1; continue
            ST = raw0[0] * post[-1][1] / day0[0]
            p["fn"](p, ST)

    # ---------------------------------------------------------------- candidate 4
    def enter_funds(self):
        for sym in self.syms:
            c = None
            for m in (1, 2):
                y, mo = self.time.year + (self.time.month + m - 1) // 12, (self.time.month + m - 1) % 12 + 1
                d = datetime(y, mo, 15); e = d + timedelta(days=(4 - d.weekday()) % 7); dte = (e.date() - self.time.date()).days
                if 34 <= dte <= 40 and (sym, e) not in self.done:
                    self.done.add((sym, e)); c = self.chain(sym)
                    if c is not None: self.fund_trade(sym, c)

    def fund_trade(self, sym, c):
        S = self.spot(sym); t = str(sym.value)
        if S is None: self.cnt["nospot"] += 1; return
        L = {}
        for nm, call, d in (("ps", False, .20), ("pl", False, .10), ("cs", True, .20), ("cl", True, .10)):
            r = self.pick(c, call, 30, 50, 38, d, .04, .35, monthly=True)
            if r is not None:
                q = self.quote(r["cs"])
                if q: L[nm] = (float(r["strike"]), q[0], q[1], float(r["delta"]), r["expiry"].date())
        for side, s, l in (("put", "ps", "pl"), ("call", "cs", "cl")):
            if s in L and l in L and abs(L[s][0] - L[l][0]) > 1e-6 and L[s][4] == L[l][4]:
                w = abs(L[s][0] - L[l][0]); cr = L[s][1] - L[l][2] - 2 * FEE
                mid = .5 * (L[s][1] + L[s][2] - L[l][1] - L[l][2])
                if (side == "put") != (L[s][0] > L[l][0]): self.cnt[t + " order"] += 1; continue
                if cr <= 0 or cr >= w: self.cnt[f"{t} {side} nocredit"] += 1; continue
                L[side] = dict(w=w, cr=cr, mid=mid, k=L[s][0], nd=-L[s][3] + L[l][3])
            else: self.cnt[f"{t} {side} missing"] += 1
        if "put" in L or "call" in L:
            e = (L.get("ps") or L.get("cs"))[4]
            self.open.append(dict(sym=sym, tk=t, t=self.time, exp=e, S=S, L=L, fn=self.fund_settle))

    def fund_settle(self, p, ST):
        L, g = p["L"], p["t"].strftime("%y%m"); pay = {}
        for side in ("put", "call"):
            if side not in L: continue
            z = L[side]; x = max(z["k"] - ST, 0) if side == "put" else max(ST - z["k"], 0)
            pay[side] = min(x, z["w"]); R = z["w"] - z["cr"]; pnl = z["cr"] - pay[side]
            self.rows[(p["tk"], side)].append((g, pnl / R, (pnl - z["nd"] * (ST - p["S"])) / R, (z["mid"] - pay[side]) / (z["w"] - z["mid"]) if z["w"] > z["mid"] else 0))
        if len(pay) == 2:
            a, b = L["put"], L["call"]; cr = a["cr"] + b["cr"]; R = max(a["w"], b["w"]) - cr
            if R > 0.05 * max(a["w"], b["w"]):
                pnl = cr - pay["put"] - pay["call"]; m = a["mid"] + b["mid"]
                self.rows[(p["tk"], "condor")].append((g, pnl / R, (pnl - (a["nd"] + b["nd"]) * (ST - p["S"])) / R, (m - pay["put"] - pay["call"]) / max(max(a["w"], b["w"]) - m, .05)))
            else: self.cnt[p["tk"] + " condor R"] += 1

    # ---------------------------------------------------------------- candidates 5 and 6
    def enter_stocks(self):
        rng = random.Random(self.time.year * 100 + self.time.month); vol = {}
        for i in range(0, len(self.cand), 100):
            try:
                h = self.history(self.cand[i:i + 100], 61, Resolution.DAILY)["close"].unstack(level=0)
                r = np.log(h / h.shift(1)).iloc[1:]
                for k in r.columns:
                    if r[k].count() >= 55: vol[str(k)] = float(r[k].std() * 252 ** .5)
            except Exception as e:
                self.cnt["volerr"] += 1
                if len(self.err) < 5: self.err.append("vol " + str(e)[:150])
        m = {}
        for s in self.cand:
            v = vol.get(str(s), vol.get(str(s.id)))
            if v: m[s] = v
        o = sorted(m, key=lambda s: m[s]); n = len(o); self.cnt["ranked"] += n; todo = [(self.spy, 0)]
        for q in range(1, 6):
            g = sorted(o[(q - 1) * n // 5: q * n // 5], key=str); todo += [(s, q) for s in rng.sample(g, min(SAMPLE[q], len(g)))]
        for s, q in todo:
            c = self.chain(s)
            if c is None: continue
            S = self.spot(s)
            if not S: self.cnt["nospot"] += 1; continue
            for nm, call, lo, hi, tgt, d, a, b in (("put", False, 28, 60, 45, .25, .18, .32), ("callW", True, 5, 9, 7, .275, .2, .35), ("callM", True, 28, 45, 36, .275, .2, .35)):
                r = self.pick(c, call, lo, hi, tgt, d, a, b)
                if r is None: self.cnt[nm + " nopick"] += 1; continue
                z = self.quote(r["cs"])
                if z is None: continue
                if z[0] <= 0: self.cnt[nm + " nobid"] += 1; continue
                self.open.append(dict(sym=s, t=self.time, exp=r["expiry"].date(), S=S, nm=nm, q=q, k=float(r["strike"]), bid=z[0], ask=z[1], d=abs(float(r["delta"])), dte=int(r["dte"]), fn=self.stock_settle))

    def stock_settle(self, p, ST):
        S, k = p["S"], p["k"]; ret = ST / S - 1; g = p["t"].strftime("%y%m"); q = p["q"]; sp = (p["ask"] - p["bid"]) / (p["ask"] + p["bid"])
        if p["nm"] == "put":
            pnl = (p["bid"] - FEE - max(k - ST, 0)) / k; stock = p["d"] * (ST - S) / k; y = p["bid"] / k * 365 / p["dte"]; mid = pnl + (p["ask"] - p["bid"]) / 2 / k
            row = (g, pnl, pnl - stock, mid, stock)
            if q == 0: self.rows[("put", "SPY")].append(row); return
            self.rows[("put", "noscreen")].append(row) if q >= 1 else None
            self.rows[("put", "SCREEN24")].append(row) if y >= .24 else self.rows[("put", "below24")].append(row)
            if y >= .24 and sp <= .10: self.rows[("put", "SCREEN24 tight")].append(row)
            if y >= .50: self.rows[("put", "yield50")].append(row)
        else:
            pnl = (p["bid"] - FEE - max(ST - k, 0)) / S; mid = pnl + (p["ask"] - p["bid"]) / 2 / S
            self.rows[(p["nm"], f"Q{q}" if q else "SPY")].append((g, pnl, pnl + p["d"] * ret, mid, ret))
            if q >= 4 and sp <= .10: self.rows[(p["nm"], "Q4-5 tight")].append((g, pnl, pnl + p["d"] * ret, mid, ret))

    # ---------------------------------------------------------------- candidate 7
    def on_data(self, data):
        if MODE != "earnings": return
        try:
            u = data.get(EODHDUpcomingEarnings) if hasattr(data, "get") else None
        except Exception: u = None
        if not u: return
        for _k, v in u.items():
            for x in ([v] if hasattr(v, "report_date") else list(v)): self.note(x)

    def note(self, x):
        try:
            t = str(x.report_time).lower(); code = "B" if "before" in t else ("A" if "after" in t else "U"); s = x.symbol
            s = s.underlying if s.has_underlying else s
            self.up[s] = (x.report_date.date(), code); self.cnt["rows"] += 1
        except Exception as e:
            self.cnt["noteerr"] += 1
            if len(self.err) < 5: self.err.append("note " + str(e)[:150])

    def enter_calendars(self):
        today = self.time.date(); nxt = self.securities[self.spy].exchange.hours.get_next_trading_day(self.time).date(); todo = []
        for s, (rd, code) in list(self.up.items()):
            if rd < today: del self.up[s]; continue
            if (code == "A" and rd == today) or (code == "B" and today < rd <= nxt):
                if s in getattr(self, "cset", set()): todo.append((s, code, rd))
                h = self.ev[s]
                if not h or (rd - h[-1][0]).days > 20: h.append((rd, code))
                del self.up[s]
        rank = {s: i for i, s in enumerate(self.cand)}; todo.sort(key=lambda x: rank.get(x[0], 9999)); self.cnt["events"] += len(todo)
        self.cnt["dropped"] += max(len(todo) - MAX_EVENTS_DAY, 0)
        for s, code, rd in todo[:MAX_EVENTS_DAY]:
            react = nxt; c = self.chain(s)
            if c is None: continue
            S = self.spot(s)
            if not S: continue
            dmin = (react - today).days; z = c[c["call"]]
            fr = sorted({d for d in z["dte"] if dmin <= d <= 9}); bk = sorted({d for d in z["dte"] if 20 <= d <= 45}, key=lambda d: abs(d - (fr[0] if fr else 0) - 30))
            if not fr or not bk: self.cnt["noexp"] += 1; continue
            F = z[z["dte"] == fr[0]].set_index("strike"); B = z[z["dte"] == bk[0]].set_index("strike"); ks = sorted(set(F.index) & set(B.index), key=lambda k: abs(k - S))
            if not ks or abs(ks[0] / S - 1) > .04: self.cnt["nostrike"] += 1; continue
            k = ks[0]; f, b = F.loc[k], B.loc[k]
            if isinstance(f, pd.DataFrame): f = f.iloc[0]
            if isinstance(b, pd.DataFrame): b = b.iloc[0]
            P = c[(~c["call"]) & (c["dte"] == fr[0]) & (c["strike"] == k)]
            qf, qb = self.quote(f["cs"]), self.quote(b["cs"]); qp = self.quote(P.iloc[0]["cs"]) if len(P) else None
            if not qf or not qb or qf[0] <= 0 or qb[0] <= 0: self.cnt["noq"] += 1; continue
            debit = qb[1] - qf[0]; dm = .5 * (sum(qb) - sum(qf))
            if debit <= 0.05 or dm <= 0.02: self.cnt["nodebit"] += 1; continue
            past = []
            old = [e for e in self.ev[s] if e[0] < rd][-8:]
            if len(old) >= 4:
                cl = self.closes(s, datetime.combine(old[0][0], datetime.min.time()) - timedelta(days=8), self.time, DataNormalizationMode.SPLIT_ADJUSTED)
                for e, cd in old:
                    i = next((j for j, x in enumerate(cl) if x[0] >= e), None)
                    if i is None: continue
                    a, y = (i, i + 1) if cd == "A" else (i - 1, i)
                    if a >= 0 and y < len(cl): past.append(abs(cl[y][1] / cl[a][1] - 1))
            im = .5 * (sum(qf) + sum(qp)) / S if qp else None
            self.cal.append(dict(s=s, t=self.time, react=react, f=f["cs"], b=b["cs"], k=float(k), S=S, debit=debit, dm=dm, ratio=float(f["impliedvolatility"]) / float(b["impliedvolatility"]),
                                 im=im, past=sum(past) / len(past) if len(past) >= 4 else None))

    def exit_calendars(self, hr):
        """hr 10 = quote at 10:00 (the pre-registered next-morning exit), 12 = quote at noon (does the wide opening spread matter?)"""
        today = self.time.date()
        for p in [x for x in self.cal if x["react"] <= today]:
            if p["react"] != today: self.cal.remove(p); self.cnt["lateexit"] += 1; continue
            qf, qb = self.quote(p["f"]), self.quote(p["b"]); S = self.spot(p["s"])
            if hr == 12: self.cal.remove(p)
            if S is None or qb is None or qf is None: self.cnt[f"exit{hr} missing"] += 1; continue
            val = max(qb[0] - qf[1], 0); m = .5 * (sum(qb) - sum(qf))   # floor 0: a long calendar is never worth less, so don't pay to close
            p[hr] = ((val - p["debit"] - 4 * FEE) / p["debit"], (m - p["dm"]) / p["dm"], abs(S / p["S"] - 1), .5 * (qb[1] - qb[0] + qf[1] - qf[0]) / p["dm"])
            if hr == 12 and 10 in p: self.file_calendar(p)

    def file_calendar(self, p):
        g = p["t"].strftime("%y%m"); x, y = p[10], p[12]
        row = (g, x[0], x[1], x[2], y[0], y[1], p["debit"] / p["dm"] - 1, x[3], y[3]); add = lambda k: self.rows[("cal", k)].append(row)
        hi = p["ratio"] >= 1.3; known = p["im"] is not None and p["past"] is not None; rich = known and p["im"] >= 1.2 * p["past"]; tight = p["dm"] / p["debit"] >= .9
        add("ALL")
        if tight: add("tight ALL")
        if hi: add("ratio only")
        if known:
            add("ALL w/history"); add("FILTER" if hi and rich else "FILTERED OUT")
            if rich: add("rich only")
            if hi and rich and p["ratio"] >= 1.6: add("FILTER ratio1.6")
            if hi and rich and tight: add("tight FILTER")

    # ---------------------------------------------------------------- report
    @staticmethod
    def ci(rows, j):
        g = defaultdict(list)
        for r in rows: g[r[0]].append(r[j])
        n = len(rows); m = sum(r[j] for r in rows) / n
        # month-clustered standard error of the trade-weighted mean
        v = sum((sum(x) - m * len(x)) ** 2 for x in g.values()) * len(g) / max(len(g) - 1, 1)
        return m, 1.96 * v ** .5 / n

    def on_end_of_algorithm(self):
        self.settle(); mul = 1 if MODE == "funds" else 100
        self.log("CNT " + " ".join(f"{k}={v}" for k, v in sorted(self.cnt.items(), key=lambda x: str(x[0]))))
        for e in self.err: self.log("ERR " + e)
        if MODE == "funds":
            for side in ("put", "call", "condor"): self.rows[("POOL5", side)] = sorted(sum((self.rows[(t, side)] for t in FUNDS[:5]), []))
        for key in sorted(self.rows):
            r = sorted(self.rows[key])
            if len(r) < 2: continue
            a, b = [x for x in r if x[0] < "1901"], [x for x in r if x[0] >= "1901"]; by = defaultdict(float)
            for x in r: by[x[0][:2]] += x[1]
            best = sorted(by, key=by.get)[-3:]; no3 = [x[1] for x in r if x[0][:2] not in best]
            m1, c1 = self.ci(r, 1); m2, c2 = self.ci(r, 2); m3, _ = self.ci(r, 3)
            h = " ".join(f"{sum(x[1] for x in z) / len(z) * mul:+.3f}" if z else "na" for z in (a, b))
            self.log(f"{key[0]} {key[1]} n={len(r)} net {m1 * mul:+.3f}+-{c1 * mul:.3f} adj {m2 * mul:+.3f}+-{c2 * mul:.3f} c3 {m3 * mul:+.3f} win {sum(x[1] > 0 for x in r) / len(r) * 100:.0f} worst {min(x[1] for x in r) * mul:.2f} H {h} x3 {sum(no3) / max(len(no3), 1) * mul:+.3f}")
            if MODE == "earnings":
                med = lambda j: sorted(x[j] for x in r)[len(r) // 2] * 100
                a5, c5 = self.ci(r, 4); a6, c6 = self.ci(r, 5); q = lambda j: sum(x[j] for x in r) / len(r) * 100
                self.log(f"  median net {med(1):+.1f} mid {med(2):+.1f} | noon net {a5 * 100:+.2f}+-{c5 * 100:.2f} mid {a6 * 100:+.2f}+-{c6 * 100:.2f} | half-spread cost, % of mid debit: in {q(6):.1f} out10 {q(7):.1f} out12 {q(8):.1f}")
        out = {"funds": [("POOL5", "put"), ("POOL5", "condor")], "stocks": [("put", "SCREEN24"), ("put", "SPY")], "earnings": [("cal", "FILTER"), ("cal", "ALL")]}[MODE]
        for key in out:                    # monthly averages for the after-tax portfolio sums
            g = defaultdict(list)
            for x in self.rows[key]: g[x[0]].append(x[1])
            s = " ".join(f"{k}:{sum(v) / len(v) * 100:.1f}" + (f"/{len(v)}" if key[1] != "SPY" else "") for k, v in sorted(g.items()))
            for i in range(0, len(s), 900): self.log(f"M {key[1]} {s[i:i + 900]}")
