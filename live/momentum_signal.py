"""Monthly momentum signal (live version of quantconnect/momentum_qc.py, run B: market filter on new buys).

Same rules as the backtest:
  * Universe: S&P 500 members (live/sp500_members.txt, refreshed monthly).
  * Score = average of the 21-, 63-, 126- and 252-trading-day returns (dividend-adjusted closes).
    Needs 253 closes; stocks without them are skipped (same as QC).
  * SELL (day 1): any holding ranked below 30, or no longer in the universe.
  * MARKET FILTER (new buys only): SPY above its 200-day average AND at most 50% of the universe below its
    own 50-day average. If it fails: still sell, but buy nothing.
  * BUY (day 2): the top-15 ranked names not held, until 15 are held; each = 1/15 of the sleeve.

Prices come from Robinhood get_equity_historicals tool output (interval=day, adjustment_type=all),
saved as JSON files. Run it in the morning of the first trading day, using closes up to the previous day.

Usage:
  python live/momentum_signal.py --is-first-session 2027-01-04        -> yes / no
  python live/momentum_signal.py --prices rh*.txt --asof 2027-01-04 --sleeve 15000 \
      [--holdings NVDA,PLTR,...] [--state-in paper.json] [--state-out paper_new.json] [--out signal.json]
  With --state-in and no --holdings, holdings come from the paper state (the model portfolio).
"""
import argparse, json, re
import numpy as np, pandas as pd

TOP, OUT_RANK, LOOKBACKS = 15, 30, (21, 63, 126, 252)


def load_robinhood(files):
    """Read Robinhood historicals tool output (raw JSON, or the [{type,text}] wrapper the harness saves)."""
    series = {}
    for f in files:
        raw = open(f).read().strip()
        d = json.loads(raw)
        if isinstance(d, list) and d and isinstance(d[0], dict) and 'text' in d[0]:
            d = json.JSONDecoder().raw_decode(d[0]['text'].strip())[0]
        for r in d['data']['results']:
            bars = [b for b in r['bars'] if not b.get('interpolated')]
            if bars:
                s = pd.Series([float(b['close_price']) for b in bars],
                              index=pd.to_datetime([b['begins_at'][:10] for b in bars]))
                series[r['symbol']] = pd.concat([series.get(r['symbol'], pd.Series(dtype=float)), s])
    closes = pd.DataFrame({k: v[~v.index.duplicated()] for k, v in series.items()}).sort_index()
    if 'SPY' in closes:  # keep trading days only (some tickers carry old or odd-dated history)
        closes = closes[closes['SPY'].notna()]
    return closes


def signal(closes, members, holdings, asof):
    """closes: date x symbol; uses only closes strictly before `asof` (the run date)."""
    c = closes[closes.index < pd.Timestamp(asof)].ffill()
    if len(c) < 253:
        raise SystemExit(f"need 253 daily closes before {asof}, have {len(c)}: fetch a longer range")
    last = c.iloc[-1]
    score = {}
    for s in members:
        if s in c and not np.isnan(c[s].iloc[-1]) and not np.isnan(c[s].iloc[-253]):
            score[s] = float(np.mean([c[s].iloc[-1] / c[s].iloc[-1 - k] - 1 for k in LOOKBACKS]))
    ranked = sorted(score, key=score.get, reverse=True)
    rank = {s: i + 1 for i, s in enumerate(ranked)}

    sells = [h for h in holdings if rank.get(h, 10 ** 6) > OUT_RANK]
    keep = [h for h in holdings if h not in sells]

    spy = c['SPY']
    spy_ma200 = float(spy.iloc[-200:].mean())
    univ = [s for s in members if s in c]
    ma50 = c[univ].iloc[-50:].mean()
    below = float((last[univ] < ma50).mean())
    filter_ok = bool(spy.iloc[-1] >= spy_ma200 and below <= 0.5)

    buys = []
    if filter_ok:
        for s in ranked[:TOP]:
            if len(keep) + len(buys) >= TOP:
                break
            if s not in keep:
                buys.append(s)
    missing = sorted(set(members) - set(score))
    return dict(asof=str(asof), data_through=str(c.index[-1].date()), ranked=ranked, rank=rank, score=score,
                sells=sells, keep=keep, buys=buys, filter_ok=filter_ok, spy=float(spy.iloc[-1]),
                spy_ma200=spy_ma200, pct_below_50d=below, n_scored=len(score), missing=missing,
                missing_holdings=[h for h in holdings if h not in score])


def first_session(day):
    """True if `day` is the first NYSE session of its month (exchange_calendars if installed, else weekdays only)."""
    day = pd.Timestamp(day)
    try:
        import exchange_calendars as xc
        cal = xc.get_calendar('XNYS')
        sess = cal.sessions_in_range(day.replace(day=1), day)
        return len(sess) > 0 and sess[0] == day
    except ImportError:
        wd = pd.bdate_range(day.replace(day=1), day)
        return len(wd) > 0 and wd[0] == day and not (day.month == 1 and day.day == 1)


