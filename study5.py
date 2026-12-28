"""Study 5 (RULES_5.md): Ian's method across timeframes, only when 5 or more signs agree.
python3 study5.py practice   the 12 old coins (building and checking)
python3 study5.py test       the 12 new coins: the one real test"""
from __future__ import annotations

import json, sys, types
from dataclasses import asdict, dataclass
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

import method_sim as ms
from get_crypto_15m import FOLDER, PRACTICE, TEST

HERE, COST, SETS, SEED = Path(__file__).parent, ms.s.COST, 1000, 20270102
DAY, BACK, NEED = 96, 150, 5                      # 15-minute bars in a day; bars of history for levels; signs needed
SIGNS = ["15m sign", "weekly trend", "daily trend", "daily level", "4h level", "1h level", "channel", "sweep", "1h sign"]
# the same trade engine as method_sim.py (orders live 24 bars = 6 hours here), held for up to 10 days of 15-minute bars
play = types.FunctionType(ms.play.__code__, {**vars(ms), "HOLD": 10 * DAY}, "play")


@dataclass
class Bars:
    t: np.ndarray      # open time in hours since 1970
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    end: np.ndarray    # close time
    q: np.ndarray = None


@dataclass
class Signal:
    coin: str
    side: int
    i: int
    t: float
    entry: float       # prices are flipped (negative) for shorts
    stop: float
    t1: float
    t2: float
    share1: float
    signs: list        # nine 0/1 values, in the order of SIGNS


def flip(b, side):
    return b if side > 0 else Bars(b.t, -b.o, -b.l, -b.h, -b.c, b.end, b.q)


def load(coin):
    df = pd.read_csv(FOLDER / f"{coin}.csv")
    ts = pd.to_datetime(df.date)
    t = ((ts - pd.Timestamp(0)).dt.total_seconds() / 3600).to_numpy()
    return Bars(t, *(df[k].to_numpy(float) for k in ("open", "high", "low", "close")), t + .25, (ts.dt.year * 4 + ts.dt.quarter).to_numpy())


def combine(b, hours):
    shift = 72 if hours == 168 else 0              # 1970-01-01 was a Thursday; weeks start on Monday
    key = np.floor((b.t + shift) / hours)
    first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    last = np.r_[first[1:], len(key)] - 1
    t = key[first] * hours - shift
    return Bars(t, b.o[first], np.maximum.reduceat(b.h, first), np.minimum.reduceat(b.l, first), b.c[last], t + hours)


def average_range(b):
    prev = np.r_[b.c[0], b.c[:-1]]
    return pd.Series(np.maximum(b.h, prev) - np.minimum(b.l, prev)).rolling(20).mean().to_numpy()


def pivots(b, n):
    hi, lo = pd.Series(b.h).rolling(n).max().to_numpy(), pd.Series(b.l).rolling(n).min().to_numpy()
    k = np.arange(n, len(b.c) - n)
    return k[(b.h[k] > hi[k - 1]) & (b.h[k] > hi[k + n])], k[(b.l[k] < lo[k - 1]) & (b.l[k] < lo[k + n])]


class Frame:
    """One timeframe, one side."""
    def __init__(self, b, n):
        self.b, self.n, self.a = b, n, average_range(b)
        self.hi, self.lo = pivots(b, n)

    def at(self, now):
        """Index of the last bar that has closed."""
        return int(np.searchsorted(self.b.end, now, side="right")) - 1

    def levels(self, j):
        """(swing prices, their times, channel line prices) known when bar j has closed."""
        hi, lo = (x[np.searchsorted(x, j - BACK, side="right"):np.searchsorted(x, j - self.n, side="right")] for x in (self.hi, self.lo))
        price, when, lines = np.r_[self.b.h[hi], self.b.l[lo]], np.r_[self.b.t[hi], self.b.t[lo]], []
        if len(hi) >= 2 and len(lo) >= 2:
            ends = []
            for x, p in ((hi[-2:], self.b.h), (lo[-2:], self.b.l)):
                slope = (p[x[1]] - p[x[0]]) / (x[1] - x[0])
                ends.append((p[x[1]] + slope * (j - x[1]), slope))
            width = ends[0][0] - ends[1][0]
            if width >= 3 * self.a[j] and abs(ends[0][1] - ends[1][1]) * BACK < .5 * width:
                lines = [ends[0][0], ends[1][0]]
        return price, when, np.array(lines)


