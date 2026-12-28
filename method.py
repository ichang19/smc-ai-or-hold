"""Rule version of Ian's method (IAN_METHOD.md). This part only finds setups; it computes no results.
python3 method.py examples   draws setups with the outcome hidden: out/method_examples.png"""
import sys
from dataclasses import dataclass

import numpy as np
import pandas as pd

import study3_v2 as s

BACK, SWING, TOUCH, BEFORE, ORDER = 150, 10, 24, 48, 24


@dataclass
class Setup:
    coin: str
    side: int
    i: int          # 1-hour bar whose close completes the gap (prices flipped for shorts)
    ob: int
    low: int        # bar of the touch's lowest point
    level: float
    kind: str       # "swing" or "channel"
    sweep: bool
    line: tuple     # channel line as (4h bar, price, 4h bar, price), or ()
    j: int          # last closed 4-hour bar
    entry: float
    stop: float
    t1: float
    t2: float
    share1: float   # part sold at target 1: 1.0 at clear resistance, else 0.75


def mean_range(b):
    prev = np.r_[b.c[0], b.c[:-1]]
    return pd.Series(np.maximum(b.h, prev) - np.minimum(b.l, prev)).rolling(20).mean().to_numpy()


def big_levels(big, highs, lows, j, a):
    """Levels known at the close of 4-hour bar j: list of (price at j, kind, line)."""
    hi, lo = (x[(x + SWING <= j) & (x > j - BACK)] for x in (highs, lows))
    out = [(big.h[k], "swing", ()) for k in hi] + [(big.l[k], "swing", ()) for k in lo]
    if len(hi) >= 2 and len(lo) >= 2:
        lines = []
        for x, p in ((hi[-2:], big.h), (lo[-2:], big.l)):
            slope = (p[x[1]] - p[x[0]]) / (x[1] - x[0])
            lines.append((p[x[1]] + slope * (j - x[1]), slope, (int(x[0]), p[x[0]], int(x[1]), p[x[1]])))
        width = lines[0][0] - lines[1][0]
        if width >= 3 * a and abs(lines[0][1] - lines[1][1]) * BACK < .5 * width:
            out += [(v, "channel", line) for v, _, line in lines]
    return out


def find(small, big, coin, side):
    b, g = s.view(small, side), s.view(big, side)
    highs, lows = s.pivots(g)
    a1, a4, body, out = mean_range(b), mean_range(g), np.abs(b.c - b.o), []
    closed = np.searchsorted(g.t, b.t + 1 - 4, side="right") - 1      # last 4-hour bar closed by each 1-hour close
    gaps = np.flatnonzero((b.l[2:] > b.h[:-2]) & (b.c[1:-1] > b.o[1:-1]) & (body[1:-1] >= a1[1:-1])) + 2
    for i in gaps:
        j = closed[i]
        if j < BACK or i < TOUCH + BEFORE:
            continue
        ob = next((k for k in range(i - 2, i - 12, -1) if b.c[k] < b.o[k]), None)
        if ob is None or body[i - 1] < 2 * body[ob]:
            continue
        low = i - TOUCH + int(np.argmin(b.l[i - TOUCH:i]))
        bottom, big_range = b.l[low], a4[j]
        levels = big_levels(g, highs, lows, j, big_range)
        peak = b.c[low - BEFORE:low].max()
        hit = [x for x in levels if x[0] - big_range <= bottom <= x[0] + .25 * big_range and b.c[i] > x[0] and peak >= x[0] + .5 * big_range]
        if not hit:
            continue
        level, kind, line = min(hit, key=lambda x: abs(x[0] - bottom))
        entry, stop = b.l[i], bottom - .5 * a1[i]
        risk = entry - stop
        if risk < .005 * abs(entry) or risk > 2 * big_range:
            continue
        above = sorted(x[0] for x in levels if x[0] >= entry + risk)
        if not above:
            continue
        t1 = above[0]
        piv = np.r_[highs[(highs + SWING <= j) & (highs > j - BACK)], lows[(lows + SWING <= j) & (lows > j - BACK)]]
        price = np.r_[g.h[highs[(highs + SWING <= j) & (highs > j - BACK)]], g.l[lows[(lows + SWING <= j) & (lows > j - BACK)]]]
        at = piv[np.abs(price - t1) <= .5 * big_range]
        clear = len(at) >= 2 and at.max() - at.min() >= 30
        t2 = next((v for v in above if v >= t1 + .5 * big_range), 2 * t1 - entry)
        out.append(Setup(coin, side, int(i), ob, low, level, kind, bool(bottom < level), line, int(j), entry, stop, t1, t2, 1.0 if clear else .75))
    return out


