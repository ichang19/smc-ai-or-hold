"""Study 2 (RULES_2.md), Step A: the basic version and eight ideas on 1999-2015. python3 study2.py"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

import engine as e

START, COST, SETS, SEED = "1999-01-01", 0.0005, 1000, 20261229
IDEAS = ["basic", "1 trend", "2 big gap candle", "3 liquidity sweep", "4 confirmation", "5 wider stop",
         "6 macro events", "7 half out", "8 fakeout"]


@dataclass
class T2:
    ticker: str
    i: int           # entry bar
    entry: float
    stop: float
    target: float    # idea 7: the first target
    at_open: bool
    ret: float = 0.0
    exit_i: int = 0


def normal_range(b):
    """Average true range of the 20 days before each bar."""
    prev = np.r_[b.c[0], b.c[:-1]]
    return pd.Series(np.maximum(b.h, prev) - np.minimum(b.l, prev)).rolling(20).mean().shift(1).to_numpy()


def swing_lows(b):
    """For each day, the bar index of the latest swing low confirmed before that day (-1 if none)."""
    out, k = np.full(len(b.c), -1), -1
    for d in range(7, len(b.c)):
        q = d - 4
        if b.l[q] < b.l[q - 3:q].min() and b.l[q] < b.l[q + 1:q + 4].min():
            k = q
        out[d] = k
    return out


def keep_setup(idea, b, s, sma, lows):
    if idea == "1 trend":
        return b.c[s.bos] > sma[s.bos]
    if idea == "2 big gap candle":
        body = np.abs(b.c - b.o)
        return any(b.l[m + 1] > b.h[m - 1] and b.c[m] > b.o[m] and body[m] >= 2 * body[s.ob] for m in range(s.ob + 1, s.bos))
    if idea == "3 liquidity sweep":
        return any(lows[d] >= 0 and b.l[d] < b.l[lows[d]] < b.c[d] for d in range(max(s.bos - 9, 0), s.bos + 1))
    return True


def exits(b, i, entry, stop, target, half=False, friendly=False, at_open=True):
    """Exit bar and gross exit price (average of both halves for idea 7) for arrays of trades in one asset."""
    end = len(b.c) - 1
    last = np.minimum(i + e.HOLD, end)
    n = len(i)
    px, xi = np.full(n, np.nan), last.copy()
    got = np.full(n, np.nan)                       # idea 7: price of the first half
    t2 = entry + 2 * (target - entry)

    def close(mask, price, j):
        full = np.where(np.isnan(got), price, (got + price) / 2)
        px[mask], xi[mask] = full[mask], np.broadcast_to(j, n)[mask]

    for k in range(e.HOLD + 1):
        j = np.minimum(i + k, end)
        live = np.isnan(px) & (i + k <= last)
        level = np.where(np.isnan(got), stop, entry)
        hit_s = b.l[j] <= level
        s_px = level if k == 0 else np.minimum(b.o[j], level)
        can_t = np.broadcast_to(np.asarray(k > 0 or (friendly and at_open)), n)
        goal = np.where(np.isnan(got), target, t2)
        hit_t = can_t & (b.h[j] >= goal)
        if not friendly:
            hit_t = hit_t & ~hit_s
        else:
            hit_s = hit_s & ~hit_t
        close(live & hit_s, s_px, j)
        if not half:
            close(live & hit_t, target, j)
        else:
            first = live & hit_t & np.isnan(got)
            second = live & hit_t & ~np.isnan(got)
            close(second, t2, j)
            got[first] = target[first]
            close(first & (b.h[j] >= t2), t2, j)
    close(np.isnan(px), b.c[last], last)
    return xi, px


def net(entry, px, half_cost=COST):
    return px * (1 - half_cost) / (entry * (1 + half_cost)) - 1


def trades_for(idea, b, ticker, blocked, start=START):
    """Entries for one asset, one open trade at a time."""
    rng, lows = normal_range(b), swing_lows(b)
    sma = pd.Series(b.c).rolling(200).mean().to_numpy()
    out, busy_until = [], -1

    def take(i, entry, stop, target, at_open):
        nonlocal busy_until
        if b.date[i] < start or i <= busy_until or (entry - stop) / entry < e.MIN_RISK:
            return
        t = T2(ticker, i, float(entry), float(stop), float(target), at_open)
        xi, px = exits(b, *(np.array([v]) for v in (i, t.entry, t.stop, t.target)), half=idea == "7 half out")
        t.exit_i, t.ret = int(xi[0]), float(net(t.entry, px[0]))
        busy_until = t.exit_i
        out.append(t)

    if idea == "8 fakeout":
        used = -1
        for d in range(7, len(b.c) - 1):
            k = lows[d]
            if k < 0 or k == used or b.l[d] >= b.l[k]:
                continue
            used = k
            if b.c[d] > b.l[k]:
                p, s = b.o[d + 1], b.l[d]
                take(d + 1, p, s, p + 2 * (p - s), True)
        return out

    waiting = [s for s in e.find_setups(b, ticker) if keep_setup(idea, b, s, sma, lows)]
    if idea == "4 confirmation":
        plans = []
        for s in waiting:
            touch = None
            for i in range(s.bos + 1, min(s.bos + e.ORDER_LIFE + 1, len(b.c))):
                if b.o[i] <= s.bot:
                    break
                if b.l[i] <= s.top:
                    touch = i
                    break
            if touch is None:
                continue
            for j in range(touch, min(touch + 5, len(b.c) - 1)):
                if b.c[j] < s.bot:
                    break
                if b.c[j] > s.top:
                    if b.o[j + 1] > s.bot:
                        plans.append((j + 1, -s.bos, s.bot))
                    break
        for i, _, bot in sorted(plans):
            p = b.o[i]
            take(i, p, bot, p + 2 * (p - bot), True)
        return out

    live = []
    for i in range(len(b.c)):
        keep, fills = [], []
        for s in live:
            if i > s.bos + e.ORDER_LIFE or b.o[i] <= s.bot:
                continue
            if b.l[i] > s.top or (idea == "6 macro events" and blocked[i]):
                keep.append(s)
            else:
                fills.append(s)
        for s in sorted(fills, key=lambda s: -s.bos):
            p = min(b.o[i], s.top)
            stop = s.bot - rng[i] if idea == "5 wider stop" else s.bot
            target = b.h[s.ob:i].max() if idea == "7 half out" else p + 2 * (p - stop)
            before = len(out)
            take(i, p, stop, target, bool(b.o[i] <= s.top))
            if len(out) > before:
                break
        live = keep
        while waiting and waiting[0].bos <= i:
            live.append(waiting.pop(0))
    return out


def near_event(dates, events):
    """True where the day or one of the next 3 trading days has an event."""
    on = np.isin(dates, events)
    return np.array([on[i:i + 4].any() for i in range(len(on))])


def random_sets(data, trades, half, friendly, ok=None, start=START, n=SETS, seed=SEED):
    """Average net return of n random sets. Trades that opened on the same day move to the same random day."""
    rng, total = np.random.default_rng(seed), np.zeros(n)
    groups = {}
    for t in trades:
        groups.setdefault(data[t.ticker].date[t.i], []).append(t)

    def days(names, year):
        pool = None
        for name in names:
            b = data[name]
            m = (b.date >= max(start, year)) & (b.date < str(int(year) + 1))
            if ok is not None:
                m = m & ok[name]
            pool = set(b.date[m]) if pool is None else pool & set(b.date[m])
        return np.array(sorted(pool))

    split = 0
    for day, group in groups.items():
        pool = days([t.ticker for t in group], day[:4])
        shared = len(pool) >= 20
        draw = rng.choice(pool, n) if shared else None
        split += not shared
        for t in group:
            b = data[t.ticker]
            pick = draw if shared else rng.choice(days([t.ticker], day[:4]) if len(days([t.ticker], day[:4])) else b.date[[t.i]], n)
            i = np.searchsorted(b.date, pick)
            p = b.o[i]
            _, px = exits(b, i, p, p * t.stop / t.entry, p * t.target / t.entry, half, friendly, True)
            total += net(p, px)
    return total / len(trades), split


def score(data, trades, idea, ok=None):
    half, out = idea == "7 half out", {}
    r = np.array([t.ret for t in trades])
    rand, _ = random_sets(data, trades, half, False)
    out.update(trades=len(r), avg=r.mean(), win_rate=(r > 0).mean(), days_held=np.mean([t.exit_i - t.i for t in trades]),
               random_avg=rand.mean(), random_95=np.percentile(rand, [2.5, 97.5]).tolist(), share_as_good=(rand >= r.mean()).mean())
    fr = np.array([net(t.entry, exits(data[t.ticker], *(np.array([v]) for v in (t.i, t.entry, t.stop, t.target)), half, True, t.at_open)[1][0]) for t in trades])
    rf, _ = random_sets(data, trades, half, True)
    out["side_check"] = dict(avg=fr.mean(), random_avg=rf.mean(), share_as_good=(rf >= fr.mean()).mean())
    if ok is not None:
        r2, split = random_sets(data, trades, half, False, ok)
        out["same_filter_random"] = dict(random_avg=r2.mean(), share_as_good=(r2 >= r.mean()).mean(), day_groups_split=split)
    return out


def setup(data, tickers):
    ev = pd.read_csv(Path(__file__).parent / "events.csv", comment="#").date.to_numpy()
    blocked = {t: near_event(data[t].date, ev) for t in tickers}
    above = {}
    for t in tickers:
        c = pd.Series(data[t].c)
        above[t] = (c > c.rolling(200).mean()).shift(1, fill_value=False).to_numpy()
    return blocked, above


if __name__ == "__main__":
    data = e.load()  # stops at 2015-12-31
    blocked, above = setup(data, e.ETFS)
    free = {t: ~v for t, v in blocked.items()}
    res = {}
    for idea in IDEAS:
        trades = [x for t in e.ETFS for x in trades_for(idea, data[t], t, blocked[t])]
        res[idea] = score(data, trades, idea, {"1 trend": above, "6 macro events": free}.get(idea))
        x = res[idea]
        print(f"{idea:18} n={x['trades']:5} avg={x['avg']:+.3%} win={x['win_rate']:.0%} random={x['random_avg']:+.3%} "
              f"share={x['share_as_good']:.1%} side={x['side_check']['share_as_good']:.1%} "
              + (f"same-filter={x['same_filter_random']['share_as_good']:.1%} split={x['same_filter_random']['day_groups_split']}" if "same_filter_random" in x else ""), flush=True)
    (Path(__file__).parent / "out" / "study2_practice.json").write_text(json.dumps(res, indent=1, default=float))
