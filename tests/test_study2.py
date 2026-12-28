import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import engine as e
import study2 as s


@pytest.fixture(scope="module")
def data():
    return e.load()


@pytest.fixture(scope="module")
def flags(data):
    return s.setup(data, e.ETFS)


def bars(rows):
    a = np.array(rows, float)
    return e.Bars(np.array([str(np.datetime64("2010-01-01") + i) for i in range(len(a))]), *a.T)


def one(b, entry, stop, target, **k):
    x, p = s.exits(b, np.array([0]), np.array([entry]), np.array([stop]), np.array([target]), **k)
    return int(x[0]), float(p[0])


def test_basic_matches_study_1(data, flags, monkeypatch):
    monkeypatch.setattr(e, "SLOTS", 99)
    old = sorted((t.ticker, t.entry_i, t.exit_i, t.entry, t.exit) for t in e.smc_portfolio(data, e.ETFS, s.START, 0)[0])
    new = [t for n in e.ETFS for t in s.trades_for("basic", data[n], n, flags[0][n])]
    assert [(a, b, c) for a, b, c, *_ in old] == sorted((t.ticker, t.i, t.exit_i) for t in new)
    want = {(a, b): e.net_return(p, x, s.COST) for a, b, _, p, x in old}
    assert all(t.ret == pytest.approx(want[t.ticker, t.i]) for t in new)


@pytest.mark.parametrize("idea", s.IDEAS)
def test_no_peeking(data, flags, idea):
    b = data["XLK"]
    full = s.trades_for(idea, b, "XLK", flags[0]["XLK"])
    for cut in (900, 1777, 3001):
        part = e.Bars(*(x[:cut] for x in (b.date, b.o, b.h, b.l, b.c)))
        got = s.trades_for(idea, part, "XLK", flags[0]["XLK"][:cut])
        key = lambda ts: [(t.i, t.entry, t.stop, t.target) for t in ts if t.i < cut]
        assert key(got) == key(full)


def test_macro_never_enters_near_event(data, flags):
    for n in ("XLF", "EWJ"):
        assert not any(flags[0][n][t.i] for t in s.trades_for("6 macro events", data[n], n, flags[0][n]))


def test_near_event_window():
    d = np.array(list("abcdefg"))
    assert s.near_event(d, ["e"]).tolist() == [False, True, True, True, True, False, False]


def test_half_then_break_even():
    b = bars([(100, 101, 99, 100), (101, 106, 101, 105), (104, 104, 99, 100)])
    assert one(b, 100, 95, 105, half=True) == (2, 102.5)


def test_half_then_second_target():
    b = bars([(100, 101, 99, 100), (101, 106, 101, 105), (106, 111, 104, 110)])
    assert one(b, 100, 95, 105, half=True) == (2, 107.5)


def test_half_stop_first():
    b = bars([(100, 101, 99, 100), (101, 106, 94, 105)])
    assert one(b, 100, 95, 105, half=True) == (1, 95)


def test_friendly_same_day_only_if_bought_at_open():
    b = bars([(100, 111, 94, 100), (100, 101, 99, 100)])
    assert one(b, 100, 95, 110, friendly=True, at_open=True) == (0, 110)
    assert one(b, 100, 95, 110, friendly=True, at_open=False) == (0, 95)


def test_fakeout():
    rows = [(10, 11, 9.5, 10.5), (10, 11, 9.4, 10.5), (10, 11, 9.3, 10.5), (10, 11, 9, 10.5), (10, 11, 9.3, 10.5),
            (10, 11, 9.4, 10.5), (10, 11, 9.5, 10.5), (10, 11, 9.6, 10.5), (10, 11, 8.8, 9.5), (9.6, 9.9, 9.5, 9.8), (9.8, 12, 9.7, 11.9)]
    (t,) = s.trades_for("8 fakeout", bars(rows), "A", np.zeros(11, bool))
    assert (t.i, t.entry, t.stop, t.exit_i) == (9, 9.6, 8.8, 10)
    assert t.target == pytest.approx(11.2)
