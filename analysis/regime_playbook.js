// Defined-risk option structures x regime filters on 30-60 DTE monthly options (2026-12-18).
// Runs inside the QuantConnect page (or node) on the order tags of quantconnect/monthly_chain_logger_qc.py.
// One weekly snapshot (Friday close) per underlying: fixed strike lattice, every standard monthly expiry 0-100 DTE.
//
// Mechanics (stated, not tuned):
//  - Entry and every management check happen at the Friday close (weekly). Exits that a daily trader would take
//    mid-week (50% profit, 2x stop, breach) are taken at the next Friday: stops slip more than with daily checks.
//  - Fill = mid +/- PHI x (ask - bid) per leg per side. PHI 0.5 = natural bid/ask (project standard);
//    the brief's "10-20% of the spread per round trip" is PHI 0.075 (optimistic; reported as a sensitivity).
//  - Fees $0.65 per contract per side + $0.02 regulatory. Expiry settles at intrinsic on the expiry-day close.
//  - Early assignment: a short leg that is in the money with < $0.05 of time value at a weekly check (or, for calls,
//    time value below the last quarterly dividend in an ex-dividend month) is treated as assigned: the whole
//    structure is closed at that point (short leg at intrinsic). Defined risk means the loss stays capped.
//  - Max loss R per structure = worst expiry payoff + fees (verticals, condors, flies); = debit + fees for
//    calendars/diagonals (the long leg outlives the short one). Per-trade results are in R.
//  - Only data known at the entry Friday is used. IV30/IV90 are interpolated from the logged chain (Black-Scholes,
//    no dividends), IV rank = min-max rank of IV30 over the past 52 weeks, VRP = IV30 - realized vol (20 days).
//  - FOMC decision dates 2021-2026 from federalreserve.gov (fetched 2026-12-18); 2010-2020 from memory (not fetched).
'use strict';
const PB = {};
(function (PB) {
  const CFG = PB.CFG = {phi: 0.5, fee: 0.67, start: 50000, risk: 0.01, maxOpen: 0.05, maxPerSym: 0.02};
  const RATES = PB.RATES = {2010: .001, 2011: .001, 2012: .001, 2013: .001, 2014: .001, 2015: .002, 2016: .005, 2017: .01, 2018: .02,
    2019: .02, 2020: .005, 2021: .001, 2022: .02, 2023: .05, 2024: .05, 2025: .043, 2026: .038};
  const FOMC = PB.FOMC = ['2010-01-27', '2010-03-16', '2010-04-28', '2010-06-23', '2010-08-10', '2010-09-21', '2010-11-03', '2010-12-14',
    '2011-01-26', '2011-03-15', '2011-04-27', '2011-06-22', '2011-08-09', '2011-09-21', '2011-11-02', '2011-12-13',
    '2012-01-25', '2012-03-13', '2012-04-25', '2012-06-20', '2012-08-01', '2012-09-13', '2012-10-24', '2012-12-12',
    '2013-01-30', '2013-03-20', '2013-05-01', '2013-06-19', '2013-07-31', '2013-09-18', '2013-10-30', '2013-12-18',
    '2014-01-29', '2014-03-19', '2014-04-30', '2014-06-18', '2014-07-30', '2014-09-17', '2014-10-29', '2014-12-17',
    '2015-01-28', '2015-03-18', '2015-04-29', '2015-06-17', '2015-07-29', '2015-09-17', '2015-10-28', '2015-12-16',
    '2016-01-27', '2016-03-16', '2016-04-27', '2016-06-15', '2016-07-27', '2016-09-21', '2016-11-02', '2016-12-14',
    '2017-02-01', '2017-03-15', '2017-05-03', '2017-06-14', '2017-07-26', '2017-09-20', '2017-11-01', '2017-12-13',
    '2018-01-31', '2018-03-21', '2018-05-02', '2018-06-13', '2018-08-01', '2018-09-26', '2018-11-08', '2018-12-19',
    '2019-01-30', '2019-03-20', '2019-05-01', '2019-06-19', '2019-07-31', '2019-09-18', '2019-10-30', '2019-12-11',
    '2020-01-29', '2020-03-03', '2020-03-15', '2020-04-29', '2020-06-10', '2020-07-29', '2020-09-16', '2020-11-05', '2020-12-16',
    '2021-01-27', '2021-03-17', '2021-04-28', '2021-06-16', '2021-07-28', '2021-09-22', '2021-11-03', '2021-12-15',
    '2022-01-26', '2022-03-16', '2022-05-04', '2022-06-15', '2022-07-27', '2022-09-21', '2022-11-02', '2022-12-14',
    '2023-02-01', '2023-03-22', '2023-05-03', '2023-06-14', '2023-07-26', '2023-09-20', '2023-11-01', '2023-12-13',
    '2024-01-31', '2024-03-20', '2024-05-01', '2024-06-12', '2024-07-31', '2024-09-18', '2024-11-07', '2024-12-18',
    '2025-01-29', '2025-03-19', '2025-05-07', '2025-06-18', '2025-07-30', '2025-09-17', '2025-10-29', '2025-12-10',
    '2026-01-28', '2026-03-18', '2026-04-29', '2026-06-17', '2026-07-29', '2026-09-16', '2026-10-28', '2026-12-09'];

  // ---------- math ----------
  const mean = PB.mean = a => a.reduce((x, y) => x + y, 0) / a.length;
  const sdv = PB.sdv = a => { if (a.length < 2) return NaN; const m = mean(a); return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / (a.length - 1)); };
  const days = (a, b) => (Date.parse(b) - Date.parse(a)) / 864e5;
  const ncdf = x => { const t = 1 / (1 + 0.2316419 * Math.abs(x)); const d = 0.3989423 * Math.exp(-x * x / 2);
    const p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; };
  function bs(S, K, T, r, v, right) {
    if (T <= 0 || v <= 0) return Math.max(right === 'C' ? S - K : K - S, 0);
    const sq = v * Math.sqrt(T), d1 = (Math.log(S / K) + (r + v * v / 2) * T) / sq, d2 = d1 - sq;
    return right === 'C' ? S * ncdf(d1) - K * Math.exp(-r * T) * ncdf(d2) : K * Math.exp(-r * T) * ncdf(-d2) - S * ncdf(-d1);
  }
  function bsDelta(S, K, T, r, v, right) {
    if (T <= 0 || v <= 0) return right === 'C' ? (S > K ? 1 : 0) : (S < K ? -1 : 0);
    const d1 = (Math.log(S / K) + (r + v * v / 2) * T) / (v * Math.sqrt(T));
    return right === 'C' ? ncdf(d1) : ncdf(d1) - 1;
  }
  function iv(px, S, K, T, r, right) {
    const intr = Math.max(right === 'C' ? S - K * Math.exp(-r * T) : K * Math.exp(-r * T) - S, 0);
    if (!(px > intr + 1e-4) || T <= 0) return null;
    let lo = 0.01, hi = 3;
    if (bs(S, K, T, r, hi, right) < px) return null;
    for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (bs(S, K, T, r, m, right) > px) hi = m; else lo = m; }
    return (lo + hi) / 2;
  }
  PB.bs = bs; PB.iv = iv; PB.bsDelta = bsDelta;
  const rate = d => RATES[+d.slice(0, 4)] ?? 0.03;

  // ---------- parse ----------
  // tag formats: see quantconnect/monthly_chain_logger_qc.py (dates yymmdd, quotes in base-36 cents, 200-char chunks)
  const ymd = x => `20${x.slice(0, 2)}-${x.slice(2, 4)}-${x.slice(4, 6)}`;
  PB.parse = function (tags) {
    const D = {};
    for (const t of tags) {
      const f = t.split(',');
      const sym = f[2], d = ymd(f[1]);
      const u = (D[sym] ||= {sym, wk: new Map(), closes: new Map(), divs: []});
      const w = u.wk.get(d) || {d, ex: {}};
      u.wk.set(d, w);
      if (f[0] === 'H') {
        w.S = +f[3]; w.vix = +f[4]; w.v3 = +f[5]; w.div = +f[6];
        if (w.div > 0) u.divs.push([d, w.div]);
        const yr = +d.slice(0, 4), mo = +d.slice(5, 7);
        for (const x of (f[7] || '').split(';')) { if (!x || !x.includes(':')) continue; const [md, px] = x.split(':'); if (!(+px > 0) || md.length !== 4) continue; const m = +md.slice(0, 2);
          const y = m > mo ? yr - 1 : yr; u.closes.set(`${y}-${md.slice(0, 2)}-${md.slice(2, 4)}`, +px); }
      } else if (f[0] === 'Q') {
        const e = ymd(f[3]), R = f[4], k0 = +f[5], st = +f[6];
        const ex = (w.ex[e] ||= {step: st, P: new Map(), C: new Map()});
        for (let j = 7; j < f.length; j++) { if (!f[j]) continue; const [b, a] = f[j].split(':'); if (a === undefined) continue;
          ex[R].set(+(k0 + (j - 7) * st).toFixed(4), [parseInt(b, 36) / 100, parseInt(a, 36) / 100]); }
      }
    }
    for (const u of Object.values(D)) {
      u.weeks = [...u.wk.values()].filter(w => w.S > 0).sort((a, b) => a.d < b.d ? -1 : 1);
      delete u.wk;
      u.cd = [...u.closes.keys()].sort(); u.cv = u.cd.map(k => u.closes.get(k));
      u.weeks.forEach((w, i) => w.i = i);
    }
    return D;
  };
  // close on or before date
  function closeOn(u, d) { let lo = 0, hi = u.cd.length - 1, ans = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (u.cd[m] <= d) { ans = m; lo = m + 1; } else hi = m - 1; } return ans < 0 ? null : u.cv[ans]; }
  function closeIdx(u, d) { let lo = 0, hi = u.cd.length - 1, ans = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (u.cd[m] <= d) { ans = m; lo = m + 1; } else hi = m - 1; } return ans; }
  PB.closeOn = closeOn;

  // ---------- features ----------
  function atmIV(w, e, S) {
    const b = w.ex[e]; if (!b) return null;
    const T = days(w.d, e) / 365; if (T < 5 / 365) return null;
    let best = null; for (const k of b.P.keys()) if (b.C.has(k) && (best === null || Math.abs(k - S) < Math.abs(best - S))) best = k;
    if (best === null || Math.abs(best / S - 1) > 0.03) return null;
    const r = rate(w.d), vs = [];
    for (const R of ['P', 'C']) { const [bi, as] = b[R].get(best); if (bi > 0) { const v = iv((bi + as) / 2, S, best, T, r, R); if (v) vs.push(v); } }
    return vs.length ? mean(vs) : null;
  }
  function legIV(w, e, R, k, S) {
    const q = w.ex[e]?.[R]?.get(k); if (!q || !(q[0] > 0)) return null;
    return iv((q[0] + q[1]) / 2, S, k, days(w.d, e) / 365, rate(w.d), R);
  }
  PB.features = function (u) {
    const hist = [];
    for (const w of u.weeks) {
      const S = w.S, f = (w.f = {});
      const ci = closeIdx(u, w.d);
      if (ci >= 199) { let s = 0; for (let j = ci - 199; j <= ci; j++) s += u.cv[j]; f.sma200 = s / 200; f.trend = S > f.sma200 ? 'up' : 'down'; }
      if (ci >= 5) f.ret5 = S / u.cv[ci - 5] - 1;
      for (const n of [10, 20]) if (ci >= n) { const rs = []; for (let j = ci - n + 1; j <= ci; j++) rs.push(Math.log(u.cv[j] / u.cv[j - 1])); f['rv' + n] = Math.sqrt(rs.reduce((a, x) => a + x * x, 0) / n * 252); }
      // IV term structure from the chain: total variance interpolation to 30 and 90 days
      const pts = Object.keys(w.ex).map(e => [days(w.d, e), atmIV(w, e, S)]).filter(p => p[1] && p[0] >= 7).sort((a, b) => a[0] - b[0]);
      const at = t => { if (!pts.length) return null; if (t <= pts[0][0]) return pts[0][1]; const L = pts[pts.length - 1]; if (t >= L[0]) return L[1];
        for (let j = 1; j < pts.length; j++) if (pts[j][0] >= t) { const [t0, v0] = pts[j - 1], [t1, v1] = pts[j]; const tv = v0 * v0 * t0 + (v1 * v1 * t1 - v0 * v0 * t0) * (t - t0) / (t1 - t0); return Math.sqrt(Math.max(tv, 1e-8) / t); } };
      f.iv30 = at(30); f.iv90 = pts.length && pts[pts.length - 1][0] >= 60 ? at(90) : null;
      if (f.iv30 && f.iv90) f.term = f.iv30 > f.iv90 ? 'backw' : 'contango';
      if (u.sym === 'SPY' && w.vix > 0 && w.v3 > 0) f.vixTerm = w.vix > w.v3 ? 'backw' : 'contango';
      if (f.iv30 && f.rv20) { f.vrp = f.iv30 - f.rv20; f.vrpSign = f.vrp > 0 ? 'pos' : 'neg'; }
      const past = hist.slice(-52);
      if (f.iv30 && past.length >= 26) {
        const lo = Math.min(...past), hi = Math.max(...past);
        f.ivr = hi > lo ? Math.max(0, Math.min(100, (f.iv30 - lo) / (hi - lo) * 100)) : 50;
        f.ivp = past.filter(x => x < f.iv30).length / past.length * 100;
        f.ivrBand = f.ivr < 30 ? 'low' : f.ivr < 60 ? 'mid' : 'high';
        f.ivMin52 = lo;
      }
      if (f.iv30) hist.push(f.iv30);
      // put skew at ~30-45 DTE: IV of the ~25-delta put minus the ~25-delta call (by moneyness proxy +-5%)
      const e45 = pickExpiry(w, 30, 20, 50);
      if (e45) { const b = w.ex[e45]; const kp = nearestK(b.P, S * 0.95), kc = nearestK(b.C, S * 1.05);
        const vp = kp && legIV(w, e45, 'P', kp, S), vc = kc && legIV(w, e45, 'C', kc, S); if (vp && vc) f.skew = vp - vc; }
    }
    // skew rank over the past 52 weeks
    const sk = [];
    for (const w of u.weeks) { const p = sk.slice(-52); if (w.f.skew != null && p.length >= 26) w.f.skewRich = p.filter(x => x < w.f.skew).length / p.length >= 2 / 3; if (w.f.skew != null) sk.push(w.f.skew); }
  };

  // ---------- chain helpers ----------
  function pickExpiry(w, target, lo, hi) { let best = null; for (const e of Object.keys(w.ex)) { const t = days(w.d, e); if (t < lo || t > hi) continue; if (best === null || Math.abs(t - target) < Math.abs(days(w.d, best) - target)) best = e; } return best; }
  function nearestK(m, x) { let b = null; for (const k of m.keys()) if (b === null || Math.abs(k - x) < Math.abs(b - x)) b = k; return b; }
  function kByDelta(w, e, R, target, S) {
    const b = w.ex[e]?.[R]; if (!b) return null; const T = days(w.d, e) / 365, r = rate(w.d);
    let best = null, bd = 9;
    for (const [k, [bi, as]] of b) { if (!(bi > 0)) continue; const v = iv((bi + as) / 2, S, k, T, r, R); if (!v) continue;
      const dl = Math.abs(bsDelta(S, k, T, r, v, R)); if (Math.abs(dl - target) < bd) { bd = Math.abs(dl - target); best = k; } }
    return bd < 0.08 ? best : null;
  }
  function kByMoney(w, e, R, m, S, tol = 0.01) { const b = w.ex[e]?.[R]; if (!b) return null; const k = nearestK(b, S * (1 + m)); return k !== null && Math.abs(k / S - 1 - m) <= tol ? k : null; }
  PB.kByDelta = kByDelta; PB.pickExpiry = pickExpiry;

  // ---------- strategies ----------
  // Each builder(w, S, f, P) returns {legs: [{e, R, k, q}], kind: 'credit'|'debit', side: 'bull'|'bear'|'neutral'} or null.
  // P = variant params.
  const vert = (w, e, R, kShort, kLong) => (kShort && kLong && kShort !== kLong) ? [{e, R, k: kShort, q: -1}, {e, R, k: kLong, q: 1}] : null;
  const B = PB.BUILDERS = {
    BullPut(w, S, f, P) { const e = pickExpiry(w, P.dte, P.dte - 14, P.dte + 14); if (!e) return null; const ks = kByDelta(w, e, 'P', P.d, S); if (!ks) return null;
      const kl = nearestK(w.ex[e].P, ks - S * P.wid); if (!kl || kl >= ks) return null; const legs = vert(w, e, 'P', ks, kl); return legs && {legs, kind: 'credit', side: 'bull'}; },
    BearCall(w, S, f, P) { const e = pickExpiry(w, P.dte, P.dte - 14, P.dte + 14); if (!e) return null; const ks = kByDelta(w, e, 'C', P.d, S); if (!ks) return null;
      const kl = nearestK(w.ex[e].C, ks + S * P.wid); if (!kl || kl <= ks) return null; const legs = vert(w, e, 'C', ks, kl); return legs && {legs, kind: 'credit', side: 'bear'}; },
    Condor(w, S, f, P) { const a = B.BullPut(w, S, f, P), b = B.BearCall(w, S, f, P); if (!a || !b || a.legs[0].e !== b.legs[0].e) return null; return {legs: [...a.legs, ...b.legs], kind: 'credit', side: 'neutral'}; },
    IronFly(w, S, f, P) { const e = pickExpiry(w, P.dte, P.dte - 14, P.dte + 14); if (!e) return null; const b = w.ex[e];
      let k0 = null; for (const k of b.P.keys()) if (b.C.has(k) && (k0 === null || Math.abs(k - S) < Math.abs(k0 - S))) k0 = k; if (!k0) return null;
      const kp = nearestK(b.P, k0 - S * P.wid), kc = nearestK(b.C, k0 + S * P.wid); if (!kp || !kc || kp >= k0 || kc <= k0) return null;
      return {legs: [{e, R: 'P', k: k0, q: -1}, {e, R: 'C', k: k0, q: -1}, {e, R: 'P', k: kp, q: 1}, {e, R: 'C', k: kc, q: 1}], kind: 'credit', side: 'neutral'}; },
    // broken-wing condor: put side wider (more credit from rich skew), call side narrower
    BWCondor(w, S, f, P) { const p = B.BullPut(w, S, f, {...P, wid: P.wid}), c = B.BearCall(w, S, f, {...P, wid: P.wid / 2}); if (!p || !c || p.legs[0].e !== c.legs[0].e) return null;
      return {legs: [...p.legs, ...c.legs], kind: 'credit', side: 'neutral'}; },
    // put spread after a sharp drop (5-day return below -2%), 1%->(1+wid)% below spot
    SelloffPut(w, S, f, P) { if (!(f.ret5 < -0.02)) return null; const e = pickExpiry(w, P.dte, P.dte - 10, P.dte + 10); if (!e) return null;
      const ks = kByMoney(w, e, 'P', -0.01, S), kl = kByMoney(w, e, 'P', -0.01 - P.wid, S); const legs = vert(w, e, 'P', ks, kl); return legs && {legs, kind: 'credit', side: 'bull'}; },
    BullCall(w, S, f, P) { const e = pickExpiry(w, P.dte, P.dte - 14, P.dte + 14); if (!e) return null; const kl = kByDelta(w, e, 'C', P.dl, S), ks = kByDelta(w, e, 'C', P.ds, S);
      if (!kl || !ks || ks <= kl) return null; return {legs: [{e, R: 'C', k: kl, q: 1}, {e, R: 'C', k: ks, q: -1}], kind: 'debit', side: 'bull'}; },
    BearPut(w, S, f, P) { const e = pickExpiry(w, P.dte, P.dte - 14, P.dte + 14); if (!e) return null; const kl = kByDelta(w, e, 'P', P.dl, S), ks = kByDelta(w, e, 'P', P.ds, S);
      if (!kl || !ks || ks >= kl) return null; return {legs: [{e, R: 'P', k: kl, q: 1}, {e, R: 'P', k: ks, q: -1}], kind: 'debit', side: 'bear'}; },
    // diagonal (PMCC-style): long ~75-delta call in the farthest monthly 70-100 DTE, short ~30-delta call ~30 DTE (rolled)
    Diagonal(w, S, f, P) { const eL = pickExpiry(w, 95, 70, 100), eS = pickExpiry(w, 30, 21, 45); if (!eL || !eS || eL <= eS) return null;
      const kl = kByDelta(w, eL, 'C', 0.75, S), ks = kByDelta(w, eS, 'C', 0.30, S); if (!kl || !ks || ks <= kl) return null;
      return {legs: [{e: eL, R: 'C', k: kl, q: 1}, {e: eS, R: 'C', k: ks, q: -1}], kind: 'diag', side: 'bull'}; },
    Calendar(w, S, f, P) { const eS = pickExpiry(w, 30, 21, 40); if (!eS) return null; const eL = Object.keys(w.ex).filter(e => days(eS, e) >= 25 && days(eS, e) <= 40).sort()[0]; if (!eL) return null;
      const bS = w.ex[eS].C, bL = w.ex[eL].C; let k = null; for (const kk of bS.keys()) if (bL.has(kk) && (k === null || Math.abs(kk - S) < Math.abs(k - S))) k = kk; if (!k || Math.abs(k / S - 1) > 0.01) return null;
      return {legs: [{e: eS, R: 'C', k, q: -1}, {e: eL, R: 'C', k, q: 1}], kind: 'cal', side: 'neutral'}; },
    // long strangle before FOMC: entered on the Friday 14-28 days before a decision, exit the Friday after it
    FomcStrangle(w, S, f, P) { const nx = FOMC.find(x => x > w.d); if (!nx) return null; const dt = days(w.d, nx); if (dt < 14 || dt > 28) return null;
      const e = pickExpiry(w, 45, 30, 60); if (!e || e <= nx) return null; const kp = kByDelta(w, e, 'P', 0.20, S), kc = kByDelta(w, e, 'C', 0.20, S); if (!kp || !kc) return null;
      return {legs: [{e, R: 'P', k: kp, q: 1}, {e, R: 'C', k: kc, q: 1}], kind: 'long', side: 'neutral', exitAfter: nx}; },
    // long straddle when 20-day realized vol is below the 1-year low of IV30
    VolBreakout(w, S, f, P) { if (!(f.rv20 && f.ivMin52 && f.rv20 < f.ivMin52)) return null; const e = pickExpiry(w, 45, 30, 60); if (!e) return null; const b = w.ex[e];
      let k = null; for (const kk of b.P.keys()) if (b.C.has(kk) && (k === null || Math.abs(kk - S) < Math.abs(k - S))) k = kk; if (!k) return null;
      return {legs: [{e, R: 'P', k, q: 1}, {e, R: 'C', k, q: 1}], kind: 'long', side: 'neutral', ivEntry: f.iv30}; },
    // hedge overlay: long put spread 5%->15% below, ~60 DTE, every 4th week
    HedgePutSpread(w, S, f, P) { if (w.i % 4 !== 0) return null; const e = pickExpiry(w, 60, 45, 75); if (!e) return null; const kl = kByMoney(w, e, 'P', -0.05, S, 0.015), ks = kByMoney(w, e, 'P', -0.15, S, 0.02);
      if (!kl || !ks || ks >= kl) return null; return {legs: [{e, R: 'P', k: kl, q: 1}, {e, R: 'P', k: ks, q: -1}], kind: 'debit', side: 'bear'}; },
  };

  // ---------- pricing a position on a week ----------
  // a strike that drifted outside the logged lattice (-25%..+15% of spot) gets a synthetic quote: far OTM = 0/0.05,
  // deep ITM = intrinsic/intrinsic+0.10 (the lattice is wide enough that this only happens after large moves)
  function legQuote(w, l) {
    const b = w.ex[l.e]?.[l.R]; if (!b) return null; const q = b.get(l.k); if (q) return q;
    if (!b.size) return null; let lo = Infinity, hi = -Infinity; for (const k of b.keys()) { if (k < lo) lo = k; if (k > hi) hi = k; }
    if (l.k > lo && l.k < hi) return null; // inside the lattice but missing (step change or no quote)
    const intr = Math.max(l.R === 'C' ? w.S - l.k : l.k - w.S, 0);
    return intr > 0 ? [intr, intr + 0.10] : [0, 0.05];
  }
  const intrinsic = (l, S) => Math.max(l.R === 'C' ? S - l.k : l.k - S, 0);
  // proceeds per unit (x100 not applied) to OPEN (negative = we pay) / CLOSE (positive = we receive) with PHI slippage
  function fill(q, bid, ask, opening, phi) { const mid = (bid + ask) / 2, w = (ask - bid) * phi; const buy = opening ? q > 0 : q < 0; return buy ? -(mid + w) : Math.max(mid - w, 0); }
  function openCost(w, legs, phi) { // returns net paid (debit > 0) or null if a leg is unquoted/unsellable
    let net = 0; for (const l of legs) { const q = legQuote(w, l); if (!q || !(q[1] > 0)) return null; if (l.q < 0 && !(q[0] > 0)) return null; net -= Math.abs(l.q) * fill(l.q, q[0], q[1], true, phi); } return net; }
  function midValue(w, legs, S) { // value of position at mid (what it is worth to us), null if a leg is unmarked
    let v = 0; for (const l of legs) { if (days(w.d, l.e) <= 0) { v += l.q * intrinsic(l, S); continue; } const q = legQuote(w, l); if (!q) return null; v += l.q * (q[0] + q[1]) / 2; } return v; }
  function closeProceeds(w, legs, S, phi) {
    let v = 0; for (const l of legs) { if (days(w.d, l.e) <= 0) { v += l.q * intrinsic(l, S); continue; } const q = legQuote(w, l); if (!q) return null;
      v += Math.abs(l.q) * (l.q > 0 ? fill(1, q[0], q[1], false, phi) /* sell long */ : -(((q[0] + q[1]) / 2) + (q[1] - q[0]) * phi) /* buy back short */); } return v; }
  function expiryPayoff(legs, S) { return legs.reduce((a, l) => a + l.q * intrinsic(l, S), 0); }
  function maxLossAtExpiry(legs, debit) {
    const ks = legs.map(l => l.k), pts = [0, ...ks, Math.max(...ks) * 3];
    const pay = pts.map(S => expiryPayoff(legs, S) - debit);
    if (expiryPayoff(legs, Math.max(...ks) * 6) - expiryPayoff(legs, Math.max(...ks) * 3) < -1e-9) return null; // unbounded
    return -Math.min(...pay);
  }

  // ---------- run one strategy variant on one underlying: every eligible week enters (overlapping) ----------
  // X = exit params {tp, stop, dte21, brk, hold}
  PB.runVariant = function (u, name, P, X, filt, phi = CFG.phi) {
    const build = B[name], out = [];
    const nlegsFee = legs => legs.reduce((a, l) => a + Math.abs(l.q), 0) * CFG.fee;
    for (let i = 0; i < u.weeks.length; i++) {
      const w = u.weeks[i], S = w.S, f = w.f; if (!f) continue;
      if (filt && !filt(f, w, name)) continue;
      const pos = build(w, S, f, P); if (!pos) continue;
      if (filt && filt.side && !filt.side(pos.side, f)) continue;
      const debit = openCost(w, pos.legs, phi); if (debit === null) continue;
      let R;
      const sameExp = pos.legs.every(l => l.e === pos.legs[0].e);
      if (sameExp) { const ml = maxLossAtExpiry(pos.legs, debit); if (ml === null) continue; R = ml * 100 + 2 * nlegsFee(pos.legs); }
      else R = Math.max(debit, 0) * 100 + 2 * nlegsFee(pos.legs);
      if (!(R > 5)) continue;
      const credit = -debit; // > 0 for credit structures
      const exp0 = pos.legs.reduce((a, l) => l.e < a ? l.e : a, '9999');
      // planned last day (for event blackout)
      const plannedExit = X.dte21 ? new Date(Date.parse(exp0) - 21 * 864e5).toISOString().slice(0, 10) : exp0;
      if (filt && filt.blackout && FOMC.some(x => x > w.d && x <= plannedExit)) continue;
      // walk forward week by week
      let pnl = null, exitD = null, why = null, legs = pos.legs.map(l => ({...l})), cash = -debit * 100 - nlegsFee(legs), rolls = 0, marks = [], miss = 0;
      const maxGain = sameExp ? Math.max(...[0, ...legs.map(l => l.k), Math.max(...legs.map(l => l.k)) * 3].map(s => expiryPayoff(legs, s))) - debit : null;
      for (let j = i + 1; j < u.weeks.length && pnl === null; j++) {
        const wj = u.weeks[j], Sj = wj.S;
        const first = legs.reduce((a, l) => l.e < a ? l.e : a, '9999');
        // an expiry passed since the last check: settle expired legs at intrinsic on the expiry-day close
        for (const l of legs) if (l.e <= wj.d && !l.done) { const Se = closeOn(u, l.e); cash += l.q * intrinsic(l, Se) * 100; l.done = true; }
        const live = legs.filter(l => !l.done);
        if (!live.length) { pnl = cash; exitD = first; why = 'expiry'; break; }
        if (pos.kind === 'cal' && live.length < legs.length) { const pr = closeProceeds(wj, live, Sj, phi); if (pr === null) { miss++; continue; } pnl = cash + pr * 100 - nlegsFee(live); exitD = wj.d; why = 'front expired'; break; }
        if (pos.kind === 'diag' && live.length < legs.length) {
          // short expired: roll a new ~30-delta short call while the long has > 21 days left, else close
          const L = live[0];
          if (days(wj.d, L.e) > 35) { const eS = pickExpiry(wj, 30, 14, Math.min(45, days(wj.d, L.e) - 7)); const ks = eS && kByDelta(wj, eS, 'C', 0.30, Sj);
            if (eS && ks && ks > L.k) { const q = legQuote(wj, {e: eS, R: 'C', k: ks}); if (q && q[0] > 0) { const sh = {e: eS, R: 'C', k: ks, q: -1}; cash += fill(-1, q[0], q[1], true, phi) * 100 - CFG.fee; legs = [L, sh]; rolls++; continue; } } }
          const pr = closeProceeds(wj, live, Sj, phi); if (pr === null) { miss++; continue; } pnl = cash + pr * 100 - nlegsFee(live); exitD = wj.d; why = 'long leg done'; break;
        }
        const mv = midValue(wj, live, Sj);
        if (mv === null) { miss++; continue; }
        marks.push([wj.d, cash + mv * 100]);
        const dte = days(wj.d, first);
        let exit = null;
        // early assignment check on short legs
        for (const l of live) if (l.q < 0) { const q = legQuote(wj, l); if (!q) continue; const intr = intrinsic(l, Sj); const tv = (q[0] + q[1]) / 2 - intr;
          const lastDiv = u.divs.length ? u.divs[u.divs.length - 1][1] : 0; const exMonth = [3, 6, 9, 12].includes(+wj.d.slice(5, 7)) && +wj.d.slice(8, 10) <= 21;
          if (intr > 0 && (tv < 0.05 || (l.R === 'C' && exMonth && tv < lastDiv))) exit = 'assigned'; }
        if (!exit && pos.exitAfter && wj.d > pos.exitAfter) exit = 'event passed';
        if (!exit && pos.ivEntry && wj.f?.rv20 > pos.ivEntry) exit = 'rv above entry iv';
        if (!exit && pos.kind === 'credit') {
          const cost = -mv; // to buy back
          if (X.tp && cost <= (1 - X.tp) * credit) exit = 'profit';
          else if (X.stop && cost >= X.stop * credit) exit = 'stop';
          else if (X.brk && live.some(l => l.q < 0 && (l.R === 'P' ? Sj < l.k * (1 - X.brk) : Sj > l.k * (1 + X.brk)))) exit = 'breach';
        } else if (!exit && (pos.kind === 'debit' || pos.kind === 'long' || pos.kind === 'cal')) {
          if (X.tp && pos.kind === 'debit' && maxGain > 0 && mv - debit >= X.tp * maxGain) exit = 'profit';
          if (X.tp && pos.kind !== 'debit' && mv >= (1 + X.tp) * debit) exit = 'profit';
        }
        if (!exit && X.dte21 && dte <= 24 && pos.kind !== 'diag') exit = 'dte21';
        if (exit) {
          let pr;
          if (exit === 'assigned') { pr = 0; for (const l of live) { if (l.q < 0) { pr += l.q * intrinsic(l, Sj); } else { const q = legQuote(wj, l); pr += q ? Math.abs(l.q) * fill(1, q[0], q[1], false, phi) : intrinsic(l, Sj); } } }
          else pr = closeProceeds(wj, live, Sj, phi);
          if (pr === null) { miss++; continue; }
          pnl = cash + pr * 100 - (exit === 'assigned' ? live.filter(l => l.q > 0).length * CFG.fee : nlegsFee(live)); exitD = wj.d; why = exit;
        }
      }
      if (pnl === null) continue; // ran off the end of the data
      // defined risk: a loss can't exceed R except through fills beyond the structure's value; cap and count
      const capped = pnl < -R * 1.0001; if (capped) pnl = -R;
      out.push({sym: u.sym, d: w.d, exitD, why, R, pnl, r: pnl / R, credit: credit * 100, capped, rolls, miss, marks, side: pos.side, f});
    }
    return out;
  };

  // ---------- stats ----------
  PB.stats = function (tr) {
    const xs = tr.map(t => t.r), n = xs.length; if (n < 2) return {n};
    const hold = mean(tr.map(t => days(t.d, t.exitD))) / 7; // weeks held; entries are weekly so overlap ~ hold
    const ovl = Math.max(1, hold);
    const mu = mean(xs), sd = sdv(xs), ci = 1.96 * sd / Math.sqrt(n / ovl);
    const wins = xs.filter(x => x > 0), loss = xs.filter(x => x <= 0);
    const be = loss.length && wins.length ? -mean(loss) / (mean(wins) - mean(loss)) : null;
    const h1 = tr.filter(t => t.d < '2018').map(t => t.r), h2 = tr.filter(t => t.d >= '2018').map(t => t.r);
    const is = tr.filter(t => t.d < '2017').map(t => t.r), oos = tr.filter(t => t.d >= '2017').map(t => t.r);
    const byY = {}; for (const t of tr) byY[t.d.slice(0, 4)] = (byY[t.d.slice(0, 4)] || []).concat(t.r);
    const ysum = Object.fromEntries(Object.entries(byY).map(([y, a]) => [y, +a.reduce((p, q) => p + q, 0).toFixed(2)]));
    const ys = Object.values(ysum).sort((a, b) => b - a), nY = Object.keys(ysum).length;
    const why = {}; for (const t of tr) why[t.why] = (why[t.why] || 0) + 1;
    return {n, mu: +mu.toFixed(4), ci: +ci.toFixed(4), win: +(wins.length / n).toFixed(3), be: be && +be.toFixed(3), avgW: wins.length ? +mean(wins).toFixed(3) : null, avgL: loss.length ? +mean(loss).toFixed(3) : null,
      h1: h1.length ? +mean(h1).toFixed(4) : null, h2: h2.length ? +mean(h2).toFixed(4) : null, is: is.length ? [is.length, +mean(is).toFixed(4)] : null, oos: oos.length ? [oos.length, +mean(oos).toFixed(4)] : null,
      Ryr: +(ys.reduce((a, b) => a + b, 0) / nY).toFixed(2), Ryr_wo3: +(ys.slice(3).reduce((a, b) => a + b, 0) / Math.max(1, nY - 3)).toFixed(2),
      y: ysum, hold: +hold.toFixed(1), capped: tr.filter(t => t.capped).length, miss: tr.reduce((a, t) => a + t.miss, 0), why, worst: +Math.min(...xs).toFixed(2), avgR: +mean(tr.map(t => t.R)).toFixed(0)};
  };

  // ---------- filters ----------
  const sideOK = {with: (side, f) => side === 'neutral' || (side === 'bull' ? f.trend === 'up' : f.trend === 'down'), against: (side, f) => side === 'neutral' || (side === 'bull' ? f.trend === 'down' : f.trend === 'up')};
  PB.makeFilter = function (spec) {
    // spec: {trend: with|against|up|down, ivr: low|mid|high|gt70, vrp: pos|neg, term: contango|backw, blackout: true, skewRich: true}
    const fn = (f) => {
      if (spec.ivr) { if (f.ivr == null) return false; if (spec.ivr === 'gt70' ? f.ivr <= 70 : f.ivrBand !== spec.ivr) return false; }
      if (spec.vrp && f.vrpSign !== spec.vrp) return false;
      if (spec.term && f.term !== spec.term) return false;
      if (spec.trend === 'up' || spec.trend === 'down') { if (f.trend !== spec.trend) return false; }
      if ((spec.trend === 'with' || spec.trend === 'against') && !f.trend) return false;
      if (spec.skewRich && !f.skewRich) return false;
      return true;
    };
    if (spec.trend === 'with' || spec.trend === 'against') fn.side = sideOK[spec.trend];
    fn.blackout = !!spec.blackout;
    fn.label = Object.entries(spec).map(([k, v]) => v === true ? k : `${k}=${v}`).join(' ') || 'none';
    return fn;
  };
  PB.FILTERS = [{}, {trend: 'with'}, {trend: 'against'}, {ivr: 'low'}, {ivr: 'mid'}, {ivr: 'high'}, {vrp: 'pos'}, {vrp: 'neg'}, {term: 'contango'}, {term: 'backw'}, {blackout: true},
    {trend: 'with', vrp: 'pos'}, {trend: 'with', vrp: 'pos', term: 'contango'}, {trend: 'with', ivr: 'high'}, {trend: 'with', vrp: 'pos', blackout: true}];

  // ---------- strategy catalogue: base spec, variants, exits ----------
  const EX_CREDIT = {tp: 0.5, stop: 2, dte21: true}, EX_HOLD = {};
  PB.CATALOG = {
    BullPut: {vars: [{d: .30, wid: .05, dte: 45}, {d: .16, wid: .05, dte: 45}, {d: .30, wid: .10, dte: 45}, {d: .16, wid: .10, dte: 45}, {d: .30, wid: .05, dte: 30}], exits: [EX_CREDIT, {tp: .5, dte21: true}, EX_HOLD]},
    BearCall: {vars: [{d: .30, wid: .05, dte: 45}, {d: .16, wid: .05, dte: 45}, {d: .30, wid: .10, dte: 45}, {d: .16, wid: .10, dte: 45}, {d: .30, wid: .05, dte: 30}], exits: [EX_CREDIT, {tp: .5, dte21: true}, EX_HOLD]},
    Condor: {vars: [{d: .16, wid: .05, dte: 45}, {d: .16, wid: .03, dte: 45}, {d: .10, wid: .05, dte: 45}], exits: [{...EX_CREDIT, brk: 0.01}, EX_CREDIT, EX_HOLD]},
    IronFly: {vars: [{wid: .05, dte: 45}, {wid: .10, dte: 45}], exits: [{tp: .30, dte21: true}, {tp: .25, dte21: true, stop: 2}, EX_HOLD], defaultFilter: {ivr: 'gt70'}},
    BWCondor: {vars: [{d: .16, wid: .06, dte: 45}, {d: .20, wid: .08, dte: 45}], exits: [EX_CREDIT, EX_HOLD], defaultFilter: {skewRich: true}},
    SelloffPut: {vars: [{wid: .01, dte: 30}, {wid: .02, dte: 30}], exits: [EX_CREDIT, {tp: .5}, EX_HOLD]},
    BullCall: {vars: [{dl: .575, ds: .30, dte: 52}, {dl: .55, ds: .30, dte: 45}, {dl: .60, ds: .30, dte: 60}], exits: [{tp: .5, dte21: true}, {tp: .75, dte21: true}, EX_HOLD]},
    BearPut: {vars: [{dl: .575, ds: .30, dte: 52}, {dl: .55, ds: .30, dte: 45}, {dl: .60, ds: .30, dte: 60}], exits: [{tp: .5, dte21: true}, {tp: .75, dte21: true}, EX_HOLD]},
    Diagonal: {vars: [{}], exits: [{}]},
    Calendar: {vars: [{}], exits: [{tp: .25}, {}]},
    FomcStrangle: {vars: [{}], exits: [{tp: 1.0}, {}]},
    VolBreakout: {vars: [{}], exits: [{dte21: true}, {}]},
    HedgePutSpread: {vars: [{}], exits: [{}, {dte21: true}]},
  };
  PB.DEFAULTS = { // the brief's own spec for each strategy (variant 0, exit 0, its regime)
    BullPut: {ivr: 'high', vrp: 'pos', trend: 'with'}, BearCall: {ivr: 'high', vrp: 'pos', trend: 'with'}, Condor: {ivr: 'high', vrp: 'pos'}, IronFly: {ivr: 'gt70'},
    BWCondor: {skewRich: true}, SelloffPut: {}, BullCall: {ivr: 'low', trend: 'with'}, BearPut: {ivr: 'low', trend: 'with'}, Diagonal: {trend: 'up'}, Calendar: {ivr: 'low'},
    FomcStrangle: {}, VolBreakout: {}, HedgePutSpread: {}};

  // full grid for one underlying: every strategy x variant x exit x filter -> compact stats
  PB.grid = function (u, names = Object.keys(PB.CATALOG), phi = CFG.phi) {
    const rows = [];
    for (const name of names) { const C = PB.CATALOG[name];
      C.vars.forEach((P, vi) => C.exits.forEach((X, xi) => { const base = PB.runVariant(u, name, P, X, null, phi);
        for (const spec of PB.FILTERS.concat([PB.DEFAULTS[name] || {}])) {
          const filt = PB.makeFilter(spec);
          const tr = Object.keys(spec).length ? PB.runVariant(u, name, P, X, filt, phi) : base;
          const s = PB.stats(tr); rows.push({sym: u.sym, name, vi, xi, filt: filt.label, ...s, y: undefined, why: undefined, _tr: tr});
        } })); }
    return rows;
  };

  // walk-forward: pick the best (variant, exit, filter) on entries before 2017 (n >= 30), report its 2017+ result
  PB.walkForward = function (rows) {
    const byName = {}; for (const r of rows) (byName[r.sym + ' ' + r.name] ||= []).push(r);
    const out = {};
    for (const [k, rs] of Object.entries(byName)) {
      const cand = rs.filter(r => r.is && r.is[0] >= 30); const tried = rs.length;
      if (!cand.length) { out[k] = {tried, note: 'no combo with 30+ in-sample trades'}; continue; }
      const best = cand.reduce((a, b) => (b.is[1] > a.is[1] ? b : a));
      out[k] = {tried, pick: `v${best.vi} x${best.xi} ${best.filt}`, is: best.is, oos: best.oos,
        oosCI: (() => { const o = best._tr.filter(t => t.d >= '2017'); const s = PB.stats(o); return s.ci; })()};
    }
    return out;
  };

  // ---------- portfolio: 1% risk per trade, <= 5% open, <= 2% per underlying; idle cash in T-bills ----------
  // trades: list from runVariant (any mix). mode: 'alone' | 'margin' (100% SPY + options on top) | 'cash90' (90% SPY + 10% cash secures risk)
  PB.portfolio = function (D, trades, mode = 'alone', opts = {}) {
    const start = opts.start || CFG.start, risk = opts.risk ?? CFG.risk, maxOpen = opts.maxOpen ?? CFG.maxOpen, maxSym = opts.maxPerSym ?? CFG.maxPerSym;
    const taxRate = opts.taxRate ?? 0.35, spy = D.SPY;
    const wkDates = spy.weeks.map(w => w.d);
    const byEntry = {}; for (const t of trades) (byEntry[t.d] ||= []).push(t);
    const w0 = mode === 'alone' ? 0 : mode === 'margin' ? 1 : 0.9;
    let sh = start * w0 / spy.weeks[0].S, basis = start * w0, cash = start * (1 - w0);
    const open = []; let peak = start, mdd = 0, yo = 0, yi = 0, yd = 0, carry = 0, eqT = null;
    const eqs = [], yearly = {}; let yStart = start, taken = 0, skipped = 0;
    const taxOn = opts.afterTax;
    for (let i = 0; i < spy.weeks.length; i++) {
      const w = spy.weeks[i], d = w.d, nx = spy.weeks[i + 1];
      // settle trades whose exit date has arrived
      for (let k = open.length - 1; k >= 0; k--) { const o = open[k]; if (o.t.exitD <= d) { cash += o.n * o.t.pnl; yo += o.n * o.t.pnl; open.splice(k, 1); } }
      // dividends on the SPY core
      if (w0 > 0 && w.div > 0) { const dv = sh * w.div; yd += dv; cash += dv; }
      const mtm = open.reduce((a, o) => { const m = o.t.marks.filter(x => x[0] <= d).pop(); return a + o.n * (m ? m[1] : 0); }, 0);
      let eq = sh * w.S + cash + mtm;
      // new entries
      for (const t of (byEntry[d] || [])) {
        const openRisk = open.reduce((a, o) => a + o.n * o.t.R, 0), symRisk = open.filter(o => o.t.sym === t.sym).reduce((a, o) => a + o.n * o.t.R, 0);
        // fractional sizing by default: stands for choosing a width (or XSP instead of SPY) whose max loss is exactly
        // the risk budget. opts.integer = true uses whole contracts of the structure as tested (see the report).
        const fl = opts.integer ? Math.floor : (x => x);
        let n = fl(risk * eq / t.R);
        n = Math.min(n, fl((maxOpen * eq - openRisk) / t.R), fl((maxSym * eq - symRisk) / t.R));
        if (mode === 'cash90') n = Math.min(n, fl((cash - openRisk) / t.R));
        if (n >= (opts.integer ? 1 : 0.05)) { open.push({t, n}); taken++; } else skipped++;
      }
      // interest on cash (negative cash pays margin rate + 1.5%)
      if (nx) { const dd = days(d, nx.d), r = rate(d); const it = cash * (cash >= 0 ? r : r + 0.015) * dd / 365; cash += it; yi += it; }
      peak = Math.max(peak, eq); mdd = Math.max(mdd, 1 - eq / peak); eqs.push([d, eq]);
      if (nx && nx.d.slice(0, 4) !== d.slice(0, 4)) {
        yearly[d.slice(0, 4)] = eq / yStart - 1; yStart = eq;
        if (taxOn) { const g = yo + carry; let tx = 0; if (g > 0) { tx += g * taxRate; carry = 0; } else carry = g; tx += Math.max(yi, 0) * 0.35 + yd * 0.214; cash -= tx; yo = yi = yd = 0; }
      }
    }
    const last = spy.weeks[spy.weeks.length - 1];
    let eq = sh * last.S + cash; yearly[last.d.slice(0, 4)] = eq / yStart - 1;
    if (taxOn) { const g = yo + carry; if (g > 0) eq -= g * taxRate; eq -= Math.max(yi, 0) * 0.35 + yd * 0.214; if (w0 > 0) eq -= Math.max(sh * last.S - basis, 0) * 0.214; }
    const yrs = days(spy.weeks[0].d, last.d) / 365.25;
    const rets = []; for (let i = 1; i < eqs.length; i++) rets.push(eqs[i][1] / eqs[i - 1][1] - 1);
    const rf = 0.015 / 52, ex = rets.map(x => x - rf), dn = ex.filter(x => x < 0);
    const sharpe = mean(ex) / sdv(ex) * Math.sqrt(52), sortino = mean(ex) / Math.sqrt(dn.reduce((a, x) => a + x * x, 0) / ex.length) * Math.sqrt(52);
    // worst calendar month from weekly equity
    const mo = {}; for (const [d, e] of eqs) { const m = d.slice(0, 7); (mo[m] ||= [e, e]); mo[m][1] = e; }
    const ms = Object.keys(mo).sort(); let worstM = 0, wm = null; for (let i = 1; i < ms.length; i++) { const r = mo[ms[i]][1] / mo[ms[i - 1]][1] - 1; if (r < worstM) { worstM = r; wm = ms[i]; } }
    return {cagr: +(Math.pow(eq / start, 1 / yrs) - 1).toFixed(4), mdd: +mdd.toFixed(4), sharpe: +sharpe.toFixed(2), sortino: +sortino.toFixed(2), worstMonth: [wm, +worstM.toFixed(4)],
      yearly: Object.fromEntries(Object.entries(yearly).map(([y, v]) => [y, +v.toFixed(4)])), taken, skipped, eqs};
  };
})(PB);
if (typeof module !== 'undefined') module.exports = PB;
