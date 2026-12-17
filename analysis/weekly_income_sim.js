// Browser port of analysis/weekly_income_sim.py (same rules), run inside the QuantConnect page on the order tags
// of the weekly quote logger, because the free tier's 10 KB log cap and the tool size limit make moving the raw
// quotes out impractical. Usage in the page: tags = [...order tags...]; runAll(tags) -> results object.
const START = 74000, FEE = 0.05, ST = 0.35, LT = 0.214, S1256 = 0.268;
const RATES = {2010: .001, 2011: .001, 2012: .001, 2013: .001, 2014: .001, 2015: .002, 2016: .005, 2017: .01, 2018: .02,
  2019: .02, 2020: .005, 2021: .001, 2022: .02, 2023: .05, 2024: .05, 2025: .043, 2026: .038};

function parse(tags) {
  const weeks = [], closes = {}, divs = {};
  let prevExp = null;
  for (const t of tags) {
    const f = t.split(',');
    const rest = f.slice(8).join(',');
    const [ps, cs] = rest.split('|');
    const op = s => { const o = {}; for (const x of s.split(':')[1].split(';')) { if (!x) continue; const [k, b, a] = x.split('/'); o[+k] = [+b, +a]; } return o; };
    const d = f[1], exp = f[2];
    if (f[6] && prevExp) closes[prevExp] = +f[6];
    if (+f[7] > 0) divs[d] = (divs[d] || 0) + (+f[7]);
    weeks.push({d, exp, S: +f[3], vix: +f[4], sma: +f[5], P: op(ps), C: op(cs)});
    prevExp = exp;
  }
  weeks.sort((a, b) => a.d < b.d ? -1 : 1);
  return {weeks, closes, divs};
}
const pick = (o, t) => { let b = null; for (const k of Object.keys(o)) { const v = +k; if (b === null || Math.abs(v - t) < Math.abs(b - t)) b = v; } return b; };
const days = (a, b) => (new Date(b) - new Date(a)) / 864e5;
const year = d => +d.slice(0, 4);

function ok(w, filt) {
  if (filt === 'none') return true;
  if (filt === 'vix20') return w.vix > 20;
  if (filt === 'trend') return w.sma > 0 && w.S > w.sma;
  if (filt === 'trend+vix20') return ok(w, 'trend') && ok(w, 'vix20');
}

function run(D, kind, m, filt, optRate, wdt = 0.01, risk = 0.02) {
  const {weeks, closes, divs} = D;
  const taxed = optRate != null;
  let cash = START, shares = 0, basis = 0, bought = null;
  const S0 = weeks[0].S;
  if (kind === 'SPY') shares = cash / S0;
  else if (kind === 'CC') shares = Math.floor(cash / (S0 * 100)) * 100;
  if (shares) { cash -= shares * S0; basis = S0; bought = weeks[0].d; }
  let acc = {opt: 0, st: 0, lt: 0, int: 0, div: 0}, carry = 0, carrySt = 0;
  const rows = [], trades = [];
  const payTax = px => {
    let t = 0;
    const g = acc.opt + carry; if (g > 0) { t += g * optRate; carry = 0; } else carry = g;
    const gs = acc.st + carrySt; if (gs > 0) { t += gs * ST; carrySt = 0; } else carrySt = gs;
    t += acc.lt * LT + acc.int * ST + acc.div * LT;
    acc = {opt: 0, st: 0, lt: 0, int: 0, div: 0};
    if (kind === 'SPY' && shares > 0) shares -= t / px; else cash -= t;
  };
  const divBetween = (a, b) => { let s = 0; for (const [d, v] of Object.entries(divs)) if (d > a && d <= b) s += v; return s; };
  for (let i = 0; i < weeks.length - 1; i++) {
    const w = weeks[i], nx = weeks[i + 1];
    const Sx = closes[w.exp];
    const Se = nx.S, dd = days(w.d, nx.d), r = RATES[year(w.d)] ?? 0.03;
    let opt = 0;
    const dv = shares * divBetween(w.d, nx.d);
    acc.div += dv;
    if (kind === 'SPY') { basis = (basis * shares + dv) / (shares + dv / Se); shares += dv / Se; } else cash += dv;
    const it = Math.max(cash, 0) * r * dd / 365; acc.int += it; cash += it;
    if (Sx !== undefined && kind !== 'SPY') {
      if (kind === 'CSP' || (kind === 'WHEEL' && shares === 0)) {
        const k = pick(w.P, w.S * (1 + m));
        if (k !== null && ok(w, filt)) {
          const n = Math.floor(cash / (k * 100)), bid = w.P[k][0];
          if (n > 0 && bid > 0.01) {
            opt = n * (100 * bid - FEE) - 100 * n * Math.max(k - Sx, 0);
            cash += opt; trades.push([w.d, 'P', opt, k * 100 * n]);
            if (kind === 'WHEEL' && Sx < k) { shares = 100 * n; cash -= shares * Sx; basis = Sx; bought = w.exp; }
          }
        }
      } else if (kind === 'CC' || (kind === 'WHEEL' && shares > 0)) {
        const k = pick(w.C, w.S * (1 + Math.abs(m)));
        const n = Math.floor(shares / 100);
        if (k !== null && n > 0 && ok(w, kind === 'CC' ? filt : 'none')) {
          const bid = w.C[k][0];
          if (bid > 0.01) {
            opt = n * (100 * bid - FEE) - 100 * n * Math.max(Sx - k, 0);
            cash += opt; trades.push([w.d, 'C', opt, w.S * 100 * n]);
            if (kind === 'WHEEL' && Sx > k) {
              const g = (Sx - basis) * shares;
              if (days(bought, w.exp) > 365) acc.lt += g; else acc.st += g;
              cash += shares * Sx; shares = 0;
            }
          }
        }
      } else if (kind === 'PCS') {
        const ks = pick(w.P, w.S * (1 + m));
        const lows = {}; for (const [k, v] of Object.entries(w.P)) if (ks !== null && +k <= ks - w.S * wdt * 0.8) lows[k] = v;
        const kl = ks !== null ? pick(lows, ks - w.S * wdt) : null;
        if (ks !== null && kl !== null && ok(w, filt)) {
          const credit = w.P[ks][0] - w.P[kl][1], width = ks - kl;
          if (credit > 0.02 && width > credit) {
            const n = Math.floor(risk * cash / ((width - credit) * 100));
            if (n > 0) {
              const pay = Math.min(Math.max(ks - Sx, 0), width) * 100 * n;
              opt = credit * 100 * n - 2 * FEE * n - pay;
              cash += opt; trades.push([w.d, 'S', opt, (width - credit) * 100 * n]);
            }
          }
        }
      }
    }
    acc.opt += opt;
    if (taxed && year(nx.d) !== year(w.d)) payTax(Se);
    rows.push({d: nx.d, eq: cash + shares * Se, opt});
  }
  if (taxed) {
    const last = weeks[weeks.length - 1], px = last.S;
    if (shares) { const g = (px - basis) * shares; if (bought && days(bought, last.d) > 365) acc.lt += g; else acc.st += g; cash += shares * px; shares = 0; }
    payTax(px); rows[rows.length - 1].eq = cash;
  }
  return {rows, trades};
}