def paper_step(state, sig, closes):
    """Model portfolio: sell at the last close, buy equal slices (1/15 of total value) at the last close.
    state = {"start": date, "start_value": v, "spy_start": px, "cash": c, "pos": {sym: {"sh": n, "px": p, "date": d}}}"""
    last = closes[closes.index < pd.Timestamp(sig['asof'])].ffill().iloc[-1]
    if not state:
        state = dict(start=sig['data_through'], start_value=15000.0, spy_start=float(last['SPY']), cash=15000.0, pos={})
    pos = state['pos']
    for sym in sig['sells']:
        if sym in pos:
            px = float(last.get(sym, np.nan))
            if np.isnan(px):
                px = pos[sym]['px']  # no price (delisted): book at entry and flag in the report
            state['cash'] += pos[sym]['sh'] * px
            del pos[sym]
    value = state['cash'] + sum(p['sh'] * float(last.get(s, p['px'])) for s, p in pos.items())
    for sym in sig['buys']:
        px = float(last[sym]); amt = min(value / TOP, state['cash'])
        sh = round(amt / px, 4)
        if sh > 0:
            pos[sym] = dict(sh=sh, px=round(px, 2), date=sig['asof']); state['cash'] -= sh * px
    state['cash'] = round(state['cash'], 2)
    value = state['cash'] + sum(p['sh'] * float(last.get(s, p['px'])) for s, p in pos.items())
    state['value'] = round(value, 2); state['spy_now'] = float(last['SPY']); state['asof'] = sig['asof']
    return state


def report(sig, sleeve):
    per = sleeve / TOP if sleeve else None
    L = [f"## Momentum signal for {sig['asof']} (closes through {sig['data_through']})", ""]
    L.append(f"**Market filter: {'PASS - new buys allowed' if sig['filter_ok'] else 'FAIL - sell as normal, buy nothing'}**  "
             f"(SPY {sig['spy']:.2f} vs 200-day avg {sig['spy_ma200']:.2f}; {sig['pct_below_50d']:.0%} of S&P 500 below its 50-day avg, limit 50%)")
    L.append(f"Scored {sig['n_scored']} stocks" + (f"; no data for {len(sig['missing'])}: {', '.join(sig['missing'][:15])}" if sig['missing'] else ""))
    if sig['missing_holdings']:
        L.append(f"**Check by hand:** holdings with no data (left the index or ticker changed): {', '.join(sig['missing_holdings'])}")
    L += ["", "**Day 1 - SELL (market or limit near the bid):** " + (", ".join(f"{s} (rank {sig['rank'].get(s, 'n/a')})" for s in sig['sells']) or "nothing")]
    L.append("**Keep:** " + (", ".join(f"{s} ({sig['rank'][s]})" for s in sig['keep']) or "none"))
    b = ", ".join(sig['buys']) or "nothing"
    L.append(f"**Day 2 - BUY (limit near the ask){f', ~${per:,.0f} each' if per else ''}:** {b}")
    L += ["", "Top 30 by score:", "", "| Rank | Ticker | Score |", "|---|---|---|"]
    L += [f"| {i+1} | {s} | {sig['score'][s]:+.1%} |" for i, s in enumerate(sig['ranked'][:30])]
    return "\n".join(L)


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == '--is-first-session':
        print('yes' if first_session(sys.argv[2]) else 'no'); raise SystemExit
    ap = argparse.ArgumentParser()
    ap.add_argument('--prices', nargs='+', required=True)
    ap.add_argument('--asof', required=True)
    ap.add_argument('--holdings', default='')
    ap.add_argument('--members', default='live/sp500_members.txt')
    ap.add_argument('--sleeve', type=float, default=0)
    ap.add_argument('--out')
    ap.add_argument('--state-in', help='paper state JSON from last month (omit for the first month)')
    ap.add_argument('--state-out', help='write the updated paper state JSON here')
    a = ap.parse_args()
    members = [l.strip() for l in open(a.members) if l.strip() and not l.startswith('#')]
    holdings = [h.strip().upper() for h in a.holdings.split(',') if h.strip()]
    closes = load_robinhood(a.prices)
    state = json.load(open(a.state_in)) if a.state_in else None
    if state and not holdings:
        holdings = sorted(state['pos'])
    sig = signal(closes, members, holdings, a.asof)
    print(report(sig, a.sleeve))
    if a.state_out:
        st = paper_step(state, sig, closes)
        json.dump(st, open(a.state_out, 'w'), indent=1)
        r, b = st['value'] / st['start_value'] - 1, st['spy_now'] / st['spy_start'] - 1
        print(f"\n**Paper sleeve** since {st['start']}: ${st['value']:,.0f} ({r:+.1%}) vs SPY {b:+.1%}. "
              f"Holdings after this rebalance: {', '.join(sorted(st['pos']))}. Cash ${st['cash']:,.0f}.")
    if a.out:
        json.dump({k: v for k, v in sig.items() if k not in ('score',)} | {'top30': sig['ranked'][:30]}, open(a.out, 'w'), indent=1)
