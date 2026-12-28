import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import study3 as s


def bars(rows, up=True):
    a = np.array(rows, float).T
    b = s.make_bars(np.arange(a.shape[1]) * 4.0, *a, 4)
    b.up[:] = b.up_close[:] = up
    return b


# Swing high at bar 10 (110), low of the move at bar 22 (95), break at bar 26.
ROWS = [(100, 101 + i * .1, 99, 100.5) for i in range(10)] + [(101, 110, 100.8, 108)] + \
       [(105, 106 - i * .2, 103 - i * .3, 104 - i * .2) for i in range(11)] + \
       [(99, 100, 95, 98), (98, 101, 97, 100.5), (101, 106, 100.9, 105.5), (105.5, 109, 105, 108.5), (108.5, 114, 108, 112)]


def test_setup():
    assert s.find_setups(bars(ROWS)) == [(10, 22, 22, 26)]


def test_needs_uptrend():
    assert s.find_setups(bars(ROWS, up=False)) == []


def test_trade():
    rows = ROWS + [(111, 113, 109, 110), (110, 111, 99.5, 101), (101, 115, 100.5, 114)]
    (t,) = s.trades_for(bars(rows), "X", 0)
    assert (t.i, t.entry, t.stop, t.target, t.exit_i, t.exit) == (28, 100, 95, 114, 29, 114)


def test_skips_target_closer_than_stop():
    rows = [list(r) for r in ROWS]
    rows[22] = (99, 107, 95, 98)   # zone top 107: 12 to the stop, 7 to the high of 114
    rows[23] = (98, 101, 97, 100.5)
    rows[24] = (101, 106, 100.9, 105.5)
    rows[25] = (107.5, 109, 107.2, 108.5)  # keeps a gap over bar 24
    rows[26] = (108.5, 114, 108, 112)
    b = bars(rows + [(111, 113, 109, 110), (110, 111, 106, 108), (108, 120, 107, 119)])
    assert len(s.find_setups(b)) == 1 and s.trades_for(b, "X", 0) == []


def test_direction_uses_finished_days_only():
    n = 6 * 60
    c = np.full(n, 100.0)
    c[6 * 55 + 5] = 200.0  # last bar of day 55 lifts that day's close
    b = s.make_bars(np.arange(n) * 4.0, c, c, c, c, 4)
    k = 6 * 55
    assert not b.up_close[k + 4] and b.up_close[k + 5]      # known once the day closes
    assert not b.up[k + 5] and b.up[k + 6]


def test_exit_ties():
    b = bars([(100, 120, 90, 100), (100, 120, 90, 100)])
    one = lambda **k: tuple(x[0] for x in s.exits(b, np.array([0]), np.array([85.]), np.array([110.]), **k))
    assert one() == (1, 110) and one(friendly=True) == (0, 110)
    two = lambda **k: tuple(x[0] for x in s.exits(b, np.array([0]), np.array([95.]), np.array([110.]), **k))
    assert two() == (0, 95) and two(friendly=True, at_open=False) == (0, 95)


@pytest.fixture(scope="module", params=["4h", "1h"])
def real(request):
    return request.param, s.load(request.param)


def test_locked(real):
    assert max(b.t[-1] for b in real[1].values()) < s.hours_of("2022-01-01")


def test_no_peeking(real):
    b = real[1]["ETH"]
    full = [(t.i, t.entry, t.stop, t.target) for t in s.trades_for(b, "ETH", 0)]
    assert len(full) > 20
    for f in (.4, .61, .87):
        cut = int(len(b.c) * f)
        p = s.make_bars(*(x[:cut] for x in (b.t, b.o, b.h, b.l, b.c)), s.HOURS[real[0]])
        assert [(t.i, t.entry, t.stop, t.target) for t in s.trades_for(p, "ETH", 0)] == [x for x in full if x[0] < cut]


def test_setup_rules_hold(real):
    for coin in ("BTC", "EOS"):
        b = real[1][coin]
        for sw, st, ob, bos in s.find_setups(b):
            assert b.h[sw] > max(b.h[sw - 10:sw].max(), b.h[sw + 1:sw + 11].max())
            assert bos >= sw + 11 and b.c[bos] > b.h[sw] and (b.c[sw + 1:bos] <= b.h[sw]).all()
            assert b.l[st] == b.l[sw + 1:bos].min() and 0 <= st - ob <= 10 and b.c[ob] < b.o[ob]
            assert (b.c[ob + 1:st + 1] >= b.o[ob + 1:st + 1]).all() and b.up_close[bos]
        ts = s.trades_for(b, coin, 0)
        assert all(x.exit_i < y.i for x, y in zip(ts, ts[1:]))
        assert all(x.target - x.entry >= x.entry - x.stop >= .005 * x.entry for x in ts)
