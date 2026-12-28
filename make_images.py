"""Draws the two README charts from the result files. python3 make_images.py"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
BLUE, GREY, DARK = "#2a78d6", "#c3c2b7", "#1f1f1e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": DARK, "ytick.color": DARK})


def bars(rows, title, sub, file, line=None):
    fig, ax = plt.subplots(figsize=(9.6, 1.4 + .42 * len(rows)), dpi=160)
    names, values, blue = zip(*rows)
    ax.barh(names, values, color=[BLUE if b else GREY for b in blue], height=.62)
    top = max(values)
    for k, v in enumerate(values):
        x = max(v, line + .4) if line and v < line else v
        ax.text(x + top * .012, k, f"{v:.1f}%", va="center")
    if line:
        ax.axvline(line, color="#77766f", ls="--", lw=1.2)
        ax.text(line + 1, -.72, f"usual pass mark: under {line}%", color="#5f5e58", fontsize=10, va="center")
    ax.set_ylim(len(rows) - .5, -1.05 if line else -.5)
    ax.set_xlim(0, top * 1.1)
    ax.xaxis.set_visible(False)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.text(.02, .985, title, fontsize=14, weight="bold", va="top")
    fig.text(.02, .985 - .32 / fig.get_figheight(), sub, fontsize=10.5, color="#5f5e58", va="top")
    fig.tight_layout(rect=(0, 0, 1, 1 - .62 / fig.get_figheight()))
    fig.savefig(HERE / "images" / file, facecolor="white")


out = lambda n: json.loads((HERE / "out" / n).read_text())
if __name__ == "__main__":
    haiku, opus = out("ai_result.json"), out("ai_result_opus_long.json")
    bars([("Me, reading charts blind (13 trades)", 2.6, 1), ("AI: Claude Haiku 4.5", haiku["share_as_good"] * 100, 1), ("Order blocks, 1-hour", 10.0, 0),
          ("Best of 8 improvements (practice)", 14.8, 0), ("Small model choosing trades", 17.6, 0), ("Daily SMC on ETFs", 36.4, 0),
          ("AI: Claude Opus 4.5", opus["share_as_good"] * 100, 0), ("My method as rules", 54.1, 0), ("Order blocks, 4-hour", 69.4, 0), ("Five or more signs agree", 99.8, 0)],
         "No SMC rule beat random; two small tests without fixed rules did", "Percent of 1,000 random sets that did as well or better. Lower is better.", "random_share.png", 5)
    bars([("Rule: top ETFs of past 3 months", 26.6, 0), ("AI: Claude Haiku 4.5", haiku["ai_return"] * 100, 1), ("Rule: top ETFs of past month", 25.2, 0),
          ("Holding all 28 ETFs", haiku["hold_return"] * 100, 0), ("AI: Claude Opus 4.5 (stronger)", opus["ai_return"] * 100, 1), ("Random picks (average)", haiku["random_average"] * 100, 0),
          ("SPY", haiku["spy_return"] * 100, 0), ("SMC", haiku["smc_return"] * 100, 0)],
         "The smaller AI doubled holding; the stronger one did not", "Total return after trading costs, October 6, 2025 to November 27, 2026", "ai_returns.png")
