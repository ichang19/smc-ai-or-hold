"""Study 3, version 2 (RULES_3.md): order blocks from Ian's notes, longs and shorts, seven signs, one small model.
python3 study3_v2.py           build years only (up to 2021); learns and saves out/study3_model.json
python3 study3_v2.py --final   the one real test, 2022 to 2026, with the saved model"""
from __future__ import annotations

import json, sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

import study3 as v1
from study3 import COST, HOLD, HOURS, LIFE, MIN_RISK, OB_BACK, SIDE, Bars, exits, hours_of, load

HERE = Path(__file__).parent
SIGNS = ["sweep", "gap 2x", "fair value gap", "at a level", "slow return", "with the trend", "macro near"]
INPUTS = SIGNS + ["1-hour bars", "short"]
STRENGTHS, PICK_PCT, CLIP = (1, 10, 100, 1000), 67, (-1.5, 5)
SETS, SEED, LIMIT = 1000, 20261229, 0.05 / 3


@dataclass
class Trade:
    size: str
    coin: str
    side: int          # 1 long, -1 short
    i: int
    entry: float       # shorts: prices are stored flipped (negative), so one set of rules serves both sides
    stop: float
    target: float
    at_open: bool
    ob: int
    bos: int
    exit_i: int
    exit: float
    ret: float
    t: float           # entry bar's open time
    t_exit: float      # exit bar's close time
    finished: bool     # False if the data ended first
    x: np.ndarray = field(repr=False, default=None)

    @property
    def risk(self):
        return (self.entry - self.stop) / abs(self.entry)


def flip(b):
    return Bars(b.t, -b.o, -b.l, -b.h, -b.c, ~b.up, ~b.up_close, b.q)


def view(b, side):
    return b if side > 0 else flip(b)


def net(entry, px, side, cost=COST):
    if side > 0:
        return px * (1 - cost) / (entry * (1 + cost)) - 1
    return (-entry * (1 - cost) + px * (1 + cost)) / -entry


def event_days():
    d = pd.to_datetime(pd.read_csv(HERE / "events_crypto.csv", comment="#").date)
    return (d - pd.Timestamp(0)).dt.days.to_numpy()


