// Weekly SPY option structures by market regime, and a walk-forward "pick the structure that fits the regime" hybrid.
// Runs inside the QuantConnect page on the order tags of quantconnect/weekly_quote_logger_qc.py (same data as
// weekly_income_sim.js). Real bid/ask at entry (buy at ask, sell at bid), $0.05/contract, held to expiry, settled at
// intrinsic on the expiry-day close. Only conditions known at entry are used. Every structure and every hybrid key
// tried is reported. Usage in the page: regimeStudy(tags) -> {table, hybrids}.
const START = 74000, FEE = 0.05, ST = 0.35, S1256 = 0.268;
const RATES = {2010: .001, 2011: .001, 2012: .001, 2013: .001, 2014: .001, 2015: .002, 2016: .005, 2017: .01, 2018: .02,
  2019: .02, 2020: .005, 2021: .001, 2022: .02, 2023: .05, 2024: .05, 2025: .043, 2026: .038};

function parseW(tags) {
  const weeks = [], closes = {};
  let prevExp = null;
  for (const t of tags) {
    const f = t.split(',');
    const [ps, cs] = f.slice(8).join(',').split('|');
    const op = s => { const o = {}; for (const x of s.split(':')[1].split(';')) { if (!x) continue; const [k, b, a] = x.split('/'); o[+k] = [+b, +a]; } return o; };
    if (f[6] && prevExp) closes[prevExp] = +f[6];
    weeks.push({d: f[1], exp: f[2], S: +f[3], vix: +f[4], sma: +f[5], P: op(ps), C: op(cs)});
    prevExp = f[2];
  }
  weeks.sort((a, b) => a.d < b.d ? -1 : 1);
  for (const w of weeks) w.Sx = closes[w.exp];
  return weeks;
}
const pickK = (o, t) => { let b = null; for (const k of Object.keys(o)) { const v = +k; if (b === null || Math.abs(v - t) < Math.abs(b - t)) b = v; } return b; };

// structures: legs [right, moneyness, qty]; qty < 0 = sell
const STRUCTS = {};
const add = (n, legs) => STRUCTS[n] = legs;
for (const m of [0, -1, -2, -3]) add(`CSP ${m}%`, [['P', m / 100, -1]]);
for (const m of [0, -1, -2, -3]) add(`PutSpread ${m}/${m - 1}`, [['P', m / 100, -1], ['P', (m - 1) / 100, 1]]);
for (const m of [-1, -2]) add(`PutSpread ${m}/${m - 2}`, [['P', m / 100, -1], ['P', (m - 2) / 100, 1]]);
for (const m of [0, 1, 2, 3]) add(`CallSpread ${m}/${m + 1}`, [['C', m / 100, -1], ['C', (m + 1) / 100, 1]]);
for (const a of [1, 2, 3]) add(`Condor ±${a}/±${a + 1}`, [['P', -a / 100, -1], ['P', -(a + 1) / 100, 1], ['C', a / 100, -1], ['C', (a + 1) / 100, 1]]);
add('Condor -2/-3 +3/+4', [['P', -.02, -1], ['P', -.03, 1], ['C', .03, -1], ['C', .04, 1]]);
for (const w of [1, 2]) add(`IronFly ±${w}`, [['P', 0, -1], ['C', 0, -1], ['P', -w / 100, 1], ['C', w / 100, 1]]);
add('PutBWB -1 (+0.5/-2)', [['P', -.005, 1], ['P', -.01, -2], ['P', -.02, 1]]);
add('CallBWB +1 (+0.5/+2)', [['C', .005, 1], ['C', .01, -2], ['C', .02, 1]]);
add('PutFly 0/-1/-2', [['P', 0, 1], ['P', -.01, -2], ['P', -.02, 1]]);
add('CallFly -1/0/+1', [['C', -.01, 1], ['C', 0, -2], ['C', .01, 1]]);
add('BullCall 0/+1', [['C', 0, 1], ['C', .01, -1]]);
add('BullCall +1/+2', [['C', .01, 1], ['C', .02, -1]]);
add('BearPut 0/-1', [['P', 0, 1], ['P', -.01, -1]]);
add('BearPut -1/-2', [['P', -.01, 1], ['P', -.02, -1]]);
add('LongStraddle', [['P', 0, 1], ['C', 0, 1]]);
add('LongStrangle ±2', [['P', -.02, 1], ['C', .02, 1]]);