function stats(rows) {
  const eqs = [START, ...rows.map(r => r.eq)];
  const yrs = days(rows[0].d, rows[rows.length - 1].d) / 365.25;
  const cagr = Math.pow(eqs[eqs.length - 1] / START, 1 / yrs) - 1;
  let peak = eqs[0], mdd = 0; for (const e of eqs) { peak = Math.max(peak, e); mdd = Math.max(mdd, 1 - e / peak); }
  const rets = eqs.slice(1).map((e, i) => e / eqs[i] - 1);
  const mu = rets.reduce((a, b) => a + b, 0) / rets.length;
  const sd = Math.sqrt(rets.reduce((a, b) => a + (b - mu) ** 2, 0) / rets.length);
  return {cagr, mdd, sharpe: sd > 0 ? mu / sd * Math.sqrt(52) : 0};
}
function yearly(rows) {
  const out = {}; let prev = START, cur = null;
  for (const r of rows) { const y = year(r.d); if (cur !== null && y !== cur) { out[cur] = last / prev - 1; prev = last; } cur = y; var last = r.eq; }
  out[cur] = last / prev - 1; return out;
}
function expectancy(tr) {
  const xs = tr.filter(t => t[3] > 0).map(t => t[2] / t[3]); if (xs.length < 2) return null;
  const mu = xs.reduce((a, b) => a + b, 0) / xs.length;
  const sd = Math.sqrt(xs.reduce((a, b) => a + (b - mu) ** 2, 0) / (xs.length - 1));
  return {mu, ci: 1.96 * sd / Math.sqrt(xs.length), win: xs.filter(x => x > 0).length / xs.length, n: xs.length};
}
function runAll(tags) {
  const D = parse(tags);
  const V = [['SPY', 0, 'none']];
  for (const f of ['none', 'vix20', 'trend']) for (const m of [0, -0.01, -0.02, -0.03]) V.push(['CSP', m, f]);
  for (const f of ['none', 'vix20', 'trend']) for (const m of [0, 0.01, 0.02, 0.03]) V.push(['CC', m, f]);
  for (const m of [0, -0.01, -0.02]) V.push(['WHEEL', m, 'none']);
  for (const f of ['none', 'vix20', 'trend', 'trend+vix20']) V.push(['PCS', -0.02, f]);
  const res = {}; let spyY = null;
  for (const [kind, m, f] of V) {
    const {rows, trades} = run(D, kind, m, f, null);
    const s = stats(rows);
    const at = stats(run(D, kind, m, f, ST).rows).cagr, at2 = stats(run(D, kind, m, f, S1256).rows).cagr;
    const y = yearly(rows); if (kind === 'SPY') spyY = y;
    const exc = {}; for (const k in y) exc[k] = y[k] - spyY[k];
    const avg = a => a.length ? a.reduce((p, q) => p + q, 0) / a.length : NaN;
    const ks = Object.keys(exc).map(Number);
    const h1 = avg(ks.filter(k => k <= 2017).map(k => exc[k])), h2 = avg(ks.filter(k => k >= 2018).map(k => exc[k]));
    const wo3 = avg(Object.values(exc).sort((a, b) => a - b).slice(0, -3));
    const name = kind === 'SPY' ? 'SPY buy&hold' : `${kind} ${(m * 100).toFixed(0)}% ${f}`;
    res[name] = {...s, at, at1256: at2, ex: expectancy(trades), n: trades.length, h1, h2, wo3, yearly: y};
  }
  return {res, nWeeks: D.weeks.length, settled: D.weeks.filter(w => D.closes[w.exp] !== undefined).length, first: D.weeks[0].d, last: D.weeks[D.weeks.length - 1].d};
}
