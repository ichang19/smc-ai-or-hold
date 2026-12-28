"""Side check (RULES.md change log 1): the same trades with the friendliest fills daily bars allow.
If a day touches both stop and target, the target counts, and the target is allowed on the entry day.
python3 friendly.py [--final]"""
import json, sys
from pathlib import Path

import numpy as np

import engine as e


def exits(b, i, stop, target):
    end = len(b.c) - 1
    last = np.minimum(i + e.HOLD, end)
    px = np.where(b.h[i] >= target, target, np.where(b.l[i] <= stop, stop, np.nan))
    for k in range(1, e.HOLD + 1):
        j = np.minimum(i + k, end)
        live = np.isnan(px) & (i + k <= last)
        px = np.where(live & (b.h[j] >= target), target, np.where(live & (b.l[j] <= stop), np.minimum(b.o[j], stop), px))
    return np.where(np.isnan(px), b.c[last], px)


if __name__ == "__main__":
    final = "--final" in sys.argv
    start = e.TEST_START if final else "1999-01-01"
    data, cost, n = e.load(final), 0.0005, 1000
    trades = e.smc_portfolio(data, e.ETFS, start, cost)[0]
    rng, smc, rand = np.random.default_rng(20261228), [], np.zeros(n)
    for t in trades:
        b = data[t.ticker]
        smc.append(e.net_return(t.entry, float(exits(b, np.array([t.entry_i]), t.stop, t.target)[0]), cost))
        y = b.date[t.entry_i][:4]
        i = rng.choice(np.flatnonzero((b.date >= max(start, y)) & (b.date < str(int(y) + 1))), n)
        risk = (t.entry - t.stop) / t.entry
        rand += e.net_return(b.o[i], exits(b, i, b.o[i] * (1 - risk), b.o[i] * (1 + e.REWARD * risk)), cost)
    rand /= len(trades)
    res = {"smc_avg_trade": np.mean(smc), "random_avg_trade": rand.mean(),
           "random_95_range": np.percentile(rand, [2.5, 97.5]).tolist(), "share_of_random_sets_as_good": (rand >= np.mean(smc)).mean()}
    (Path(__file__).parent / "out" / f"friendly_{'final' if final else 'build'}.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))
