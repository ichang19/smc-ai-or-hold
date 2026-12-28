"""Draws 10 random build-period trades to check by eye: out/check_trades.png"""
import random
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import engine as e

data = e.load()
trades = e.smc_portfolio(data, e.ETFS, "1999-01-01", 0.0005)[0]
random.seed(7)
pick = random.sample(trades, 10)
fig, axes = plt.subplots(5, 2, figsize=(15, 21))
for n, (ax, t) in enumerate(zip(axes.flat, pick), 1):
    b, s = data[t.ticker], t.setup
    lo, hi = max(s.swing - 5, 0), min(t.exit_i + 4, len(b.c) - 1)
    for i in range(lo, hi + 1):
        col = "#0F6E56" if b.c[i] >= b.o[i] else "#C04828"
        ax.plot([i, i], [b.l[i], b.h[i]], color=col, lw=1)
        ax.add_patch(plt.Rectangle((i - .35, min(b.o[i], b.c[i])), .7, max(abs(b.c[i] - b.o[i]), 1e-4), color=col))
    ax.fill_between([s.ob - .5, t.exit_i + .5], s.bot, s.top, color="#378ADD", alpha=.18, lw=0)
    ax.plot([s.swing, s.bos], [b.h[s.swing]] * 2, "--", color="#444", lw=1)
    ax.plot([t.entry_i, t.exit_i + .5], [t.target] * 2, ":", color="#0F6E56", lw=1.5)
    span = max(b.h[lo:hi + 1].max(), t.target) - b.l[lo:hi + 1].min()
    for i, y, txt, up in ((s.swing, b.h[s.swing], "1 swing high", 1), (s.bos, b.h[s.bos], "2 break", 1),
                          (s.ob, b.l[s.ob], "3 block", -1)):
        ax.annotate(txt, (i, y), (i, y + up * span * .09), ha="center", va="center", fontsize=10,
                    arrowprops=dict(arrowstyle="-", lw=.7))
    ax.plot(t.entry_i, t.entry, ">", color="#185FA5", ms=11, zorder=5)
    ax.plot(t.exit_i, t.exit, "X", color="black", ms=10, zorder=5)
    ax.set_ylim(b.l[lo:hi + 1].min() - span * .16, b.l[lo:hi + 1].min() + span * 1.16)
    ax.set_title(f"{n}. {t.ticker}, bought {b.date[t.entry_i]}: {t.reason}, {e.net_return(t.entry, t.exit, .0005):+.1%}", fontsize=12)
    ax.set_xticks([lo, hi], [b.date[lo], b.date[hi]])
    ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("Blue arrow = buy, black X = exit, blue band = order block (stop at its bottom), green dots = target", fontsize=13, y=.995)
fig.tight_layout(rect=(0, 0, 1, .99))
Path("out").mkdir(exist_ok=True)
fig.savefig("out/check_trades.png", dpi=85)