def everything(final):
    small, big = s.load("1h", final), s.load("4h", final)
    return small, big, [x for c in small for d in (1, -1) for x in find(small[c], big[c], c, d)]


def examples():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    small, big, found = everything(False)      # up to 2021 only
    print(len(found), "signals up to 2021:", {k: sum(x.kind == k for x in found) for k in ("swing", "channel")},
          "sweeps", sum(x.sweep for x in found), "longs", sum(x.side > 0 for x in found))
    rng = np.random.default_rng(5)
    groups = [[x for x in found if x.kind == k and x.sweep == w] for k, w in (("swing", False), ("swing", True), ("channel", False), ("channel", True))]
    pick = [grp[rng.integers(len(grp))] for grp in groups] + [found[k] for k in rng.integers(len(found), size=2)]
    fig, axes = plt.subplots(6, 2, figsize=(20, 34), width_ratios=(1.15, 1))

    def candles(ax, b, lo, hi):
        for k in range(lo, hi + 1):
            q = "#0F6E56" if b.c[k] >= b.o[k] else "#C04828"
            ax.plot([k, k], [b.l[k], b.h[k]], color=q, lw=1)
            ax.plot([k, k], [b.o[k], b.c[k]], color=q, lw=330 / (hi - lo), solid_capstyle="butt")
        ax.set_xticks([])
        ax.spines[["top", "right"]].set_visible(False)

    for n, (x, (left, right)) in enumerate(zip(pick, axes), 1):
        g, b, d = big[x.coin], small[x.coin], x.side
        lo = x.j - 110
        candles(left, g, lo, x.j)
        if x.kind == "channel":
            hi_, lo_ = s.pivots(s.view(g, d))
            for _, kind, line in big_levels(s.view(g, d), hi_, lo_, x.j, mean_range(s.view(g, d))[x.j]):
                if kind == "channel":
                    k0, p0, k1, p1 = line
                    e = (p1 - p0) / (k1 - k0)
                    a = max(k0, lo)
                    left.plot([a, x.j + 8], [d * (p0 + e * (a - k0)), d * (p0 + e * (x.j + 8 - k0))], color="#534AB7", lw=2)
        left.axhline(d * x.level, color="#534AB7", lw=2, ls="-" if x.kind == "swing" else ":")
        for v, q, w in ((x.t1, "#0F6E56", "target 1"), (x.t2, "#0F6E56", "target 2")):
            left.axhline(d * v, color=q, ls=":", lw=1.6)
            left.text(lo, d * v, " " + w, color=q, va="bottom", fontsize=12)
        left.set_title(f"{n}. {'Long' if d > 0 else 'Short'}: {'channel line' if x.kind == 'channel' else 'old high or low'}, {'swept then reclaimed' if x.sweep else 'touched and held'}   (4-hour)", fontsize=14)
        lo = x.i - 55
        candles(right, b, lo, x.i)
        top, bottom = sorted((d * b_ for b_ in (s.view(b, d).l[x.i], s.view(b, d).h[x.i - 2])), reverse=True)
        right.fill_between([x.i - 2, x.i + 6], bottom, top, color="#378ADD", alpha=.3, lw=0)
        right.add_patch(plt.Rectangle((x.ob - .6, b.l[x.ob]), 1.2, b.h[x.ob] - b.l[x.ob], fill=False, ec="#185FA5", lw=2.4))
        right.axhline(d * x.level, color="#534AB7", lw=2)
        for v, q, w in ((x.entry, "#185FA5", "entry"), (x.stop, "#C04828", "stop")):
            right.axhline(d * v, color=q, ls="--", lw=1.6)
            right.text(lo, d * v, " " + w, color=q, va="bottom", fontsize=12)
        right.set_title("Entry sign (1-hour): box = order block, blue = FVG, purple = the level", fontsize=14)
    fig.tight_layout()
    fig.savefig(s.HERE / "out" / "method_examples.png", dpi=62)


if __name__ == "__main__":
    examples()
