import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import study5 as s


def fake(days=260, seed=0):
    """Made-up 15-minute prices starting Monday 2024-01-01."""
    rng, n = np.random.default_rng(seed), days * 96
    c = 100 * np.exp(np.cumsum(rng.standard_t(4, n) * .0022))
    o = np.r_[100, c[:-1]] * (1 + rng.normal(0, .0006, n))
    h, l = np.maximum(o, c) * (1 + rng.random(n) * .001), np.minimum(o, c) * (1 - rng.random(n) * .001)
    t = 24. * (pd.Timestamp("2024-01-01") - pd.Timestamp(0)).days + np.arange(n) / 4
    ts = pd.to_datetime(t * 3600, unit="s")
    return s.Bars(t, o, h, l, c, t + .25, (ts.year * 4 + ts.quarter).to_numpy())


@pytest.fixture(scope="module")
def raw():
    return fake()


def test_combine(raw):
    d, w = s.combine(raw, 24), s.combine(raw, 168)
    assert len(d.c) == 260 and d.o[3] == raw.o[288] and d.c[3] == raw.c[383] and d.h[3] == raw.h[288:384].max() and d.l[3] == raw.l[288:384].min()
    assert w.t[0] == raw.t[0] and (np.diff(w.t) == 168).all() and w.c[0] == raw.c[7 * 96 - 1]


def test_only_closed_bars(raw):
    f = s.Frame(s.combine(raw, 4), 10)
    now = raw.t[0] + 11.75
    assert f.at(now) == 1 and f.at(now + .25) == 2


@pytest.mark.parametrize("side", [1, -1])
def test_no_peeking(raw, side):
    full = s.find(raw, "X", side)
    assert len(full) > 60 and sum(map(s.wanted, full)) > 5
    for cut in (12_345, 17_002, 23_333):
        part = s.Bars(*(getattr(raw, k)[:cut] for k in ("t", "o", "h", "l", "c", "end", "q")))
        assert s.find(part, "X", side) == [x for x in full if x.i < cut]


def test_mirror():
    """Turning prices upside down turns every long into the same short."""
    a = fake(120, 3)
    b = s.Bars(a.t, 200 - a.o, 200 - a.l, 200 - a.h, 200 - a.c, a.end, a.q)
    key = lambda xs, k: {(x.i, tuple(x.signs), round(x.entry - x.stop, 6)) for x in xs}
    longs, shorts = s.find(a, "X", 1), s.find(b, "X", -1)
    # the 1% floor depends on the price itself, so compare only setups both price scales allow
    both = {x.i for x in longs} & {x.i for x in shorts}
    assert len(both) > 5 and key([x for x in longs if x.i in both], 0) == key([x for x in shorts if x.i in both], 0)


def test_geometry(raw):
    for x in s.find(raw, "X", 1) + s.find(raw, "X", -1):
        assert x.stop < x.entry < x.t1 < x.t2 and x.entry - x.stop >= .01 * abs(x.entry) and x.t1 - x.entry >= x.entry - x.stop - 1e-9
        assert x.signs[7] <= any(x.signs[3:7])


def test_holds_ten_days():
    n = 1200
    flat = s.Bars(np.arange(n) / 4, *[np.full(n, v) for v in (100., 100.5, 99.5, 100.)], np.arange(n) / 4 + .25)
    r, over = s.play(flat, np.array([0]), *(np.array([v]) for v in (100., 98., 110., 120., .75)), 1)
    assert over[0] == 1 + 960 and r[0] == pytest.approx(ms_net() / .02)


def ms_net():
    return (1 - s.COST) / (1 + s.COST) - 1


def test_whole_run_on_made_up_prices(tmp_path, monkeypatch):
    """Random prices have no edge: the run works end to end and the average is about minus the costs."""
    monkeypatch.setattr(s, "load", lambda coin: fake(200, {"A": 1, "B": 2}[coin]))
    monkeypatch.setattr(s, "SETS", 60)
    res = s.report([s.one_coin((c, 0)) for c in "AB"])
    assert res["trades"] > 10 and -1 < res["random_avg"] < .5 and res["trades"] == sum(v[0] for v in res["by_coin"].values())
