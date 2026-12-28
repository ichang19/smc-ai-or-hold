"""Check 3 of CHECKS.md: picks 20 charts. Writes out/blind_charts.json (no answers) and out/blind_key.json (the code's answers)."""
import json

import numpy as np

import study3_v2 as s

SHOW = 60


def breaks(b):
    """Every break of structure, with the code's order block bar or None."""
    found = {t: ob for _, ob, t in s.find_setups(b)}
    swing, roll = None, s.pd.Series(b.h).rolling(s.SIDE).max().to_numpy()
    for t in range(2 * s.SIDE, len(b.c)):
        k = t - s.SIDE
        if b.h[k] > roll[k - 1] and b.h[k] > roll[t]:
            swing = k
        if swing is None or b.c[t] <= b.h[swing]:
            continue
        yield swing, t, found.get(t)
        swing = None


rng, pool = np.random.default_rng(20261230), {}
for size in s.HOURS:
    for coin, b in s.load(size).items():
        for side in (1, -1):
            v = s.view(b, side)
            for sw, t, ob in breaks(v):
                if t >= SHOW and min(sw, ob if ob is not None else sw) > t - SHOW + 12:
                    pool.setdefault((side, ob is not None), []).append((size, coin, t, ob))
chosen = []
for side, yes, n in ((1, True, 8), (1, False, 2), (-1, True, 7), (-1, False, 3)):
    items = pool[side, yes]
    chosen += [(side, *items[k]) for k in rng.choice(len(items), n, replace=False)]
rng.shuffle(order := np.arange(20))
charts, key, data = [], [], {z: s.load(z) for z in s.HOURS}
for k in order:
    side, size, coin, t, ob = chosen[k]
    b, lo = data[size][coin], t - SHOW + 1
    bars = np.array([b.o[lo:t + 1], b.h[lo:t + 1], b.l[lo:t + 1], b.c[lo:t + 1]]).T
    bars = (bars - bars.min()) / (bars.max() - bars.min()) * 1000   # price hidden
    charts.append(dict(up=side > 0, bars=np.round(bars, 1).tolist()))
    key.append(dict(size=size, coin=coin, bar=int(t), up=side > 0, order_block=None if ob is None else int(ob - lo + 1)))
(s.HERE / "out" / "blind_charts.json").write_text(json.dumps(charts, separators=(",", ":")))
(s.HERE / "out" / "blind_key.json").write_text(json.dumps(key, indent=1))
print({k: len(v) for k, v in pool.items()}, len(charts), sum(x["order_block"] is None for x in key))