function evalStruct(w, legs) {
  if (w.Sx === undefined) return null;
  const used = new Set(), L = [];
  for (const [r, m, q] of legs) {
    const book = r === 'P' ? w.P : w.C;
    const k = pickK(book, w.S * (1 + m));
    if (k === null) return null;
    const key = r + k; if (used.has(key)) return null; used.add(key);
    // the grid snaps to the nearest strike; reject if it landed far from the target (sparse old chains)
    if (Math.abs(k / w.S - 1 - m) > 0.006) return null;
    const [bid, ask] = book[k];
    if (ask <= 0 || (q < 0 && bid <= 0)) return null;
    L.push({r, k, q, px: q > 0 ? ask : bid});
  }
  const net = L.reduce((a, l) => a + l.q * l.px, 0); // >0 debit
  const nlegs = L.reduce((a, l) => a + Math.abs(l.q), 0);
  const val = S => L.reduce((a, l) => a + l.q * (l.r === 'P' ? Math.max(l.k - S, 0) : Math.max(S - l.k, 0)), 0);
  const pnl = S => (val(S) - net) * 100 - FEE * nlegs;
  const ks = L.map(l => l.k), hi = Math.max(...ks) * 3;
  const pts = [0, ...ks, hi];
  const minP = Math.min(...pts.map(pnl));
  if (pnl(hi * 2) < pnl(hi) - 1e-9) return null; // unbounded loss on the upside
  const R = -minP;
  if (!(R > 1)) return null;
  return {pnl: pnl(w.Sx), R, r: pnl(w.Sx) / R};
}

function features(weeks) {
  for (let i = 0; i < weeks.length; i++) {
    const w = weeks[i], p = weeks[i - 1];
    w.f = {};
    w.f.vix = w.vix < 15 ? 'VIX<15' : w.vix < 20 ? 'VIX15-20' : w.vix < 25 ? 'VIX20-25' : 'VIX25+';
    w.f.trend = w.sma > 0 ? (w.S > w.sma ? 'above200' : 'below200') : null;
    if (p) {
      const ret = w.S / p.S - 1;
      w.f.lastwk = ret > 0.02 ? 'wkUp>2%' : ret > 0 ? 'wkUp' : ret > -0.02 ? 'wkDown' : 'wkDown>2%';
      w.f.vixchg = w.vix > p.vix ? 'vixRising' : 'vixFalling';
    }
    const past = weeks.slice(Math.max(0, i - 52), i).map(x => x.vix);
    if (past.length >= 26) {
      const rank = past.filter(v => v < w.vix).length / past.length;
      w.f.ivr = rank < 1 / 3 ? 'IVR low' : rank < 2 / 3 ? 'IVR mid' : 'IVR high';
    }
    const rs = []; for (let j = Math.max(1, i - 4); j <= i - 0; j++) if (weeks[j - 1] && j < i + 1 && j <= i) rs.push(Math.log(weeks[j].S / weeks[j - 1].S));
    if (rs.length >= 4) {
      const rv = Math.sqrt(rs.reduce((a, b) => a + b * b, 0) / rs.length * 52) * 100;
      w.f.vrp = w.vix / rv > 1.25 ? 'VIX>1.25xRV' : 'VIX<=1.25xRV';
    }
  }
}

const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
const sdv = a => { const m = mean(a); return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / (a.length - 1)); };

