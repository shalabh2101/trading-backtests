# SPX/XSP (Section 1256) tax check — 2026-12-09

Section 1256 index options (SPX, XSP) are taxed 60% long-term / 40% short-term regardless of holding period.
With Sam's rates (35% short-term, 21.4% long-term incl. NJ): blended 26.8% vs 35% for SPY options.

| Strategy | Pre-tax/yr | After tax, SPY options (35%) | After tax, SPX options (26.8%) |
|---|---|---|---|
| Put ladder A (best options result) | 1.1% | 0.71% | 0.80% |
| High-VIX put side only | ~0.3% | 0.20% | 0.22% |
| All other options strategies tested | negative | negative | negative (losses are 60/40 too) |

Pre-tax return needed to match SPY (~10%/yr after tax): **15.4%** with SPY options, **13.7%** with SPX options.

**Conclusion:** 1256 lowers the hurdle by ~1.7 pts/yr but only matters for a strategy that is already well positive before tax. None of the tested options strategies is, so a QuantConnect SPX rerun was not run — it cannot change any verdict. Use SPX/XSP for any future options strategy that passes on SPY.
