# region imports
from AlgorithmImports import *
# endregion
"""
Sector rotation vs SPY (step 1 of the sector-LEAPs idea) - no leverage yet.

Question: is there a simple, rule-based sector choice that beats just holding SPY, after tax?
Only if the answer is yes is it worth doing with LEAPs (step 2).

UNIVERSE (UNIVERSE setting below):
  "sectors": the 9 original SPDR sector ETFs (data from Dec 1998) + SMH (semiconductors).
     XLK tech | XLF financials | XLE energy | XLV health | XLY consumer discretionary | XLP staples
     XLI industrials | XLU utilities | XLB materials | SMH semiconductors
  "global": + EFA developed ex-US (2001) | EEM emerging markets (2003) | VGK Europe (2005) | EWJ Japan
  "all":    + GLD gold (2004) | TLT long Treasuries (2002) | IEF 7-10y Treasuries (2002) | VNQ real estate (2004) | DBC commodities (2006)
  An ETF is only eligible once it has 13 months of history, so the later funds join the race as their history builds.
  DUAL = True adds "absolute momentum": if the winner did worse than T-bills (SHY) over the same months, hold SHY.
SIGNAL: "12-1 momentum" = return over the last 12 months, skipping the most recent month
  (the standard definition; the last month tends to reverse).
PERIOD: 2000 to now, so the 2000-02 dot-com bust and 2008 are both inside.
COSTS: IB commissions + 5 bps slippage. Dividends included (adjusted prices).

Paste into main.py of a new Python algorithm and press Backtest. Daily data only, so it is quick.
"""

# =====================================================================================
#  WHICH RUN?  Change ONLY these lines, then press Backtest.
#     Run 1a : RUN_REPORT = True   (no trading: logs buy-and-hold results for every sector ETF vs SPY)
#     Run 1b : all False           (YEARLY: hold the #1 sector by 12-1 momentum; switch only after 367 days -> long-term tax)
#     Run 1b2: RUN_TOP2 = True     (YEARLY, but split 50/50 between the top 2 sectors)
#     Run 1c : RUN_MONTHLY = True  (MONTHLY: hold the #1 sector, re-checked every month -> short-term tax)
#  Only one of them should be True at a time.
# =====================================================================================
RUN_REPORT = False
RUN_TOP2 = False
RUN_MONTHLY = False
START_MONTH = 1     # robustness check for the yearly runs: 1, 4, 7 or 10 = month of the first pick (and so of every yearly switch)
UNIVERSE = "sectors"  # "sectors" = 10 US sectors | "global" = + international regions | "all" = + gold, bonds, real estate, commodities
DUAL = False        # True = "dual momentum": if the winner's 12-1 return is below SHY's (T-bills), hold SHY instead
# =====================================================================================

US_SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "SMH"]
REGIONS = ["EFA", "EEM", "VGK", "EWJ"]          # developed ex-US, emerging markets, Europe, Japan (broad funds, no single small countries)
ASSETS = ["GLD", "TLT", "IEF", "VNQ", "DBC"]   # gold, long Treasuries, 7-10y Treasuries, US real estate, commodities
SECTORS = US_SECTORS + (REGIONS if UNIVERSE in ("global", "all") else []) + (ASSETS if UNIVERSE == "all" else [])
CASH = "SHY"
HOLD_DAYS = 368   # counted from the day the new holding was bought, so every holding is over one year


