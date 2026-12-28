import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import engine as e


def bars(rows):
    a = np.array(rows, float)
    d = np.array([str(np.datetime64("2010-01-01") + i) for i in range(len(a))])
    return e.Bars(d, *a.T)


# open, high, low, close. Swing high = bar 3 (110). Order block = bar 7 (100-103).
BASE = [
    (100, 102, 99, 101), (101, 104, 100, 103), (103, 106, 102, 105), (105, 110, 104, 108),
    (108, 108.5, 105, 106), (106, 107, 103, 104), (104, 105, 102, 103), (102.5, 103, 100, 101),
    (102, 107, 101.5, 106.5), (107, 109, 105, 108.5), (108.5, 113, 108, 112),
]
FLAT = (111, 112, 110, 111)


def test_setup_found_exactly():
    (s,) = e.find_setups(bars(BASE))
    assert (s.swing, s.ob, s.bos, s.top, s.bot) == (3, 7, 10, 103, 100)


def test_no_gap_no_setup():
    rows = list(BASE)
    rows[9] = (106, 109, 102, 108.5)   # low now overlaps bar 7's high
    rows[10] = (108.5, 113, 106, 112)  # and bar 8's high
    assert e.find_setups(bars(rows)) == []


def test_wick_above_swing_high_is_not_a_break():
    rows = list(BASE)
    rows[10] = (108.5, 113, 108, 109.9)
    assert e.find_setups(bars(rows)) == []


def port(rows, cost=0.0):
    b = bars(rows)
    irx = e.Bars(b.date, *[np.zeros(len(b.c))] * 4)
    return e.smc_portfolio({"A": b, "^IRX": irx}, ["A"], "2010-01-01", cost)


def test_entry_then_target():
    trades, curve, _ = port(BASE + [FLAT, (105, 106, 102, 104), (104, 110, 103.5, 109)])
    (t,) = trades
    assert (t.entry_i, t.entry, t.stop, t.target, t.exit, t.reason) == (12, 103, 100, 109, 109, "target")
    assert curve.iloc[-1] == pytest.approx(100_000 + 10_000 * (109 / 103 - 1))


def test_gap_open_fills_and_stops():
    t = port(BASE + [FLAT, (102, 103, 101, 102), (98, 99, 97, 98)])[0][0]
    assert (t.entry, t.exit, t.reason) == (102, 98, "stop")


def test_open_below_zone_cancels():
    assert port(BASE + [FLAT, (99, 104, 98, 103), (104, 105, 102, 104)])[0] == []


def test_order_expires_after_20_days():
    hit = (105, 106, 102, 104)
    assert len(port(BASE + [FLAT] * 19 + [hit])[0]) == 1
    assert len(port(BASE + [FLAT] * 20 + [hit])[0]) == 0


def test_stop_wins_a_tie_and_target_waits_a_day():
    b = bars([(100, 120, 99, 100), (100, 120, 90, 100)])
    assert e.run_exit(b, 0, 95, 110) == (1, 95, "stop")


def test_time_exit_is_20th_day_after_entry():
    b = bars([(100, 101, 99, 100)] * 40)
    assert e.run_exit(b, 5, 90, 120) == (25, 100, "time")


def test_costs():
    assert e.net_return(100, 100, 0.0005) == pytest.approx(-0.001, abs=1e-6)


@pytest.fixture(scope="module")
def data():
    return e.load()


def test_locked_data_stops_in_2015(data):
    assert max(b.date[-1] for b in data.values()) <= e.BUILD_END


def test_no_peeking(data):
    """Cutting off the future never changes a setup already found."""
    for t in ("XLK", "EWZ"):
        b = data[t]
        full = e.find_setups(b, t)
        for cut in range(400, len(b.c), 397):
            part = e.Bars(*(x[:cut] for x in (b.date, b.o, b.h, b.l, b.c)))
            assert e.find_setups(part, t) == [s for s in full if s.bos < cut]


def test_vector_exits_match_loop(data):
    """The fast random-entry code gives the same answer as the plain loop."""
    b = data["XLK"]
    tr = e.Trade("XLK", 1000, 0, 100.0, 98.5, 103.0, 0, "")
    got = e.random_sets(data, [tr], "1999-01-01", 0.0005, n=300, seed=1)
    y = b.date[1000][:4]
    days = np.flatnonzero((b.date >= y) & (b.date < str(int(y) + 1)))
    want = []
    for i in np.random.default_rng(1).choice(days, 300):
        p = b.o[i]
        want.append(e.net_return(p, e.run_exit(b, i, p * 0.985, p * 1.03)[1], 0.0005))
    np.testing.assert_allclose(got, want)


def test_portfolio_limits(data):
    trades, _, _ = e.smc_portfolio(data, e.ETFS, "1999-01-01", 0.0005)
    spans = [(x.ticker, data[x.ticker].date[x.entry_i], data[x.ticker].date[x.exit_i]) for x in trades]
    for day in sorted({s for _, s, _ in spans}):
        # positions carried in from yesterday, plus today's new ones
        names = [t for t, s, x in spans if s <= day <= x and not (x == day and s < day)]
        assert len(names) == len(set(names)) <= e.SLOTS
