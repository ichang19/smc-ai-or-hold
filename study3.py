"""Study 3, version 1: retired after the build years, never run on the test years. See study3_v2.py.
Version 2 reuses the loading and exit code here. python3 study3.py repeats the build-year run (up to 2021)."""
from __future__ import annotations

import collections, json, sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

BUILD_END, TEST_START = "2022-01-01 00:00", "2022-01-01 00:00"
SIDE, OB_BACK, LIFE, HOLD, MIN_RISK, COST = 10, 10, 60, 60, 0.005, 0.0015
SETS, SEED = 1000, 20261229
HOURS = {"4h": 4, "1h": 1}


@dataclass
class Bars:
    t: np.ndarray    # open time, hours since 1970
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray
    up: np.ndarray        # rule 1 as known when the bar opens
    up_close: np.ndarray  # rule 1 as known when the bar closes
    q: np.ndarray         # calendar quarter


@dataclass
class Trade:
    coin: str
    i: int
    entry: float
    stop: float
    target: float
    at_open: bool
    swing: int
    start: int
    ob: int
    bos: int
    exit_i: int = 0
    exit: float = 0.0
    ret: float = 0.0


def make_bars(t, o, h, l, c, hours):
    day = t // 24
    closes = pd.Series(c).groupby(day).last()
    above = closes > closes.rolling(50).mean()
    days, flags = above.index.to_numpy(), above.to_numpy()

    def known(when):  # last day that has finished by `when`
        k = np.searchsorted(days, when // 24, side="left") - 1
        return np.where(k >= 0, flags[np.maximum(k, 0)], False)

    ts = pd.to_datetime(t * 3600, unit="s")
    return Bars(t, o, h, l, c, known(t), known(t + hours), (ts.year * 4 + ts.quarter).to_numpy())


def load(size, final=False):
    df = pd.read_csv(Path(__file__).parent / "data" / f"crypto_{size}.csv")
    if not final:
        df = df[df.date < BUILD_END]
    df["t"] = (pd.to_datetime(df.date) - pd.Timestamp(0)).dt.total_seconds() / 3600
    return {c: make_bars(*(g[k].to_numpy(float) for k in ("t", "open", "high", "low", "close")), HOURS[size])
            for c, g in df.sort_values("t").groupby("ticker", sort=False)}


def hours_of(text):
    return pd.Timestamp(text).timestamp() / 3600


def find_setups(b):
    """(swing, start of move, order block, break) as bar indexes, in order of the break."""
    out, swing = [], None
    roll = pd.Series(b.h).rolling(SIDE).max().to_numpy()
    for t in range(2 * SIDE, len(b.c)):
        k = t - SIDE
        if b.h[k] > roll[k - 1] and b.h[k] > roll[t]:
            swing = k
        if swing is None or b.c[t] <= b.h[swing]:
            continue
        s, swing = swing, None
        if not b.up_close[t]:
            continue
        move = b.l[s + 1:t]
        start = t - 1 - int(np.argmin(move[::-1]))
        ob = next((i for i in range(start, max(start - OB_BACK, 0) - 1, -1) if b.c[i] < b.o[i]), None)
        if ob is None or not (b.l[start + 2:t + 1] > b.h[start:t - 1]).any():
            continue
        out.append((s, start, ob, t))
    return out


def exits(b, i, stop, target, friendly=False, at_open=True):
    """Exit bar and price for arrays of trades in one coin."""
    end = len(b.c) - 1
    last = np.minimum(i + HOLD, end)
    px, xi = np.full(len(i), np.nan), last.copy()
    for k in range(HOLD + 1):
        live = np.flatnonzero(np.isnan(px) & (i + k <= last))
        if not len(live):
            break
        j, st, tg = i[live] + k, stop[live], target[live]
        hit_s, hit_t = b.l[j] <= st, b.h[j] >= tg
        if k == 0 and not (friendly and at_open):
            hit_t[:] = False
        s_px = st if k == 0 else np.minimum(b.o[j], st)
        price = np.where(hit_t, tg, s_px) if friendly else np.where(hit_s, s_px, tg)
        done = hit_s | hit_t
        px[live[done]], xi[live[done]] = price[done], j[done]
    rest = np.isnan(px)
    px[rest] = b.c[last[rest]]
    return xi, px


def net(entry, px, cost=COST):
    return px * (1 - cost) / (entry * (1 + cost)) - 1


def trades_for(b, coin, begin):
    waiting, live, out, busy = find_setups(b), [], [], -1
    w = 0
    for i in range(len(b.c)):
        keep, fills = [], []
        for s in live:
            stop = b.l[s[1]]
            if i > s[3] + LIFE or b.o[i] <= stop:
                continue
            (keep if b.l[i] > b.h[s[2]] else fills).append(s)
        live = keep
        for sw, start, ob, bos in sorted(fills, key=lambda s: -s[3]):
            p, stop, target = min(b.o[i], b.h[ob]), b.l[start], b.h[start:i].max()
            if b.t[i] < begin or i <= busy or (p - stop) / p < MIN_RISK or target - p < p - stop:
                continue
            xi, px = exits(b, np.array([i]), np.array([stop]), np.array([target]))
            out.append(Trade(coin, i, p, stop, target, bool(b.o[i] <= b.h[ob]), sw, start, ob, bos, int(xi[0]), float(px[0]), float(net(p, px[0]))))
            busy = out[-1].exit_i
            break
        while w < len(waiting) and waiting[w][3] <= i:
            live.append(waiting[w])
            w += 1
    return out


def random_sets(data, trades, begin, uptrend_only=False, friendly=False, cost=COST, n=SETS, seed=SEED):
    """Average net return of n random sets. Trades that opened on the same bar move together."""
    rng, total, pools, groups, split = np.random.default_rng(seed), np.zeros(n), {}, {}, 0
    for t in trades:
        groups.setdefault(data[t.coin].t[t.i], []).append(t)

    def pool(coin, q):
        if (coin, q) not in pools:
            b = data[coin]
            m = (b.q == q) & (b.t >= begin)
            pools[coin, q] = b.t[m & b.up] if uptrend_only else b.t[m]
        return pools[coin, q]

    for group in groups.values():
        q = data[group[0].coin].q[group[0].i]
        both = pool(group[0].coin, q)
        for t in group[1:]:
            both = np.intersect1d(both, pool(t.coin, q))
        shared = len(both) >= 20
        split += not shared
        draw = rng.choice(both, n) if shared else None
        for t in group:
            b = data[t.coin]
            own = pool(t.coin, q)
            pick = draw if shared else rng.choice(own if len(own) else b.t[[t.i]], n)
            i = np.searchsorted(b.t, pick)
            p = b.o[i]
            total += net(p, exits(b, i, p * (t.stop / t.entry), p * (t.target / t.entry), friendly)[1], cost)
    return total / len(trades), split


def compare(data, trades, begin, **k):
    cost = k.get("cost", COST)
    if k.get("friendly"):
        r = np.array([net(t.entry, exits(data[t.coin], np.array([t.i]), np.array([t.stop]), np.array([t.target]), True, t.at_open)[1][0]) for t in trades])
    else:
        r = np.array([net(t.entry, t.exit, cost) for t in trades])
    rand, split = random_sets(data, trades, begin, **k)
    return dict(smc_avg=r.mean(), random_avg=rand.mean(), random_95=np.percentile(rand, [2.5, 97.5]).tolist(),
                share_as_good=(rand >= r.mean()).mean(), groups_split=split)


def account(data, trades, begin):
    """Each coin gets 1/12 of the money: SMC (cash between trades) against holding."""
    times = np.unique(np.concatenate([b.t[b.t >= begin] for b in data.values()]))
    smc, hold, inside = np.zeros(len(times)), np.zeros(len(times)), 0.0
    for coin, b in data.items():
        first = np.searchsorted(b.t, begin)
        cash, value, held = 1.0, np.ones(len(b.c)), np.zeros(len(b.c), bool)
        at = first
        for t in (x for x in trades if x.coin == coin):
            value[at:t.i] = cash
            units = cash / (t.entry * (1 + COST))
            value[t.i:t.exit_i] = units * b.c[t.i:t.exit_i]
            cash = units * t.exit * (1 - COST)
            held[t.i:t.exit_i + 1] = True
            at = t.exit_i
        value[at:] = cash
        pos = np.searchsorted(b.t, times, side="right") - 1
        smc += np.where(pos >= first, value[pos], 1.0)
        hold += np.where(pos >= first, b.c[pos] / (b.o[first] * (1 + COST)), 1.0)
        inside += held[first:].mean() / len(data)
    out = {"smc_time_in_market": inside}
    for name, v in (("smc", smc / len(data)), ("hold", hold / len(data))):
        path = np.r_[1.0, v]
        out[name] = dict(total_return=v[-1] - 1, worst_drop=(path / np.maximum.accumulate(path) - 1).min(),
                         year_end={int(y): float(g.iloc[-1]) for y, g in pd.Series(v).groupby(pd.to_datetime(times * 3600, unit="s").year)})
    return out


def run(size, final):
    data = load(size, final)
    begin = hours_of(TEST_START) if final else 0.0
    trades = [t for c, b in data.items() for t in trades_for(b, c, begin)]
    risk = np.array([1 - t.stop / t.entry for t in trades])
    year = lambda t: int(pd.Timestamp(data[t.coin].t[t.i] * 3600, unit="s").year)
    by_year = collections.defaultdict(list)
    for t in trades:
        by_year[year(t)].append(t.ret)
    return data, trades, dict(
        trades=len(trades), win_rate=np.mean([t.ret > 0 for t in trades]), median_stop=np.median(risk),
        cost_share_of_risk=np.median(2 * COST / risk), bars_held=np.mean([t.exit_i - t.i for t in trades]),
        check_A=compare(data, trades, begin), check_B=compare(data, trades, begin, uptrend_only=True),
        half_cost=compare(data, trades, begin, cost=COST / 2), side_check=compare(data, trades, begin, friendly=True),
        by_year={y: [len(v), float(np.mean(v))] for y, v in sorted(by_year.items())}, account=account(data, trades, begin))


if __name__ == "__main__":
    if "--final" in sys.argv:
        sys.exit("Version 1 is retired. Use study3_v2.py.")
    final = False
    out = Path(__file__).parent / "out" / f"study3_{'final' if final else 'build'}.json"
    if final and out.exists():
        sys.exit(f"The final test was already run. See {out}")
    res = {size: run(size, final)[2] for size in HOURS}
    out.write_text(json.dumps(res, indent=1, default=float))
    print(out.read_text())
