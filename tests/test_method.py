import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import method_sim as ms
import study3 as v1


def go(rows, share1=.75, entry=100., stop=95., t1=110., t2=120.):
    a = np.array([(102, 103, 101, 102)] + rows, float).T
    b = v1.make_bars(np.arange(a.shape[1]) * 1., *a, 1)
    r, over = ms.play(b, np.array([0]), *(np.array([q]) for q in (entry, stop, t1, t2, share1)), 1)
    return r[0], over[0]


pay = lambda px: ms.s.net(100., px, 1) / .05
IN = (101, 102, 99, 101)


def test_most_at_one_then_break_even():
    r, over = go([IN, (101, 111, 101, 109), (109, 110, 99, 100)])
    assert r == pytest.approx(.75 * pay(110) + .25 * pay(100)) and over == 3


def test_both_targets():
    r, over = go([IN, (101, 111, 101, 109), (109, 121, 108, 120)])
    assert r == pytest.approx(.75 * pay(110) + .25 * pay(120)) and over == 3


def test_all_out_at_clear_resistance():
    r, over = go([IN, (101, 111, 101, 109), (109, 121, 90, 120)], share1=1.)
    assert r == pytest.approx(pay(110)) and over == 2


def test_stop_first_and_gap():
    assert go([IN, (101, 111, 94, 109)])[0] == pytest.approx(pay(95))
    assert go([IN, (93, 94, 92, 93)])[0] == pytest.approx(pay(93))


def test_not_filled():
    assert np.isnan(go([(102, 111, 101, 110), IN])[0])          # target 1 came first
    assert np.isnan(go([(102, 103, 101, 102)] * 24 + [IN])[0])  # order expired
