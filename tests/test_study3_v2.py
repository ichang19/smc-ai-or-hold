import collections, csv, sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import study3 as v1
import study3_v2 as s


@pytest.fixture(scope="module")
def world():
    return s.everything()


@pytest.fixture(scope="module")
def raw():
    out = {}
    for z in s.HOURS:
        d = collections.defaultdict(list)
        for r in csv.DictReader(open(s.HERE / "data" / f"crypto_{z}.csv")):
            if r["date"] < "2022" and r["ticker"] in ("BTC", "XRP"):
                d[r["ticker"]].append(tuple(float(r[k]) for k in ("open", "high", "low", "close")))
        out[z] = d
    return out


def test_locked(world):
    assert max(b.t[-1] for d in world[0].values() for b in d.values()) < s.hours_of("2022-01-01")


def test_replay_in_real_prices(world, raw):
    """Longs and shorts, checked against the CSV with plain loops and no price flipping."""
    n = collections.Counter()
    for t in world[2]:
        if t.coin not in ("BTC", "XRP"):
            continue
        x, i, up = raw[t.size][t.coin], t.i, t.side > 0
        O, H, L, C = 0, 1, 2, 3
        ob = x[t.ob]
        entry, stop, target = (t.side * v for v in (t.entry, t.stop, t.target))
        assert (ob[C] < ob[O]) if up else (ob[C] > ob[O])
        assert stop == (ob[L] if up else ob[H])
        assert entry == (min(x[i][O], ob[H]) if up else max(x[i][O], ob[L]))
        assert target == (max(q[H] for q in x[t.ob:i]) if up else min(q[L] for q in x[t.ob:i]))
        assert all((q[L] > ob[H]) if up else (q[H] < ob[L]) for q in x[t.bos + 1:i])
        assert i - t.bos <= 60
        out = None
        for j in range(i, min(i + 60, len(x) - 1) + 1):
            o, h, l, c = x[j]
            if (l <= stop) if up else (h >= stop):
                out = j, stop if j == i else (min(o, stop) if up else max(o, stop))
                break
            if j > i and ((h >= target) if up else (l <= target)):
                out = j, target
                break
        out = out or (min(i + 60, len(x) - 1), x[min(i + 60, len(x) - 1)][C])
        assert (t.exit_i, t.side * t.exit) == out
        e, p, c = entry, out[1], s.COST
        want = p * (1 - c) / (e * (1 + c)) - 1 if up else (e * (1 - c) - p * (1 + c)) / e
        assert t.ret == pytest.approx(want)
        n[t.side] += 1
    assert min(n[1], n[-1]) > 200


@pytest.mark.parametrize("side", [1, -1])
def test_no_peeking(world, side):
    data, events, _ = world
    b = data["1h"]["ETH"]
    see = lambda ts: [(t.i, t.entry, t.stop, t.target, tuple(t.x)) for t in ts]
    full = see(s.candidates(b, "1h", "ETH", side, events))
    for f in (.37, .62, .91):
        cut = int(len(b.c) * f)
        part = v1.make_bars(*(a[:cut] for a in (b.t, b.o, b.h, b.l, b.c)), 1)
        assert see(s.candidates(part, "1h", "ETH", side, events)) == [t for t in full if t[0] < cut]


def test_signs_do_not_use_the_entry_bar(world):
    """Changing the entry bar after its open leaves every sign the same."""
    data, events, cands = world
    b = data["4h"]["BTC"]
    for t in [t for t in cands if t.size == "4h" and t.coin == "BTC" and t.side > 0][:40]:
        h, c = b.h[:t.i + 1].copy(), b.c[:t.i + 1].copy()
        h[-1], c[-1] = h[-1] * 3, h[-1] * 2
        p = v1.make_bars(b.t[:t.i + 1], b.o[:t.i + 1], h, b.l[:t.i + 1], c, 4)
        same = [q for q in s.candidates(p, "4h", "BTC", 1, events) if q.i == t.i and q.ob == t.ob]
        assert len(same) == 1 and (same[0].x == t.x).all()


def test_one_open_trade(world):
    last = {}
    for t in s.one_at_a_time(world[2]):
        assert t.i > last.get((t.size, t.coin), -1)
        last[t.size, t.coin] = t.exit_i


def test_counts_match_rules_file(world):
    n = collections.Counter(t.size for t in s.one_at_a_time(world[2]))
    assert n["4h"] == pytest.approx(765, abs=8) and n["1h"] == pytest.approx(2833, abs=25)


def test_macro():
    ev = np.array([100])
    assert s.macro_near([98 * 24 + 23, 99 * 24, 100 * 24 + 23, 101 * 24], ev).tolist() == [False, True, True, False]


def test_model_finds_a_planted_sign():
    rng, ts = np.random.default_rng(0), []
    for k in range(600):
        x = rng.integers(0, 2, 9).astype(float)
        ts.append(s.Trade("4h", "A", 1, k, 100, 98, 104, True, 0, 0, k, 0, .02 * (x[2] + rng.normal(0, 1)), k * 4., k * 4. + 4, True, x))
    m = s.fit(ts, 10)
    assert np.argmax(np.abs(m["weights"])) == 2 and .7 < m["weights"][2] < 1.3
    got = s.pick(ts, m, 0)
    assert .25 < len(got) / 600 < .5 and np.mean([t.x[2] for t in got]) > .95


def test_matched_random_uses_same_conditions(world):
    data, events, cands = world
    some = [t for t in s.one_at_a_time(cands) if t.size == "4h"][:30]
    r, _ = s.random_sets(data, some, 0.0, events, matched=True, n=50)
    assert np.isfinite(r).all()


def test_short_costs():
    assert s.net(-100., -90., -1, 0) == pytest.approx(.1) and s.net(-100., -100., -1) == pytest.approx(-.003)
