"""Exploratory, after the result: is the AI's gain real, and where did it come from? python3 ai_review.py"""
import json

import numpy as np
import pandas as pd

import engine as e
import score_ai as s

A = [json.loads(x) for x in open(e.Path(__file__).parent / "out" / "ai_answers.jsonl")]
data = e.load(True)
o, c = s.panel(data, "o"), s.panel(data, "c")
rate, days, dates = e.tbill(data, o.index.to_numpy()), [a["day"] for a in A], list(o.index)
held, picks = [], []
for a in A:
    held = held if a["picks"] is None else a["picks"]
    picks.append(held)
col = {t: k for k, t in enumerate(e.ETFS)}
value = lambda p, cost=s.COST: s.weekly([{col[t] for t in x} for x in p], o, c, days, rate, cost).iloc[-1] - 1

# 1. separate calculation, trade by trade from raw prices, before costs: multiply weekly average returns, open to open
w, by = 1.0, {}
for k, p in enumerate(picks):
    a = dates.index(days[k]) + 1
    b = dates.index(days[k + 1]) + 1 if k + 1 < len(days) else None
    r = {t: (o[t].iloc[b] if b else c[t].iloc[-1]) / o[t].iloc[a] - 1 for t in p}
    if p:
        for t in p:
            by[t] = by.get(t, 0) + r[t] / len(p)
        w *= 1 + np.mean(list(r.values()))
print("before costs: main code %.4f, separate code %.4f" % (value(picks, 0), w - 1))

# 2. luck with other random draws
idx, ret = [{col[t] for t in p} for p in picks], value(picks)
for seed in (1, 2, 3):
    rng = np.random.default_rng(seed)
    print("seed", seed, "share as good %.3f" % np.mean([s.weekly(s.random_like(idx, rng), o, c, days, rate).iloc[-1] - 1 >= ret for _ in range(1000)]))

# 3. where it came from
print("adds most:", {t: round(v * 100, 1) for t, v in sorted(by.items(), key=lambda x: -x[1])[:6]}, "| costs most:", {t: round(v * 100, 1) for t, v in sorted(by.items(), key=lambda x: x[1])[:3]})
for drop in (["EWY"], ["EWT"], ["EWY", "EWT"]):
    print("without", drop, "%.3f" % value([[t for t in p if t not in drop] for p in picks]))

# 4. a rule with no AI: each week the same number of ETFs, the ones that rose most
for name, n in (("1 month", 21), ("3 months", 63), ("12 months", 252)):
    top = []
    for d, p in zip(days, picks):
        i = dates.index(d)
        top.append(list((c.iloc[i] / c.iloc[i - n] - 1).sort_values(ascending=False).index[:len(p)]))
    print("top past", name, "%.3f" % value(top), "overlap with AI %.2f" % np.mean([len(set(a) & set(b)) / len(a) for a, b in zip(top, picks) if a]))
full = {t: c[t].iloc[-1] / o[t].iloc[dates.index(days[0]) + 1] - 1 for t in e.ETFS}
print("best ETFs over the period:", {t: round(v * 100) for t, v in sorted(full.items(), key=lambda x: -x[1])[:5]})
curve = s.weekly(idx, o, c, days, rate)
hold = e.buy_and_hold(data, e.ETFS, curve.index[0], s.COST) / 1e5
smc = e.smc_portfolio(data, e.ETFS, curve.index[0], s.COST)[1] / 1e5
m = pd.DataFrame(dict(ai=curve, hold=hold, smc=smc)).ffill()
print((m.groupby(m.index.str[:7]).last() * 100).round(1).T.to_string())
