"""Build the daily fed funds futures spread used by RateTQ.
spread(d) = implied rate of the contract 9 months ahead minus implied rate of the
current-month contract, in percentage points (implied = 100 - settle).
Source: pyfedwatch repo data/contracts/ZQ*.xlsx (daily, 1990..2023-09-15).
Usage: python3 -I ffspread.py CONTRACT_DIR OUT.csv [months_ahead] [drop_93425]"""
import sys, os, glob
import pandas as pd
codes = "FGHJKMNQUVXZ"
src, out = sys.argv[1], sys.argv[2]
ahead = int(sys.argv[3]) if len(sys.argv) > 3 else 9
drop = len(sys.argv) > 4 and sys.argv[4] == "1"
px = {}
for f in glob.glob(os.path.join(src, "ZQ*.xlsx")):
    sym = os.path.basename(f)[:-5]
    m = codes.index(sym[2]) + 1
    yy = int(sym[3:]); y = 1900 + yy if yy >= 90 else 2000 + yy
    d = pd.read_excel(f)[["Date", "Close"]]
    px[(y, m)] = d.set_index(pd.to_datetime(d.Date)).Close
allc = pd.concat(px, axis=1)
rows = []
for day in allc.index:
    y, m = day.year, day.month
    k = (y * 12 + m - 1) + ahead
    fy, fm = divmod(k, 12)
    a = px.get((y, m)); b = px.get((fy, fm + 1))
    fa = a.get(day) if a is not None else None
    fb = b.get(day) if b is not None else None
    if drop and fb is not None and abs(fb - 93.425) < 1e-9 and y <= 2002:
        fb = None
    sp = (100 - fb) - (100 - fa) if fa is not None and fb is not None and pd.notna(fa) and pd.notna(fb) else None
    rows.append((day.date(), fa, fb, sp))
pd.DataFrame(rows, columns=["date", "front", "far", "spread"]).to_csv(out, index=False)
print(out, len(rows))