function regimeStudy(tags) {
  const weeks = parseW(tags); features(weeks);
  const names = Object.keys(STRUCTS);
  for (const w of weeks) { w.o = {}; for (const n of names) w.o[n] = evalStruct(w, STRUCTS[n]); }
  // 1) all weeks, per structure
  const overall = {};
  for (const n of names) {
    const xs = weeks.map(w => w.o[n]).filter(Boolean).map(o => o.r);
    overall[n] = {n: xs.length, mu: mean(xs), ci: 1.96 * sdv(xs) / Math.sqrt(xs.length), win: xs.filter(x => x > 0).length / xs.length};
  }
  // 2) per regime cell, per structure: mean R and CI; count significant cells
  const cells = {}; let tests = 0; const sig = [];
  for (const fk of ['vix', 'trend', 'lastwk', 'vixchg', 'ivr', 'vrp']) {
    const vals = [...new Set(weeks.map(w => w.f[fk]).filter(Boolean))];
    for (const v of vals) for (const n of names) {
      const ws = weeks.filter(w => w.f[fk] === v && w.o[n]);
      const xs = ws.map(w => w.o[n].r); if (xs.length < 20) continue; tests++;
      const mu = mean(xs), ci = 1.96 * sdv(xs) / Math.sqrt(xs.length);
      cells[`${v} | ${n}`] = {n: xs.length, mu, ci};
      if (mu - ci > 0 || mu + ci < 0) {
        const h1 = ws.filter(w => w.d < '2018').map(w => w.o[n].r), h2 = ws.filter(w => w.d >= '2018').map(w => w.o[n].r);
        sig.push({cell: `${v} | ${n}`, n: xs.length, mu, ci, h1: h1.length ? mean(h1) : null, h2: h2.length ? mean(h2) : null});
      }
    }
  }
  // 3) walk-forward hybrids: in each week, look only at past settled trades in the same regime cell, pick the
  //    structure with the best past mean R if its t-stat clears TMIN and it has >= NMIN trades; else sit out.
  const keys = {
    'no regime (best structure so far)': w => 'all',
    'VIX level': w => w.f.vix, 'trend': w => w.f.trend, 'last week move': w => w.f.lastwk,
    'VIX rising/falling': w => w.f.vixchg, 'IV rank': w => w.f.ivr, 'VIX vs realized': w => w.f.vrp,
    'VIX level x trend': w => w.f.trend && w.f.vix + '/' + w.f.trend,
    'trend x last week': w => w.f.trend && w.f.lastwk && w.f.trend + '/' + w.f.lastwk,
    'IV rank x VIX rising': w => w.f.ivr && w.f.vixchg && w.f.ivr + '/' + w.f.vixchg,
  };
  const pool = names.filter(n => !n.startsWith('CSP')); // defined-risk structures, sized by max loss
  const hybrids = {};
  for (const [kname, kf] of Object.entries(keys)) for (const [NMIN, TMIN] of [[20, 1], [30, 2]]) {
    const trades = [], stats = {}, pending = [];
    for (let i = 0; i < weeks.length; i++) {
      const w = weeks[i];
      // add trades that have settled by this entry date to their cell's running stats
      for (let k = pending.length - 1; k >= 0; k--) {
        const p = pending[k];
        if (p.exp <= w.d) {
          const c0 = kf(p);
          if (c0) for (const n of pool) if (p.o[n]) {
            const s0 = (stats[c0 + '|' + n] ||= {n: 0, s: 0, q: 0}); const x = p.o[n].r; s0.n++; s0.s += x; s0.q += x * x;
          }
          pending.splice(k, 1);
        }
      }
      pending.push(w);
      const c = kf(w); if (!c) continue;
      let best = null;
      for (const n of pool) {
        const s0 = stats[c + '|' + n]; if (!s0 || s0.n < NMIN) continue;
        const mu = s0.s / s0.n, sd = Math.sqrt(Math.max(s0.q / s0.n - mu * mu, 1e-12) * s0.n / (s0.n - 1));
        if (mu / (sd / Math.sqrt(s0.n)) >= TMIN && (!best || mu > best.mu)) best = {n, mu};
      }
      if (best && w.o[best.n]) trades.push({d: w.d, n: best.n, o: w.o[best.n]});
    }
    const xs = trades.map(t => t.o.r);
    const res = {trades: xs.length};
    if (xs.length > 1) {
      res.mu = mean(xs); res.ci = 1.96 * sdv(xs) / Math.sqrt(xs.length); res.win = xs.filter(x => x > 0).length / xs.length;
      const h1 = trades.filter(t => t.d < '2018').map(t => t.o.r), h2 = trades.filter(t => t.d >= '2018').map(t => t.o.r);
      res.h1 = h1.length ? [h1.length, mean(h1)] : null; res.h2 = h2.length ? [h2.length, mean(h2)] : null;
      const used = {}; for (const t of trades) used[t.n] = (used[t.n] || 0) + 1;
      res.top = Object.entries(used).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([a, b]) => `${a} x${b}`).join(', ');
      for (const f of [0.02, 0.05]) res['acct' + f * 100] = account(weeks, trades, f);
    }
    hybrids[`${kname} [n>=${NMIN}, t>=${TMIN}]`] = res;
  }
  return {overall, sig, tests, hybrids, weeks: weeks.length};
}

