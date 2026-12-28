"""Draws random build-period trades to check by eye: out/check_trades3.png"""
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import study3 as s

random.seed(7)
fig, axes = plt.subplots(4, 2, figsize=(16, 21))
for col, size in enumerate(("4h", "1h")):
    data = s.load(size)
    trades = [t for c, b in data.items() for t in s.trades_for(b, c, 0)]
    for row, t in enumerate(random.sample(trades, 4)):
        ax, b = axes[row, col], data[t.coin]
        lo, hi = max(min(t.swing, t.ob) - 6, 0), min(t.exit_i + 5, len(b.c) - 1)
        for i in range(lo, hi + 1):
            color = "#0F6E56" if b.c[i] >= b.o[i] else "#C04828"
            ax.plot([i, i], [b.l[i], b.h[i]], color=color, lw=1)
            ax.add_patch(plt.Rectangle((i - .35, min(b.o[i], b.c[i])), .7, max(abs(b.c[i] - b.o[i]), b.c[i] * 1e-5), color=color))
        ax.fill_between([t.ob - .5, t.exit_i + .5], t.stop, b.h[t.ob], color="#378ADD", alpha=.16, lw=0)
        ax.plot([t.swing, t.bos], [b.h[t.swing]] * 2, "--", color="#444", lw=1)
        ax.plot([t.i, t.exit_i + .5], [t.target] * 2, ":", color="#0F6E56", lw=2)
        bot, top = b.l[lo:hi + 1].min(), max(b.h[lo:hi + 1].max(), t.target)
        span = top - bot
        for i, y, text, d in ((t.swing, b.h[t.swing], "1 swing high", .09), (t.bos, b.h[t.bos], "2 break", .09),
                              (t.ob, b.l[t.ob], "3 order block", -.11), (t.start, b.l[t.start], "low of move", -.05)):
            ax.annotate(text, (i, y), (i, y + d * span), ha="center", va="center", fontsize=9.5, arrowprops=dict(arrowstyle="-", lw=.7))
        ax.plot(t.i, t.entry, ">", color="#185FA5", ms=11, zorder=5)
        ax.plot(t.exit_i, t.exit, "X", color="black", ms=10, zorder=5)
        ax.set_ylim(bot - .17 * span, top + .15 * span)
        when = lambda i: pd.Timestamp(b.t[i] * 3600, unit="s").strftime("%Y-%m-%d %H:%M")
        ax.set_title(f"{col * 4 + row + 1}. {t.coin} {size}, bought {when(t.i)}: {t.ret:+.1%} after costs", fontsize=12)
        ax.set_xticks([lo, hi], [when(lo), when(hi)])
        ax.spines[["top", "right"]].set_visible(False)
fig.suptitle("Blue arrow = buy, black X = exit, blue band = order block top down to the stop, green dots = target", fontsize=13, y=.995)
fig.tight_layout(rect=(0, 0, 1, .99))
fig.savefig("out/check_trades3.png", dpi=85)