def clear_signs(b, a):
    """(bar that completes the gap, order block bar) for every clear order block + gap upward."""
    body, out = np.abs(b.c - b.o), []
    for i in np.flatnonzero((b.l[2:] > b.h[:-2]) & (b.c[1:-1] > b.o[1:-1]) & (body[1:-1] >= a[1:-1])) + 2:
        ob = next((k for k in range(i - 2, max(i - 12, -1), -1) if b.c[k] < b.o[k]), None)
        if ob is not None and body[i - 1] >= 2 * body[ob]:
            out.append((int(i), ob))
    return out


def find(raw, coin, side):
    b = flip(raw, side)
    frames = {n: Frame(flip(combine(raw, h), side), k) for n, h, k in (("1h", 1, 10), ("4h", 4, 10), ("1d", 24, 5), ("1w", 168, 5))}
    a, day, week = average_range(b), frames["1d"].b, frames["1w"].b
    day_avg, week_avg = (pd.Series(x.c).rolling(n).mean().to_numpy() for x, n in ((day, 20), (week, 10)))
    hour = frames["1h"].b
    hour_signs = clear_signs(hour, frames["1h"].a)
    hour_done = np.array([hour.end[k] for k, _ in hour_signs])
    out = []
    for i, _ in clear_signs(b, a):
        now = b.end[i]
        if i < 3 * DAY:
            continue
        at = {n: f.at(now) for n, f in frames.items()}
        if at["1w"] < 9 or at["1d"] < 30 or at["4h"] < 30:
            continue
        low = i - DAY + int(np.argmin(b.l[i - DAY:i + 1]))
        bottom, peak, close = b.l[low], b.c[low - 2 * DAY:low].max(), b.c[i]
        known = {n: frames[n].levels(at[n]) for n in ("1h", "4h", "1d")}

        def back_to(levels, r):
            levels = np.asarray(levels)
            return levels[(levels - r <= bottom) & (bottom <= levels + .25 * r) & (close > levels) & (peak >= levels + .5 * r)] if len(levels) else levels

        r = {n: frames[n].a[at[n]] for n in known}
        hit = {n: back_to(known[n][0], r[n]) for n in known}
        line = np.concatenate([back_to(known[n][2], r[n]) for n in known])
        every = np.concatenate([*hit.values(), line])
        recent = np.flatnonzero((hour_done <= now) & (hour_done > now - 24))
        small = any(b.l[np.searchsorted(b.t, hour_done[k]):i + 1].min(initial=np.inf) >= hour.l[hour_signs[k][1]] for k in recent)
        signs = [1, week.c[at["1w"]] > week_avg[at["1w"]], day.c[at["1d"]] > day_avg[at["1d"]], len(hit["1d"]) > 0, len(hit["4h"]) > 0, len(hit["1h"]) > 0,
                 len(line) > 0, bool((bottom < every).any()), small]

        entry, stop = b.l[i], bottom - .5 * r["1h"]
        risk = entry - stop
        if risk < .01 * abs(entry) or risk > 2 * r["4h"]:
            continue
        price, when = (np.r_[known["4h"][k], known["1d"][k]] for k in (0, 1))
        above = np.sort(np.r_[price, known["4h"][2], known["1d"][2]])
        above = above[above >= entry + risk]
        if not len(above):
            continue
        t1 = above[0]
        near = when[np.abs(price - t1) <= .5 * r["4h"]]
        rest = above[above >= t1 + .5 * r["4h"]]
        out.append(Signal(coin, side, i, float(b.t[i]), float(entry), float(stop), float(t1), float(rest[0] if len(rest) else 2 * t1 - entry),
                          1.0 if len(near) >= 2 and near.max() - near.min() >= 120 else .75, [int(x) for x in signs]))
    return out


def wanted(x):
    return sum(x.signs) >= NEED and any(x.signs[3:7])