class SectorRotation(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2000, START_MONTH, 1)
        self.set_end_date(2026, 11, 27)
        self.set_cash(100000)
        self.settings.free_portfolio_value_percentage = 0.01
        self.add_security_initializer(lambda s: s.set_slippage_model(ConstantSlippageModel(0.0005)))
        self.syms = {t: self.add_equity(t, Resolution.DAILY).symbol for t in SECTORS}
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.cash = self.add_equity(CASH, Resolution.DAILY).symbol
        self.set_benchmark("SPY")
        self.top_n = 2 if RUN_TOP2 else 1
        self.run_name = "1a" if RUN_REPORT else ("1c" if RUN_MONTHLY else ("1b2" if RUN_TOP2 else "1b"))
        self.last_switch = None
        self.picks = []
        self.held = []
        self.pending = None       # picks waiting to be bought (sell day 1, buy day 2; retried until filled)
        self.rejected = []
        if RUN_REPORT:
            return
        if RUN_MONTHLY:
            self.schedule.on(self.date_rules.month_start(self.spy), self.time_rules.after_market_open(self.spy, 30), self.rebalance)
            self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.after_market_open(self.spy, 60), self.retry_pending)
        else:
            self.schedule.on(self.date_rules.every_day(self.spy), self.time_rules.after_market_open(self.spy, 30), self.yearly_check)

    def momentum(self):
        """12-1 momentum for every sector with 13+ months of history, from completed month-end closes."""
        h = self.history(list(self.syms.values()) + [self.cash], 300, Resolution.DAILY)
        if h.empty:
            return {}
        closes = h["close"].unstack(level=0)
        names = {s: t for t, s in self.syms.items()}
        names[self.cash] = CASH
        closes.columns = [names.get(c, str(c)) for c in closes.columns]
        m = closes.resample("ME").last()
        if m.index[-1].month == self.time.month and m.index[-1].year == self.time.year:
            m = m.iloc[:-1]
        out = {}
        for t in SECTORS + [CASH]:
            if t in m:
                s = m[t].dropna()
                if len(s) >= 13:
                    out[t] = s.iloc[-2] / s.iloc[-13] - 1      # month -12 to month -1
        return out

    def yearly_check(self):
        if self.pending:
            self.buy_pending()
        elif self.last_switch is None or (self.time.date() - self.last_switch).days >= HOLD_DAYS:
            self.rebalance()

    def retry_pending(self):
        if self.pending and self.time.date() > self.last_switch:
            self.buy_pending()

    def buy_pending(self):
        """Day 2 of a switch: buy the new picks with the cash freed by yesterday's sales (retried daily until filled)."""
        allsyms = dict(self.syms); allsyms[CASH] = self.cash
        w = 1.0 / len(self.pending)
        weights = {}
        for t in self.pending:
            weights[t] = weights.get(t, 0.0) + w
        self.set_holdings([PortfolioTarget(allsyms[t], wt) for t, wt in weights.items()])

    def on_order_event(self, e: OrderEvent):
        if e.status == OrderStatus.INVALID:
            self.rejected.append((str(self.time.date()), str(e.symbol.value), e.message))
            self.log(f"REJECTED {self.time.date()} {e.symbol.value}: {e.message} - will retry")
            if self.pending is None and self.held:
                self.pending = list(self.held)          # retry the buy on the next check
        elif e.status == OrderStatus.FILLED and self.pending:
            allsyms = dict(self.syms); allsyms[CASH] = self.cash
            if all(self.portfolio[allsyms[t]].invested for t in set(self.pending)):
                self.pending = None
                self.last_switch = self.time.date()     # count the holding period from the actual buy date

    def rebalance(self):
        mom = self.momentum()
        cash_mom = mom.pop(CASH, 0.0)
        if len(mom) < 3:
            return
        ranked = sorted(mom, key=mom.get, reverse=True)
        picks = ranked[:self.top_n]
        if DUAL:
            # absolute momentum: a pick that can't beat T-bills is replaced by T-bills
            picks = [t if mom[t] > cash_mom else CASH for t in picks]
            mom[CASH] = cash_mom
        allsyms = dict(self.syms); allsyms[CASH] = self.cash
        actually_held = sorted(t for t, sym in allsyms.items() if self.portfolio[sym].invested)
        if picks != self.held or sorted(set(picks)) != actually_held:
            # day 1: sell everything that is no longer picked; day 2 (next check): buy the picks
            for t, sym in allsyms.items():
                if t not in picks and self.portfolio[sym].invested:
                    self.liquidate(sym)
            self.held = picks
            self.pending = picks

        self.last_switch = self.time.date()
        self.picks.append((str(self.time.date()), picks, {t: round(mom[t], 3) for t in picks}))
        self.log(f"{self.time.date()} pick {picks} 12-1 mom " + " ".join(f"{t}:{mom[t]:+.1%}" for t in ranked))

    def on_end_of_algorithm(self):
        if RUN_REPORT:
            self.report()
            return
        changes = sum(1 for i in range(1, len(self.picks)) if self.picks[i][1] != self.picks[i - 1][1])
        self.log(f"===== SECTOR ROTATION SUMMARY ===== RUN {self.run_name} top_n={self.top_n} "
                 f"monthly={RUN_MONTHLY} start_month={START_MONTH} universe={UNIVERSE} dual={DUAL} checks={len(self.picks)} switches={changes}")
        counts = {}
        for _, p, _ in self.picks:
            for t in p:
                counts[t] = counts.get(t, 0) + 1
        self.log(f"times picked: {counts}")
        self.log(f"rejected orders ({len(self.rejected)}): {self.rejected}")

    def report(self):
        """Buy-and-hold for each ETF from its first full year (or 2000) to the end, with worst drawdown."""
        h = self.history(list(self.syms.values()) + [self.spy, self.cash], self.start_date, self.end_date, Resolution.DAILY)
        closes = h["close"].unstack(level=0)
        names = {s: t for t, s in self.syms.items()}
        names[self.spy] = "SPY"; names[self.cash] = CASH
        closes.columns = [names.get(c, str(c)) for c in closes.columns]
        self.log("===== SECTOR BUY-AND-HOLD REPORT (adjusted closes, 2000-2026) =====")
        self.log("ticker,start,end,CAGR,max_drawdown,worst_year,best_year")
        for t in ["SPY"] + SECTORS + [CASH]:
            if t not in closes:
                self.log(f"{t},no data"); continue
            s = closes[t].dropna()
            if len(s) < 260:
                self.log(f"{t},too short"); continue
            yrs = (s.index[-1] - s.index[0]).days / 365.25
            cagr = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
            dd = (s / s.cummax() - 1).min()
            yr = s.resample("YE").last().pct_change().dropna()
            self.log(f"{t},{s.index[0].date()},{s.index[-1].date()},{cagr:.2%},{dd:.1%},"
                     f"{yr.min():.1%} ({yr.idxmin().year}),{yr.max():.1%} ({yr.idxmax().year})")
