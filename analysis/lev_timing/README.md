# Leveraged index timing study
Scripts: `lev_timing.py` (data, funds, rules, tax-aware simulator), `run_study.py DATA OUT spx|ndx` (all rules), `run_wf.py DATA` (walk-forward), `run_detail.py DATA` (yearly, robustness, spells, today's signal, 1987), `run_noise.py DATA` (16 implementation versions). Run with `python3 -I`.
Data files expected in DATA (public copies on GitHub, fetched 2026-12-20, not committed):
- billionkmstudio/WorksHub `data/spx_history.csv` (S&P 500 closes 1950-01-03..2026-12-18), checked against h0ffmann/proof `fat-tails/data/sp500.csv` (0 differences > 0.2% on 19,330 days)
- datasets/s-and-p-500 `data/data.csv` (Shiller monthly, dividends)
- Acelogic/Testfol-MarginStresser `data/DTB3.csv` (FRED 3-month T-bill 1954..2026-07)
- Yizhan-Oliver-Shu/jump-models `examples/nasdaq/data/NDX.csv` (Nasdaq-100 1985-10..2024-09)
File names in the scripts are the raw URL paths with / and ^ replaced by _.