// account: risk f of equity per trade (contracts = floor(f*equity/R)), rest in T-bills; yearly tax on gains
function account(weeks, trades, f) {
  const byD = {}; for (const t of trades) byD[t.d] = t;
  let eq = START, eqT = START, peak = START, mdd = 0, yr = null, gain = 0, carry = 0, gainT = 0, carryT = 0;
  const yearly = {}; let yStart = START;
  for (let i = 0; i < weeks.length - 1; i++) {
    const w = weeks[i], nx = weeks[i + 1], dd = (new Date(nx.d) - new Date(w.d)) / 864e5;
    const r = (RATES[+w.d.slice(0, 4)] ?? .03) * dd / 365;
    let p = eq * r, pT = eqT * r;
    const t = byD[w.d];
    if (t) { p += Math.floor(f * eq / t.o.R) * t.o.pnl; pT += Math.floor(f * eqT / t.o.R) * t.o.pnl; }
    eq += p; eqT += pT; gainT += pT;
    peak = Math.max(peak, eq); mdd = Math.max(mdd, 1 - eq / peak);
    if (nx.d.slice(0, 4) !== w.d.slice(0, 4)) {
      yearly[w.d.slice(0, 4)] = eq / yStart - 1; yStart = eq;
      const g = gainT + carryT; if (g > 0) { eqT -= g * S1256; carryT = 0; } else carryT = g; gainT = 0;
    }
  }
  const yrs = (new Date(weeks[weeks.length - 1].d) - new Date(weeks[0].d)) / 864e5 / 365.25;
  return {cagr: Math.pow(eq / START, 1 / yrs) - 1, afterTax1256: Math.pow(eqT / START, 1 / yrs) - 1, mdd, yearly};
}

