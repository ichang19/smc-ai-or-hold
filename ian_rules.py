"""Exploratory, after study 4's result: rules inspired by Ian's 17 trades. They do NOT reproduce him: they picked his side
in 7 of the 12 charts where both traded, and his prices were no closer to swing levels than random ones ("fit").
python3 ian_rules.py fit    how often it agrees with his 25 decisions
python3 ian_rules.py run    simulate on all 12 coins, 4-hour bars, 2017 to 2026"""
import json, sys

import numpy as np
import pandas as pd

import human as h

s = h.s
LOOK, NEAR, WAIT, MIN_RR = 150, 1.5, 60, 2.0      # candles he saw; how far his waiting orders were; days open; his usual minimum reward
RISK = (0.7, 4.2)                                 # his smallest and largest stop, in average candle ranges


def swings(b):
    """Swing highs and lows with 3 candles on each side; bar index is when they are confirmed (3 bars later)."""
    H, L = pd.Series(b.h), pd.Series(b.l)
    hi = (H == H.rolling(7, center=True).max()).to_numpy()
    lo = (L == L.rolling(7, center=True).min()).to_numpy()
    return np.flatnonzero(hi), np.flatnonzero(lo)


def average_range(b):
    prev = np.r_[b.c[0], b.c[:-1]]
    return pd.Series(np.maximum(b.h, prev) - np.minimum(b.l, prev)).rolling(20).mean().to_numpy()


def long_plan(b, i, hi, lo, a):
    """Entry, stop, target for a long decided at the close of bar i, or None. Shorts use flipped prices."""
    ph, pl = (x[np.searchsorted(x, i - LOOK + 1):np.searchsorted(x, i - 3, side="right")] for x in (hi, lo))
    if len(pl) < 2 or not len(ph):
        return None
    now, levels = b.c[i], np.r_[b.h[ph], b.l[pl]]
    # a level that price turned at two or more times, at or just below the price
    close = levels[(levels <= now) & (levels >= now - NEAR * a)]
    close = [v for v in np.sort(close)[::-1] if (np.abs(levels - v) <= .3 * a).sum() >= 2]
    if not close:
        return None
    entry, target = close[0], b.h[max(i - 59, 0):i + 1].max()
    for low in np.sort(b.l[pl][b.l[pl] < entry])[::-1]:          # stop just under the first swing low that leaves enough room
        stop = low - .25 * a
        if entry - stop >= RISK[0] * a:
            break
    else:
        return None
    if entry - stop > RISK[1] * a or target - entry < MIN_RR * (entry - stop) or entry - stop < .005 * abs(entry):
        return None
    return entry, stop, target


class Side:
    def __init__(self, b, side):
        self.b, self.side = s.view(b, side), side
        self.hi, self.lo, self.a = *swings(self.b), average_range(b)

    def plan(self, i):
        return long_plan(self.b, i, self.hi, self.lo, self.a[i])


def decide(up, down, i):
    """The side with the better reward for its risk, or None."""
    best = None
    for x in (up, down):
        p = x.plan(i)
        if p and (best is None or (p[2] - p[0]) / (p[0] - p[1]) > best[2]):
            best = x, p, (p[2] - p[0]) / (p[0] - p[1])
    return best


def fit():
    ans, D = h.read(open(s.HERE / "answers_4.txt").read()), json.loads((s.HERE / "out" / "human_charts.json").read_text())[5:]
    tally, rng = dict(same=0, opposite=0, rule_skips=0, both_skip=0, rule_trades_his_skip=0), np.random.default_rng(0)
    near = [[], []]
    for n, t in ans.items():
        o, hi, lo, c = np.array(D[n - 1]["bars"]).T
        b = s.Bars(np.arange(150.), o, hi, lo, c, np.zeros(150, bool), np.zeros(150, bool), np.zeros(150))
        got = decide(Side(b, 1), Side(b, -1), 149)
        mine = got and got[0].side
        his = t and t["side"]
        k = ("both_skip" if not mine else "rule_trades_his_skip") if not his else "rule_skips" if not mine else "same" if mine == his else "opposite"
        tally[k] += 1
        if his:
            ph, pl = swings(b)
            lv, a = np.r_[b.h[ph], b.l[pl]], average_range(b)[-1]
            for v in (t["entry"] or 100, t["stop"], t["target"]):
                near[0].append(np.abs(lv - v).min() / a)
                near[1] += list(np.abs(lv[:, None] - rng.uniform(lo.min(), hi.max(), 200)).min(0) / a)
        print(n, "you", {None: "skip", 1: "long", -1: "short"}[his], "| rule", {None: "skip", 1: "long", -1: "short"}[mine],
              "" if not got else "entry %.2f stop %.2f target %.2f" % tuple(got[0].side * v for v in got[1]))
    print(tally)
    print("distance to a swing level, in candle ranges: yours %.2f, random price %.2f" % (np.median(near[0]), np.median(near[1])))