def simulate(raw, signals):
    """One open trade at a time in one coin."""
    out, busy, view = [], -1, {d: flip(raw, d) for d in (1, -1)}
    for x in sorted(signals, key=lambda x: (x.i, -x.side)):
        if x.i > busy:
            r, over = play(view[x.side], np.array([x.i]), *(np.array([v]) for v in (x.entry, x.stop, x.t1, x.t2, x.share1)), x.side)
            busy = int(over[0])
            if not np.isnan(r[0]):
                out.append((x, float(r[0])))
    return out


def random_sum(raw, trades, begin):
    """For one coin: summed results and filled counts of its trades in each random set. Same week, same slide (in every coin)."""
    total, count, view = np.zeros(SETS), np.zeros(SETS), {d: flip(raw, d) for d in (1, -1)}
    for x, _ in trades:
        v, q = view[x.side], raw.q[x.i]
        pool = np.flatnonzero((raw.q == q) & (raw.t >= begin))
        move = np.random.default_rng([SEED, int(q), int(x.t // 168)]).random(SETS)
        at = pool[(np.searchsorted(pool, x.i) + (move * len(pool)).astype(int)) % len(pool)]
        k = v.c[at] / v.c[x.i]
        r, _ = play(v, at, x.entry * k, x.stop * k, x.t1 * k, x.t2 * k, np.full(SETS, x.share1), x.side)
        total += np.nan_to_num(r)
        count += ~np.isnan(r)
    return total, count


def one_coin(job):
    coin, begin = job
    raw = load(coin)
    signals = [x for d in (1, -1) for x in find(raw, coin, d) if x.t >= begin]
    trades = simulate(raw, [x for x in signals if wanted(x)])
    by_count = {n: [r for _, r in simulate(raw, [x for x in signals if sum(x.signs) == n])] for n in range(1, 10)}
    return coin, len(signals), [(asdict(x), r) for x, r in trades], by_count, *random_sum(raw, trades, begin)


def report(parts):
    trades = [(x, r) for p in parts for x, r in p[2]]
    r = np.array([v for _, v in trades])
    rand = sum(p[4] for p in parts) / sum(p[5] for p in parts)
    mean = lambda v: [len(v), float(np.mean(v)) if len(v) else None]
    year = lambda x: int(pd.Timestamp(x["t"] * 3600, unit="s").year)
    out = dict(signals=sum(p[1] for p in parts), trades=len(r), win_rate=float((r > 0).mean()), avg=float(r.mean()), random_avg=float(rand.mean()),
               random_95=np.percentile(rand, [2.5, 97.5]).tolist(), share_as_good=float((rand >= r.mean()).mean()),
               cost_share_of_risk=float(np.median([2 * COST * abs(x["entry"]) / (x["entry"] - x["stop"]) for x, _ in trades])),
               longs=mean([v for x, v in trades if x["side"] > 0]), shorts=mean([v for x, v in trades if x["side"] < 0]),
               by_count={n: mean([v for p in parts for v in p[3][n]]) for n in range(1, 10)},
               signs={s: dict(with_sign=mean([v for x, v in trades if x["signs"][k]]), without=mean([v for x, v in trades if not x["signs"][k]])) for k, s in enumerate(SIGNS)},
               by_year={y: mean([v for x, v in trades if year(x) == y]) for y in sorted({year(x) for x, _ in trades})}, by_coin={p[0]: mean([v for _, v in p[2]]) for p in parts})
    out["passed"] = bool(out["share_as_good"] < .05 and out["avg"] > 0)
    return out


if __name__ == "__main__":
    kind = sys.argv[1]
    coins, begin = (TEST, 24 * (pd.Timestamp("2021-01-01") - pd.Timestamp(0)).days) if kind == "test" else (PRACTICE, 0)
    out = HERE / "out" / f"study5_{kind}.json"
    if kind == "test" and out.exists():
        sys.exit(f"The real test was already run. See {out}")
    with Pool(4) as p:
        parts = p.map(one_coin, [(c, begin) for c in coins if (FOLDER / f"{c}.csv").exists()], chunksize=1)
    res = report(parts)
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