def macro_near(t, events):
    day = (np.asarray(t) // 24).astype(int)
    return np.isin(day, events) | np.isin(day + 1, events)


def pivots(b):
    hi = pd.Series(b.h).rolling(SIDE).max().to_numpy()
    lo = pd.Series(b.l).rolling(SIDE).min().to_numpy()
    k = np.arange(SIDE, len(b.c) - SIDE)
    return k[(b.h[k] > hi[k - 1]) & (b.h[k] > hi[k + SIDE])], k[(b.l[k] < lo[k - 1]) & (b.l[k] < lo[k + SIDE])]


def find_setups(b):
    """(swing high, order block, break), rules 1 to 4."""
    out, swing = [], None
    roll = pd.Series(b.h).rolling(SIDE).max().to_numpy()
    for t in range(2 * SIDE, len(b.c)):
        k = t - SIDE
        if b.h[k] > roll[k - 1] and b.h[k] > roll[t]:
            swing = k
        if swing is None or b.c[t] <= b.h[swing]:
            continue
        s, swing = swing, None
        start = t - 1 - int(np.argmin(b.l[s + 1:t][::-1]))
        ob = next((i for i in range(start, max(start - OB_BACK, 0) - 1, -1) if b.c[i] < b.o[i]), None)
        if ob is not None and b.l[ob + 1:t + 1].min() >= b.l[ob]:
            out.append((s, ob, t))
    return out


def candidates(b, size, coin, side, events):
    """Every order block trade that would fill, before the one-open-trade rule."""
    b = view(b, side)
    highs, lows = pivots(b)
    body, out = np.abs(b.c - b.o), []
    for s, ob, bos in find_setups(b):
        i = next((i for i in range(bos + 1, min(bos + LIFE + 1, len(b.c))) if b.o[i] <= b.l[ob] or b.l[i] <= b.h[ob]), None)
        if i is None or b.o[i] <= b.l[ob]:
            continue
        p, stop, target = float(min(b.o[i], b.h[ob])), float(b.l[ob]), float(b.h[ob:i].max())
        if (p - stop) / abs(p) < MIN_RISK or target - p < p - stop:
            continue
        top = ob + int(np.argmax(b.h[ob:i]))
        old_low = lows[lows + SIDE < ob]
        old_high = highs[(highs + SIDE < ob) & (highs != s)]
        levels = np.r_[b.h[old_high[old_high >= ob - 200]], b.l[old_low[old_low >= ob - 200]]]
        after = slice(ob + 1, min(ob + 4, i))
        x = [len(old_low) > 0 and b.l[ob] < b.l[old_low[-1]],
             ((body[after] >= 2 * body[ob]) & (b.c[after] > b.o[after])).any(),
             (b.l[ob + 2:bos + 1] > b.h[ob:bos - 1]).any(),
             ((levels >= b.l[ob]) & (levels <= b.h[ob])).any(),
             i - top >= top - ob, b.up[i], macro_near(b.t[i], events), size == "1h", side < 0]
        xi, px = exits(b, np.array([i]), np.array([stop]), np.array([target]))
        j, px = int(xi[0]), float(px[0])
        out.append(Trade(size, coin, side, i, p, stop, target, bool(b.o[i] <= b.h[ob]), ob, bos, j, px, float(net(p, px, side)),
                         b.t[i], b.t[j] + HOURS[size], not (j == len(b.c) - 1 and b.l[j] > stop and (b.h[j] < target or j == i) and j < i + HOLD),
                         np.array(x, float)))
    return out


def one_at_a_time(cands, begin=0.0):
    """Rule 10: one open trade per coin and bar size."""
    out, busy = [], {}
    for c in sorted(cands, key=lambda c: (c.i, -c.bos, -c.side)):
        if c.t >= begin and c.i > busy.get((c.size, c.coin), -1):
            busy[c.size, c.coin] = c.exit_i
            out.append(c)
    return sorted(out, key=lambda c: c.t)


# ---- model ----

def matrix(trades):
    return np.array([t.x for t in trades]), np.array([t.ret / t.risk for t in trades])


def fit(trades, strength):
    x, y = matrix(trades)
    y, mid = np.clip(y, *CLIP), x.mean(0)
    xc = x - mid
    w = np.linalg.solve(xc.T @ xc + strength * np.eye(x.shape[1]), xc.T @ (y - y.mean()))
    base = y.mean() - mid @ w
    return dict(strength=strength, weights=w.tolist(), base=float(base), cutoff=float(np.percentile(base + x @ w, PICK_PCT)), trained_on=len(trades))


def pick(cands, model, begin):
    w = np.array(model["weights"])
    # a hair of slack: equal scores can differ in the last decimal place
    return one_at_a_time([c for c in cands if model["base"] + c.x @ w >= model["cutoff"] - 1e-9], begin)


# ---- scoring ----

def random_sets(data, trades, begin, events, matched=False, friendly=False, cost=COST, n=SETS, seed=SEED):
    rng, total, pools, groups = np.random.default_rng(seed), np.zeros(n), {}, {}
    views = {}
    for t in trades:
        groups.setdefault(t.t, []).append(t)

    def seen(t):
        key = t.size, t.coin, t.side
        if key not in views:
            views[key] = view(data[t.size][t.coin], t.side)
        return views[key]

    def pool(t):
        b = data[t.size][t.coin]
        key = t.size, t.coin, b.q[t.i], matched and (bool(b.up[t.i]), bool(macro_near(t.t, events)))
        if key not in pools:
            m = (b.q == key[2]) & (b.t >= begin)
            if matched:
                m &= (b.up == key[3][0]) & (macro_near(b.t, events) == key[3][1])
            pools[key] = b.t[m]
        return pools[key]

    alone = 0
    for group in groups.values():
        both = pool(group[0])
        for t in group[1:]:
            both = np.intersect1d(both, pool(t))
        shared = len(both) >= 20
        alone += not shared
        draw = rng.choice(both, n) if shared else None
        for t in group:
            b = seen(t)
            i = np.searchsorted(b.t, draw if shared else rng.choice(pool(t), n))
            p = b.o[i]
            total += net(p, exits(b, i, p * (t.stop / t.entry), p * (t.target / t.entry), friendly)[1], t.side, cost)
    return total / len(trades), alone


def against_random(data, trades, begin, events, **k):
    if k.get("friendly"):
        r = [net(t.entry, exits(view(data[t.size][t.coin], t.side), np.array([t.i]), np.array([t.stop]), np.array([t.target]), True, t.at_open)[1][0], t.side) for t in trades]
    else:
        r = [net(t.entry, t.exit, t.side, k.get("cost", COST)) for t in trades]
    rand, alone = random_sets(data, trades, begin, events, **k)
    return dict(avg=float(np.mean(r)), random_avg=rand.mean(), random_95=np.percentile(rand, [2.5, 97.5]).tolist(),
                share_as_good=(rand >= np.mean(r)).mean(), groups_drawn_alone=alone)


def score(data, trades, begin, events):
    a, b = against_random(data, trades, begin, events), against_random(data, trades, begin, events, matched=True)
    year = lambda t: pd.Timestamp(t.t * 3600, unit="s").year
    risk = np.array([t.risk for t in trades])
    out = dict(trades=len(trades), win_rate=np.mean([t.ret > 0 for t in trades]), avg_per_risk=np.mean([t.ret / t.risk for t in trades]),
               median_stop=np.median(risk), cost_share_of_risk=np.median(2 * COST / risk), check_A=a, check_B=b,
               passed=bool(max(a["share_as_good"], b["share_as_good"]) < LIMIT),
               half_cost=against_random(data, trades, begin, events, cost=COST / 2),
               side_check=against_random(data, trades, begin, events, friendly=True),
               by_year={y: [len(v), float(np.mean(v))] for y in sorted({year(t) for t in trades}) for v in [[t.ret for t in trades if year(t) == y]]})
    for name, side in (("longs", 1), ("shorts", -1)):
        part = [t for t in trades if t.side == side]
        if part:
            out[name] = dict(trades=len(part), **against_random(data, part, begin, events))
    return out


def model_value(plain, picks, n=SETS, seed=SEED):
    """Picks against the same number of plain trades drawn at random."""
    rng, r = np.random.default_rng(seed), np.array([t.ret for t in plain])
    if not picks:
        return None
    draws = np.array([rng.choice(r, min(len(picks), len(r)), replace=False).mean() for _ in range(n)])
    avg = float(np.mean([t.ret for t in picks]))
    return dict(picks_avg=avg, plain_avg=float(r.mean()), share_as_good=float((draws >= avg).mean()))


def sign_table(trades, n=1000, seed=SEED):
    """Average result per unit of risk with and without each sign; the gap's 95% range resamples whole weeks."""
    x, y = matrix(trades)
    week = np.array([t.t // 168 for t in trades])
    weeks = [np.flatnonzero(week == w) for w in np.unique(week)]
    rng, out = np.random.default_rng(seed), {}
    draws = [np.concatenate([weeks[k] for k in rng.integers(0, len(weeks), len(weeks))]) for _ in range(n)]
    for k, name in enumerate(INPUTS):
        yes = x[:, k] > 0
        gap = [y[d][yes[d]].mean() - y[d][~yes[d]].mean() for d in draws if yes[d].any() and not yes[d].all()]
        out[name] = dict(share=yes.mean(), with_sign=y[yes].mean(), without=y[~yes].mean(), gap_95=np.percentile(gap, [2.5, 97.5]).tolist())
    return out


def account(data, trades, begin):
    """Each coin gets 1/12 of the money: its trades (cash between them) against holding the coin."""
    times = np.unique(np.concatenate([b.t[b.t >= begin] for b in data.values()]))
    ours, hold = np.zeros(len(times)), np.zeros(len(times))
    inside = 0.0
    for coin, b in data.items():
        first, cash = np.searchsorted(b.t, begin), 1.0
        value, held = np.ones(len(b.c)), np.zeros(len(b.c), bool)
        at = first
        for t in (t for t in trades if t.coin == coin):
            value[at:t.i] = cash
            value[t.i:t.exit_i] = cash * (1 + net(t.entry, t.side * b.c[t.i:t.exit_i], t.side))
            cash *= 1 + t.ret
            held[t.i:t.exit_i + 1] = True
            at = t.exit_i
        value[at:] = cash
        pos = np.searchsorted(b.t, times, side="right") - 1
        ours += np.where(pos >= first, value[pos], 1.0) / len(data)
        hold += np.where(pos >= first, b.c[pos] / (b.o[first] * (1 + COST)), 1.0) / len(data)
        inside += held[first:].mean() / len(data)
    res = lambda v: dict(total_return=v[-1] - 1, worst_drop=(np.r_[1, v] / np.maximum.accumulate(np.r_[1, v]) - 1).min(),
                         year_end={int(y): float(g.iloc[-1]) for y, g in pd.Series(v).groupby(pd.to_datetime(times * 3600, unit="s").year)})
    return dict(time_in_market=inside, order_blocks=res(ours), hold=res(hold))


def everything(final=False):
    events, data, cands = event_days(), {z: load(z, final) for z in HOURS}, []
    for z, coins in data.items():
        for coin, b in coins.items():
            cands += candidates(b, z, coin, 1, events) + candidates(b, z, coin, -1, events)
    return data, events, cands


if __name__ == "__main__":
    final = "--final" in sys.argv
    model_file, out = HERE / "out" / "study3_model.json", HERE / "out" / f"study3_v2_{'final' if final else 'build'}.json"
    if final and out.exists():
        sys.exit(f"The final test was already run. See {out}")
    if final and not model_file.exists():
        sys.exit("No saved model. Run the build years first.")
    data, events, cands = everything(final)
    res = {}
    if final:
        begin, model = hours_of("2022-01-01"), json.loads(model_file.read_text())
        plain, picks = one_at_a_time(cands, begin), pick(cands, model, begin)
    else:
        begin, tune = 0.0, hours_of("2020-01-01")
        plain = one_at_a_time(cands)
        learn = [t for t in plain if t.t_exit <= tune]
        tries = {}
        for s in STRENGTHS:
            m = fit(learn, s)
            got = pick(cands, m, tune)
            tries[s] = dict(picks=len(got), per_risk=float(np.mean([t.ret / t.risk for t in got])), avg=float(np.mean([t.ret for t in got])))
        best = max(STRENGTHS, key=lambda s: tries[s]["per_risk"])
        first = fit(learn, best)
        picks, begin_picks = pick(cands, first, tune), tune
        model = fit([t for t in plain if t.finished], best)
        model["inputs"] = INPUTS
        model_file.write_text(json.dumps(model, indent=1))
        res["tuning"] = dict(tries=tries, chosen=best, learned_on=len(learn), first_weights=dict(zip(INPUTS, first["weights"])))
    res["model"] = dict(zip(INPUTS, model["weights"])) | {k: model[k] for k in ("strength", "base", "cutoff", "trained_on")}
    for z in HOURS:
        some = [t for t in plain if t.size == z]
        res[f"plain {z}"] = score(data, some, begin, events) | {"account": account(data[z], some, begin)}
    b2 = begin if final else begin_picks
    res["model picks"] = score(data, picks, b2, events) if picks else None
    res["did the model help"] = model_value([t for t in plain if t.t >= b2], picks)
    res["signs"] = sign_table(plain)
    out.write_text(json.dumps(res, indent=1, default=float))
    print(out.read_text())