// Pre-registered follow-up (lesson 15: after a selloff only the put side has support): sell a put spread only
// after SPY fell more than X% in the past week. Tested alone on T-bills and as an overlay on a 90% SPY core.
// Variants: thresholds 1/2/3%, VIX up 20%+ in a week; structures 0/-1, -1/-2, -2/-3, -1/-3; risk 5% and 10%.
function selloffOverlay(tags) {
  const weeks = parseW(tags); features(weeks);
  const divs = {}; for (const t of tags) { const f = t.split(','); divs[f[1]] = +f[7]; }
  const conds = {
    'week < -1%': (w, p) => w.S / p.S - 1 < -0.01, 'week < -2%': (w, p) => w.S / p.S - 1 < -0.02,
    'week < -3%': (w, p) => w.S / p.S - 1 < -0.03, 'VIX +20% in week': (w, p) => w.vix / p.vix - 1 > 0.2,
  };
  const structs = ['PutSpread 0/-1', 'PutSpread -1/-2', 'PutSpread -2/-3', 'PutSpread -1/-3'];
  const out = [];
  for (const [cn, cf] of Object.entries(conds)) for (const sn of structs) {
    const tr = [];
    for (let i = 1; i < weeks.length; i++) if (cf(weeks[i], weeks[i - 1])) { const o = evalStruct(weeks[i], STRUCTS[sn]); if (o) tr.push({i, d: weeks[i].d, o}); }
    const xs = tr.map(t => t.o.r);
    const h1 = tr.filter(t => t.d < '2018').map(t => t.o.r), h2 = tr.filter(t => t.d >= '2018').map(t => t.o.r);
    const row = {cond: cn, s: sn, n: xs.length, mu: mean(xs), ci: 1.96 * sdv(xs) / Math.sqrt(xs.length), win: xs.filter(x => x > 0).length / xs.length, h1: mean(h1), h2: mean(h2)};
    for (const rf of [0.05, 0.10]) {
      row['alone' + rf * 100] = account(weeks, tr.map(t => ({d: t.d, o: t.o})), rf);
      row['core' + rf * 100] = core(weeks, divs, tr, rf);
      row['coreAT' + rf * 100] = core(weeks, divs, tr, rf, 0.9, S1256);
    }
    // yearly sums in R, to drop the best 3 years
    const byY = {}; for (const t of tr) byY[t.d.slice(0, 4)] = (byY[t.d.slice(0, 4)] || 0) + t.o.r;
    const ys = Object.values(byY).sort((a, b) => b - a);
    row.R_per_year = ys.reduce((a, b) => a + b, 0) / 16.7; row.R_per_year_wo3 = ys.slice(3).reduce((a, b) => a + b, 0) / 16.7;
    out.push(row);
  }
  out.push({spy: core(weeks, divs, [], 0, 1.0), spyAT: core(weeks, divs, [], 0, 1.0, S1256), core90: core(weeks, divs, [], 0, 0.9), core90AT: core(weeks, divs, [], 0, 0.9, S1256)});
  return out;
}
// 90% SPY (dividends reinvested, rebalanced each January) + 10% cash in T-bills that pays the put spreads.
// taxRate: null = pre-tax; else overlay P&L at taxRate and interest at 35% paid yearly from cash, dividends at 21.4%,
// rebalancing sales and the final sale of SPY at 21.4% (held > 1 year), net losses carried forward.
function core(weeks, divs, tr, rf, w0 = 0.9, taxRate = null) {
  const byI = {}; for (const t of tr) byI[t.i] = t;
  let sh = START * w0 / weeks[0].S, basis = START * w0, cash = START * (1 - w0), peak = START, mdd = 0, ovl = 0;
  let yo = 0, yi = 0, yd = 0, yg = 0, carry = 0;
  const tax = () => { const g = yo + carry; let t = 0; if (g > 0) { t += g * taxRate; carry = 0; } else carry = g; t += yi * ST + yd * 0.214 + Math.max(yg, 0) * 0.214; yo = yi = yd = yg = 0; return t; };
  for (let i = 0; i < weeks.length - 1; i++) {
    const w = weeks[i], nx = weeks[i + 1], dd = (new Date(nx.d) - new Date(w.d)) / 864e5;
    const it = cash * (RATES[+w.d.slice(0, 4)] ?? .03) * dd / 365; cash += it; yi += it;
    const dv = sh * (divs[nx.d] || 0); yd += dv; basis += dv; sh += dv / nx.S;
    const t = byI[i];
    if (t) { const eq = sh * w.S + cash; const n = Math.min(Math.floor(rf * eq / t.o.R), Math.floor(Math.max(cash, 0) / t.o.R)); cash += n * t.o.pnl; ovl += n * t.o.pnl; yo += n * t.o.pnl; }
    let eq = sh * nx.S + cash;
    if (nx.d.slice(0, 4) !== w.d.slice(0, 4)) {
      const target = eq * w0 / nx.S;
      if (target < sh) { const sold = sh - target; yg += sold * nx.S - basis * sold / sh; basis *= target / sh; } else basis += (target - sh) * nx.S;
      if (taxRate != null) eq -= tax();
      sh = eq * w0 / nx.S; basis = Math.min(basis, sh * nx.S); cash = eq * (1 - w0);
    }
    peak = Math.max(peak, eq); mdd = Math.max(mdd, 1 - eq / peak);
  }
  const px = weeks[weeks.length - 1].S;
  let eq = sh * px + cash;
  if (taxRate != null) { yg += sh * px - basis; eq -= tax(); }
  const yrs = (new Date(weeks[weeks.length - 1].d) - new Date(weeks[0].d)) / 864e5 / 365.25;
  return {cagr: Math.pow(eq / START, 1 / yrs) - 1, mdd, overlayPnl: ovl};
}

