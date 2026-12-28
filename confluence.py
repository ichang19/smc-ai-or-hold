"""Exploratory, after the results: do trades do better when more signs line up? Counts the seven signs of RULES_3.md."""
import json

import numpy as np

import checks as c
import study3_v2 as s

res = {}
for name, final in (("up to 2021", False), ("2022-2026", True)):
    data, events, cands = s.everything(final)
    begin = c.BEGIN if final else 0.0
    trades = s.one_at_a_time(cands, begin)
    count = np.array([t.x[:7].sum() for t in trades])
    for label, lo, hi in (("0-1", 0, 1), ("2", 2, 2), ("3", 3, 3), ("4", 4, 4), ("5-7", 5, 7)):
        some = [t for t, k in zip(trades, count) if lo <= k <= hi]
        a = s.against_random(data, some, begin, events)
        res[f"{name}, {label} signs"] = dict(trades=len(some), win=np.mean([t.ret > 0 for t in some]), avg=a["avg"], random=a["random_avg"], share_as_good=a["share_as_good"],
                                             per_risk=np.mean([t.ret / t.risk for t in some]), se=np.std([t.ret / t.risk for t in some]) / len(some) ** .5)
(s.HERE / "out" / "confluence.json").write_text(json.dumps(res, indent=1, default=float))
for k, v in res.items(): print(k, {a: round(float(b), 4) for a, b in v.items()})
