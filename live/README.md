# Live signals

`momentum_signal.py` — monthly S12 momentum signal (proposal: docs/S12-momentum-sleeve-proposal.md).
Run by the scheduled task "Momentum S12 monthly signal" on the 1st–4th of each month; it exits unless the day is the first NYSE session.

Steps the task follows:
1. `python live/momentum_signal.py --is-first-session YYYY-MM-DD` → stop unless `yes`.
2. Refresh `sp500_members.txt` (Wikipedia list; fall back to the file and flag it).
3. Fetch ~400 calendar days of daily closes (Robinhood `get_equity_historicals`, interval=day, adjustment_type=all, 75 symbols per call, plus SPY).
4. Run the script with the paper state from last month's Signals row; write this month's Signals row (and, when live, DRAFT Trade Journal rows).

Validation vs QuantConnect (Jun–Oct 2026): same holdings 71 of 75 (August exact); differences are index-membership timing.