// Calendar effects with a published mechanism (pre-registered, not mined here):
//  turn-of-month (pension/payroll inflows; Ariel 1987, McConnell & Xu 2008): the week's option spans month-end;
//  monthly option-expiration week (dealer hedging, "opex week" drift): the option expires on the 3rd Friday.
function calendarStudy(tags) {
  const weeks = parseW(tags); features(weeks);
  const divs = {}; for (const t of tags) { const f = t.split(','); divs[f[1]] = +f[7]; }
  const tom = w => w.exp.slice(5, 7) !== w.d.slice(5, 7) || +w.exp.slice(8, 10) <= 4;
  const opex = w => { const dd = +w.exp.slice(8, 10); return dd >= 15 && dd <= 21 && new Date(w.exp + 'T12:00:00Z').getUTCDay() === 5; };
  const conds = {'all weeks': w => true, 'turn-of-month weeks': tom, 'other weeks (not TOM)': w => !tom(w), 'opex weeks': opex, 'non-opex weeks': w => !opex(w),
    'TOM and above 200-day': w => tom(w) && w.f.trend === 'above200'};
  const structs = ['CSP 0%', 'CSP -2%', 'PutSpread 0/-1', 'PutSpread -1/-3', 'PutSpread -2/-3', 'Condor ±2/±3', 'CallSpread 2/3', 'BullCall 0/+1'];
  const out = [];
  for (const [cn, cf] of Object.entries(conds)) for (const sn of structs) {
    const tr = [];
    for (let i = 1; i < weeks.length; i++) if (cf(weeks[i])) { const o = evalStruct(weeks[i], STRUCTS[sn]); if (o) tr.push({i, d: weeks[i].d, o}); }
    const xs = tr.map(t => t.o.r); if (xs.length < 10) continue;
    const h1 = tr.filter(t => t.d < '2018').map(t => t.o.r), h2 = tr.filter(t => t.d >= '2018').map(t => t.o.r);
    const byY = {}; for (const t of tr) byY[t.d.slice(0, 4)] = (byY[t.d.slice(0, 4)] || 0) + t.o.r;
    const ys = Object.values(byY).sort((a, b) => b - a);
    const row = {cond: cn, s: sn, n: xs.length, mu: mean(xs), ci: 1.96 * sdv(xs) / Math.sqrt(xs.length), h1: mean(h1), h2: mean(h2),
      Ryr: ys.reduce((a, b) => a + b, 0) / 16.7, Ryr_wo3: ys.slice(3).reduce((a, b) => a + b, 0) / 16.7};
    if (!sn.startsWith('CSP')) { row.core10 = core(weeks, divs, tr, 0.10); row.coreAT10 = core(weeks, divs, tr, 0.10, 0.9, S1256); }
    out.push(row);
  }
  out.push({spy: core(weeks, divs, [], 0, 1.0), spyAT: core(weeks, divs, [], 0, 1.0, S1256)});
  return out;
}
