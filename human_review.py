"""Draws what happened after each of Ian's decisions (study 4): out/human_review.png. Checks each result with plain loops."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import human as h

s = h.s
key = [k for k in json.loads((s.HERE / "out" / "human_key.json").read_text()) if k["kind"] == "scored"]
res = {r["chart"]: r for r in json.loads((s.HERE / "out" / "human_result.json").read_text())["rows"]}
ans, data = h.read(open(s.HERE / "answers_4.txt").read()), s.load("4h", True)


def plain(b, i, t):
    """Independent replay: (result, fill bar, exit bar, how it ended)."""
    u, d = b.c[i] / 100, t["side"]
    stop, goal, plan = t["stop"] * u, t["target"] * u, (t["entry"] or 100) * u
    f = None
    for j in range(i + 1, i + 61):
        if t["entry"] is None:
            f, p = j, b.o[j]
            break
        if d * (plan - b.c[i]) <= 0:
            if d * ((b.l if d > 0 else b.h)[j] - plan) <= 0:
                f, p = j, min(b.o[j], plan) if d > 0 else max(b.o[j], plan)
                break
        elif d * ((b.h if d > 0 else b.l)[j] - plan) >= 0:
            f, p = j, max(b.o[j], plan) if d > 0 else min(b.o[j], plan)
            break
        if d * ((b.h if d > 0 else b.l)[j] - goal) >= 0:
            return None, None, None, "target came before entry"
    if f is None:
        return None, None, None, "never filled"
    if d * (p - stop) <= 0:
        return None, None, None, "gapped past the stop"
    how, j = "time ran out", f + 60
    x = b.c[j]
    for k in range(f, f + 61):
        if d * ((b.l if d > 0 else b.h)[k] - stop) <= 0:
            how, j, x = "stop", k, stop if k == f else (min(b.o[k], stop) if d > 0 else max(b.o[k], stop))
            break
        if k > f and d * ((b.h if d > 0 else b.l)[k] - goal) >= 0:
            how, j, x = "target", k, goal
            break
    c = s.COST
    ret = x * (1 - c) / (p * (1 + c)) - 1 if d > 0 else (p * (1 - c) - x * (1 + c)) / p
    return ret / (abs(plan - stop) / plan), f, j, how


fig, axes = plt.subplots(6, 3, figsize=(20, 27))
axes = list(axes.flat)
for n, t in ans.items():
    if t is None:
        continue
    b, i = data[key[n - 1]["coin"]], key[n - 1]["bar"]
    r, f, j, how = plain(b, i, t)
    got = res[n]["result"]
    assert (r is None) == bool(np.isnan(got)) and (r is None or abs(r - got) < 1e-9), n
    print(n, "long" if t["side"] > 0 else "short", key[n - 1]["coin"], how, None if r is None else round(r, 2), "bars held", None if f is None else j - f)
    ax, lo, hi, u = axes.pop(0), i - 70, min((j if j else i + 60) + 6, len(b.c) - 1), b.c[i] / 100
    for k in range(lo, hi + 1):
        q = "#0F6E56" if b.c[k] >= b.o[k] else "#C04828"
        ax.plot([k, k], [b.l[k] / u, b.h[k] / u], color=q, lw=.9)
        ax.plot([k, k], [b.o[k] / u, b.c[k] / u], color=q, lw=3.2, solid_capstyle="butt")
    ax.axvspan(i + .5, hi + 1, color="#378ADD", alpha=.1, lw=0)
    for v, q, w in ((t["entry"] or 100, "#185FA5", "entry"), (t["stop"], "#C04828", "stop"), (t["target"], "#0F6E56", "target")):
        ax.axhline(v, color=q, ls="--", lw=1.3)
        ax.text(lo, v, " " + w, color=q, va="bottom", fontsize=11)
    if f:
        ax.plot(j, max(min((t["stop"] if how == "stop" else t["target"] if how == "target" else b.c[j] / u), 1e9), 0), "X", color="black", ms=11, zorder=5)
    ax.set_title(f"{n}. {'Long' if t['side'] > 0 else 'Short'} {key[n - 1]['coin']}: {how}" + ("" if r is None else f", {r:+.1f}x risk"), fontsize=14, color="#444" if r is None else "#0F6E56" if r > 0 else "#C04828")
    ax.set_xticks([])
    ax.spines[["top", "right"]].set_visible(False)
for ax in axes:
    ax.axis("off")
fig.suptitle("Your 17 trades. The blue area is what happened after you decided.", fontsize=17, y=.995)
fig.tight_layout(rect=(0, 0, 1, .985))
fig.savefig(s.HERE / "out" / "human_review.png", dpi=65)
