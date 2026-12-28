import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))
import ask_ai
import engine as e
import score_ai as s


@pytest.fixture(scope="module")
def prices():
    return ask_ai.load()


def test_same_etfs():
    assert set(ask_ai.NAMES) == set(e.ETFS)


def test_days(prices):
    d = ask_ai.decision_days(prices)
    assert d[0] == "2025-10-03" and len(d) in range(58, 62) and d == sorted(set(d))


def test_question_never_uses_later_prices(prices):
    day = "2026-03-13"
    cut = {t: [x for x in v if x[0] <= day] for t, v in prices.items()}
    assert ask_ai.table(prices, day) == ask_ai.table(cut, day)


def test_answers():
    assert ask_ai.picks_from('Sure: {"picks": ["XLK", "EWJ"]}') == ["XLK", "EWJ"] and ask_ai.picks_from('{"picks": []}') == []
    assert ask_ai.picks_from("buy XLK") is None and ask_ai.picks_from('{"picks": ["AAPL"]}') is None and ask_ai.picks_from('{"picks": ["XLK","XLK"]}') is None


def test_weekly_value():
    d = ["a", "b", "c", "d"]
    o = pd.DataFrame({"X": [1, 10, 11, 12.], "Y": [1, 20, 20, 20.]}, d)
    c = pd.DataFrame({"X": [1, 11, 12, 15.], "Y": [1, 20, 20, 10.]}, d)
    v = s.weekly([{0}, {1}], o, c, ["a", "c"], np.zeros(4), cost=0)
    assert v.tolist() == pytest.approx([1.1, 1.2, .6]) and v.index[0] == "b"


def test_random_copies_how_much_the_ai_changes():
    picks, rng = [{0, 1, 2}, {0, 1, 5}, {7}, set(), {3, 4}], np.random.default_rng(0)
    r = s.random_like(picks, rng)
    assert [len(x) for x in r] == [3, 3, 1, 0, 2] and len(r[0] & r[1]) == 2 and not r[1] & r[2]
