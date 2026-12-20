import sys, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
rows = {}
for line in open(sys.argv[1]):
    y, v = line.split(":", 1); yy = int(y); yy = 1900 + yy if yy > 50 else 2000 + yy
    for m, h in enumerate(v.strip().split(".")):
        mo = m + 1 if yy != 1999 else 12
        rows[(yy, mo)] = None if h == "xx" else int(h, 16)
rows[(2026, 9)] = rows[(2026, 10)] = None   # not in QC data
rows[(2026, 11)] = int("10111101", 2)       # Robinhood reading, Nov 30 2026
avail = {"g1": (1999, 12), "g2": (1999, 12), "g3": (1999, 6), "g4": (2002, 10), "g5": (2002, 8), "g6": (2002, 6), "g7": (2002, 10), "g8": (1998, 12)}
keys = sorted(k for k in rows if k >= (2000, 1))
names = ["1 US trend", "2 Sector breadth", "3 Cyclical vs defensive", "4 Credit stress", "5 US vs world (context)", "6 Global breadth", "7 Safe-haven bid", "8 Fear and curve"]
OFF, ON, NA, INK, MUTED = "#1b64be", "#e6e6e6", "#ffffff", "#1f1f1f", "#6b6b6b"
fig = plt.figure(figsize=(15, 6.2), dpi=130)
ax = fig.add_axes([0.17, 0.42, 0.80, 0.48]); bx = fig.add_axes([0.17, 0.09, 0.80, 0.27], sharex=ax)
score = []
for x, k in enumerate(keys):
    v = rows[k]; s = 0; okv = v is not None
    for gi in range(8):
        g = f"g{gi+1}"; avail_ok = k >= avail[g]
        if not okv or not avail_ok: col = NA
        else:
            bit = (v >> (7 - gi)) & 1; col = OFF if bit else ON
            if bit and gi != 4: s += 1
        ax.add_patch(Rectangle((x, 7 - gi), 0.9, 0.86, color=col, lw=0))
    score.append(s if okv else np.nan)
ax.set_xlim(0, len(keys)); ax.set_ylim(0, 8)
ax.set_yticks([7 - i + 0.43 for i in range(8)]); ax.set_yticklabels(names, color=INK, fontsize=9)
ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
ax.set_title("Money-flow gauges, month-end 2000 – Nov 2026: dark = risk-off, light grey = risk-on, blank = no data yet",
             loc="left", fontsize=11, color=INK)
xs = np.arange(len(keys)); sc = np.array(score, float)
bx.bar(xs + 0.45, sc, width=0.9, color="#257de0", lw=0)
bx.set_ylim(0, 7.5); bx.set_yticks([0, 2, 5, 7]); bx.set_ylabel("Composite\nscore (0–7)", color=INK, fontsize=9)
for yv in (2.5, 4.5): bx.axhline(yv, color=MUTED, lw=0.6, ls=(0, (3, 3)))
bx.text(1, 6.6, "5+ = 'slow the SIP' in the tested rule;  0–2 = 'invest now' / 'hold LEAPs'", fontsize=8, color=MUTED)
for s in ("top", "right"): bx.spines[s].set_visible(False)
for s in ("left", "bottom"): bx.spines[s].set_color("#bdbdbd")
yt = [i for i, k in enumerate(keys) if k[1] == 1 and k[0] % 2 == 0]
bx.set_xticks([i + 0.45 for i in yt]); bx.set_xticklabels([str(keys[i][0]) for i in yt], fontsize=8, color=INK)
plt.setp(ax.get_xticklabels(), visible=False)
for lab, k in (("GFC", (2008, 10)), ("Covid", (2020, 3)), ("2022", (2022, 6))):
    i = keys.index(k); bx.annotate(lab, (i + 0.45, sc[i]), xytext=(0, 4), textcoords="offset points", ha="center", fontsize=8, color=INK)
bx.annotate("Nov 2026\n(Robinhood)", (len(keys) - 0.5, sc[-1]), xytext=(-30, 10), textcoords="offset points", ha="right", fontsize=8, color=INK,
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6))
fig.text(0.17, 0.015, "Source: QuantConnect daily total-return data to Sep 2026 (Jan 2019 and Sep–Oct 2026 missing); Nov 2026 from Robinhood prices. "
         "Gauge 8 uses the yield curve only before Sep 2009 (no VIX3M).", fontsize=7.5, color=MUTED)
fig.savefig(sys.argv[2])
print(len(keys), np.nanmax(sc))
