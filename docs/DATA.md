# Data sources and traps

## Sources
- **Robinhood MCP (local engine).** Daily/weekly OHLCV for SPY, QQQ, GLD, TLT and S&P 500 members; VIX daily. Data files are **not committed** (licensing and size); the `load*.py` scripts parse the raw MCP JSON responses into `data/*.csv` / `*.pkl`. The paths inside them point at the Claude workspace and need changing to run elsewhere.
- **Point-in-time S&P 500 membership:** [fja05680/sp500](https://github.com/fja05680/sp500), cloned next to this repo as `../sp500`.
- **QuantConnect** (cloud): SPY minute bars and option quotes since 2010+, with delisted stocks and historical fundamentals. Used for every options verdict.

## Traps found
- **Robinhood:**
  - `adjustment_type='all'` (dividend-adjusted) is wrong: it implies AAPL +13%/yr and TLT +1.1%/yr in dividends. Use split-adjusted prices plus known yields.
  - Hourly history only goes back about a year. Earlier requests return flat "interpolated" bars at today's price.
  - About 140 delisted or renamed S&P members return not_found, so stock tests carry survivorship bias that flatters long strategies.
  - Responses above about 40k bars drop the connection.
  - Three bad VIX prints (2023-01-09, 2023-11-02, 2025-05-07) are replaced by the neighbouring-day average.
- **QuantConnect:**
  - Send each spread as **one combo order** (`OptionStrategies.bull_put_spread` / `bear_call_spread` with `buy`/`sell`). Separate legs get naked-option margin, rejected orders and margin calls.
  - Set `NullOptionAssignmentModel()`; the default simulates early assignment and leaves stray stock.
  - Exercise records carry the **strike** as "price", and stock orders count in shares, not contracts.
  - The free tier cannot write to the Object Store, and the last 90 days are held back as out-of-sample.
  - Rebuild trades from the orders and **reconcile to account equity** before trusting any statistic. QuantConnect's own win rate counts each leg separately.
  - Exit on the **last trading day before expiry**. Holiday weeks (Thanksgiving half-day, Good Friday) and Wednesday expiries need explicit handling.
