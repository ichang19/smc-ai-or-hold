"""Simulates IAN_METHOD.md once on 12 coins. python3 method_sim.py run"""
import json, sys

import numpy as np
import pandas as pd

import method as m

s, HOLD, SETS, SEED = m.s, 240, 1000, 20270101


def play(v, i, entry, stop, t1, t2, share1, side):
    """Result per unit of planned risk, for orders placed at the close of bars i (arrays; prices already flipped for shorts).
    Returns results (NaN = not filled) and the bar where each trade ended."""
    n, end = len(i), len(v.c) - 1
    fill, at, dead = np.full(n, np.nan), np.full(n, -1), np.zeros(n, bool)
    for k in range(1, m.ORDER + 1):
        j = np.minimum(i + k, end)
        wait = np.isnan(fill) & ~dead & (i + k <= end)
        hit = wait & (v.l[j] <= entry)
        fill[hit], at[hit] = np.minimum(v.o[j], entry)[hit], j[hit]
        dead |= wait & ~hit & (v.h[j] >= t1)
    ok = np.flatnonzero(~np.isnan(fill) & (fill > stop))
    res, over = np.full(n, np.nan), np.minimum(i + m.ORDER, end)
    if not len(ok):
        return res, over
    f, a, st, g1, g2, w = fill[ok], at[ok], stop[ok], t1[ok], t2[ok], share1[ok]
    left, gain, last, done = np.ones(len(ok)), np.zeros(len(ok)), np.minimum(a + HOLD, end), np.zeros(len(ok), bool)
    level, ended = st.copy(), last.copy()
    pay = lambda px: s.net(f, px, side)
    for k in range(HOLD + 1):
        j = np.minimum(a + k, end)
        live = ~done & (a + k <= last)
        if not live.any():
            break
        out = live & (v.l[j] <= level)
        px = level if k == 0 else np.minimum(v.o[j], level)
        gain[out] += (left * pay(px))[out]
        left[out], ended[out], done[out] = 0, j[out], True
        if k == 0:
            continue
        one = live & ~out & (left == 1) & (v.h[j] >= g1)
        gain[one] += (w * pay(g1))[one]
        left[one] = (1 - w)[one]
        two = live & ~out & (left > 0) & (left < 1) & (v.h[j] >= g2)
        gain[two] += (left * pay(g2))[two]
        left[two] = 0
        fin = live & (left < 1e-9) & ~done
        ended[fin], done[fin] = j[fin], True
        level = np.where(one, f, level)          # break-even stop from the next bar
    gain += left * pay(v.c[last])
    res[ok] = gain / ((entry - stop) / np.abs(entry))[ok]
    over[ok] = ended
    return res, over


def simulate(small, found):
    trades, busy = [], {}
    for x in sorted(found, key=lambda x: (x.i, -x.side)):
        if x.i <= busy.get(x.coin, -1):
            continue
        v = s.view(small[x.coin], x.side)
        r, over = play(v, np.array([x.i]), *(np.array([q]) for q in (x.entry, x.stop, x.t1, x.t2, x.share1)), x.side)
        busy[x.coin] = int(over[0])
        if not np.isnan(r[0]):
            trades.append((x, float(r[0])))
    return trades


def compare(small, trades, begin, stop_at):
    """Random sets: same coin, quarter, side and distances. Trades signalled in the same week slide together."""
    rng, sets, shift, views = np.random.default_rng(SEED), [], {}, {}
    for x, _ in trades:
        b = small[x.coin]
        v = views.setdefault((x.coin, x.side), s.view(b, x.side))
        pool = np.flatnonzero((b.q == b.q[x.i]) & (b.t >= begin) & (b.t < stop_at))
        move = shift.setdefault((int(b.q[x.i]), int(b.t[x.i] // 168)), rng.random(SETS))
        at = pool[(np.searchsorted(pool, x.i) + (move * len(pool)).astype(int)) % len(pool)]
        scale = v.c[at] / v.c[x.i]
        sets.append(play(v, at, x.entry * scale, x.stop * scale, x.t1 * scale, x.t2 * scale, np.full(SETS, x.share1), x.side)[0])
    r, rand = np.array([r for _, r in trades]), np.nanmean(np.array(sets), 0)
    part = lambda f: [int(sum(f(x) for x, _ in trades)), float(np.mean([q for x, q in trades if f(x)] or [np.nan]))]
    return dict(trades=len(r), win_rate=float((r > 0).mean()), avg=float(r.mean()), random_avg=float(rand.mean()), random_95=np.percentile(rand, [2.5, 97.5]).tolist(),
                share_as_good=float((rand >= r.mean()).mean()), cost_share_of_risk=float(np.median([2 * s.COST / ((x.entry - x.stop) / abs(x.entry)) for x, _ in trades])),
                longs=part(lambda x: x.side > 0), shorts=part(lambda x: x.side < 0), swept=part(lambda x: x.sweep), held=part(lambda x: not x.sweep),
                old_level=part(lambda x: x.kind == "swing"), channel=part(lambda x: x.kind == "channel"), all_out_at_1=part(lambda x: x.share1 == 1))


if __name__ == "__main__":
    small, big, found = m.everything(True)
    trades, cut = simulate(small, found), s.hours_of("2022-01-01")
    when = lambda x: small[x.coin].t[x.i]
    out = {name: compare(small, [q for q in trades if lo <= when(q[0]) < hi], lo, hi) for name, lo, hi in (("2017-2021", 0, cut), ("2022-2026", cut, 1e12))}
    years = {}
    for x, r in trades:
        years.setdefault(pd.Timestamp(when(x) * 3600, unit="s").year, []).append(r)
    out["by_year"] = {int(y): [len(v), float(np.mean(v))] for y, v in sorted(years.items())}
    (s.HERE / "out" / "method_result.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
