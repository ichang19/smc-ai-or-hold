import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import human as h
import study3 as v1


def bars(rows):
    a = np.array(rows, float).T
    return v1.make_bars(np.arange(a.shape[1]) * 4., *a, 4)


NOW = (100, 101, 99, 100)
one = lambda b, **t: h.play(b, np.array([0]), dict(why="", **t))[0]


def test_read():
    a = h.read("Study 4 answers: 1=S; 2=L,now,95,110,of; 3=H,104.5,107,90,t;")
    assert a[1] is None and a[2] == dict(side=1, entry=None, stop=95, target=110, why="of") and a[3]["side"] == -1
    assert h.read("P1=S; P12=L,now,95,110,o; 12=S;") == {12: None}  # practice charts are ignored
    with pytest.raises(AssertionError):
        h.read("4=L,now,105,110,o")


def test_long_now_hits_target():
    r = one(bars([NOW, (100, 104, 99, 103), (103, 111, 102, 110)]), side=1, entry=None, stop=95, target=110)
    assert r == pytest.approx((110 * .9985 / (100 * 1.0015) - 1) / .05)


def test_short_now_stopped():
    r = one(bars([NOW, (100, 101, 99, 100), (100, 106, 99, 105)]), side=-1, entry=None, stop=105, target=90)
    assert r == pytest.approx((100 * .9985 - 105 * 1.0015) / 100 / .05)


def test_waiting_orders():
    dip = bars([NOW, (100, 101, 96, 97), (97, 111, 96.5, 110)])
    assert one(dip, side=1, entry=97, stop=95, target=110) > 5
    assert np.isnan(one(dip, side=1, entry=95.5, stop=94, target=110))       # target came first
    up = bars([NOW, (100, 103, 99, 102.5), (102.5, 111, 102, 110)])
    assert one(up, side=1, entry=102, stop=98, target=110) > 1.5             # breakout entry
    assert np.isnan(one(bars([NOW, (100, 101, 99, 100)]), side=-1, entry=105, stop=107, target=95))


def test_gap_past_stop_is_no_trade():
    assert np.isnan(one(bars([NOW, (94, 95, 93, 94)]), side=1, entry=None, stop=95, target=110))


def test_long_and_short_mirror():
    rng = np.random.default_rng(0)
    c = 100 + np.cumsum(rng.normal(0, 1, 200)); o = np.r_[100, c[:-1]]
    hi, lo = np.maximum(o, c) + .5, np.minimum(o, c) - .5
    a, b = bars(np.c_[o, hi, lo, c]), bars(np.c_[200 - o, 200 - lo, 200 - hi, 200 - c])
    t = dict(side=1, entry=None, stop=96, target=106, why="")
    ra = h.play(a, np.array([0]), t)[0]
    rb = h.play(b, np.array([0]), dict(side=-1, entry=None, stop=104, target=94, why=""))[0]
    assert ra == pytest.approx(rb, abs=.15)