def simulate(b):
    """One trade at a time: a waiting order for up to 60 bars, then stop, target or 60 bars."""
    up, down, i, out = Side(b, 1), Side(b, -1), LOOK, []
    end = len(b.c) - 1
    while i < end:
        got = decide(up, down, i)
        if not got:
            i += 1
            continue
        x, (entry, stop, target), _ = got
        v, fill = x.b, None
        for j in range(i + 1, min(i + WAIT, end) + 1):
            if v.l[j] <= entry:
                fill = j
                break
            if v.h[j] >= target:
                break
        if fill is None or min(v.o[fill], entry) <= stop:
            i = j
            continue
        p = min(v.o[fill], entry)
        xi, px = s.exits(v, np.array([fill]), np.array([stop]), np.array([target]))
        u = abs(v.c[i]) / 100
        plan = dict(side=x.side, entry=x.side * entry / u, stop=x.side * stop / u, target=x.side * target / u)
        out.append(dict(i=i, t=b.t[i], result=float(s.net(p, px[0], x.side)) / ((entry - stop) / abs(entry)), plan=plan, exit=int(xi[0])))
        i = int(xi[0])
    return out


def compare(data, trades, begin, stop_at, n=1000, seed=20261231):
    """Random sets as in study 4 (same coin, quarter, side and distances). Every trade decided in the same week, in any
    coin, slides by the same random amount inside its quarter, so trades that bunch up stay bunched up."""
    rng, sets, shift = np.random.default_rng(seed), [], {}
    for x in trades:
        b = data[x["coin"]]
        pool = np.flatnonzero((b.q == b.q[x["i"]]) & (b.t >= begin) & (b.t < stop_at))
        move = shift.setdefault((int(b.q[x["i"]]), int(x["t"] // 168)), rng.random(n))
        at = pool[(np.searchsorted(pool, x["i"]) + (move * len(pool)).astype(int)) % len(pool)]
        sets.append(h.play(b, at, x["plan"]))
    r, rand = np.array([x["result"] for x in trades]), np.nanmean(np.array(sets), 0)
    side = np.array([x["plan"]["side"] for x in trades])
    return dict(trades=len(r), win_rate=float((r > 0).mean()), avg=float(r.mean()), random_avg=float(rand.mean()), random_95=np.percentile(rand, [2.5, 97.5]).tolist(),
                share_as_good=float((rand >= r.mean()).mean()), longs=float(r[side > 0].mean()), shorts=float(r[side < 0].mean()))


def run():
    data = s.load("4h", True)
    split, out, trades = s.hours_of("2022-01-01"), {}, []
    for coin, b in data.items():
        trades += [dict(x, coin=coin) for x in simulate(b)]
    for name, lo, hi in (("2017-2021", 0, split), ("2022-2026", split, 1e12)):
        out[name] = compare(data, [x for x in trades if lo <= x["t"] < hi], lo, hi)
    out["by_year"] = {}
    for x in trades:
        out["by_year"].setdefault(pd.Timestamp(x["t"] * 3600, unit="s").year, []).append(x["result"])
    out["by_year"] = {int(y): [len(v), float(np.mean(v))] for y, v in sorted(out["by_year"].items())}
    # how often do 13 trades from this rule do as well as Ian's 13 (+0.80)?
    r, rng = np.array([x["result"] for x in trades]), np.random.default_rng(1)
    out["13_trades_reach_ian"] = float((rng.choice(r, (100_000, 13)).mean(1) >= .8032).mean())
    (s.HERE / "out" / "ian_rules.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    fit() if sys.argv[1] == "fit" else run()
