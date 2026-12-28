"""Study engine: SMC entries vs random entries vs buy and hold. Implements RULES.md."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

SECTORS = "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()
COUNTRIES = "EWJ EWG EWU EWC EWA EWZ EWH EWT EWY EWS EWW EWL EWQ EWP EWI EWD EWN FXI INDA".split()
ETFS = SECTORS + COUNTRIES
BUILD_END = "2015-12-31"
TEST_START, TEST_END = "2016-01-01", "2026-11-27"

SWING, OB_LOOKBACK, ORDER_LIFE, HOLD = 3, 10, 20, 20
MIN_RISK, REWARD, SLOTS, WEIGHT = 0.003, 2.0, 10, 0.10


@dataclass
class Bars:
    date: np.ndarray
    o: np.ndarray
    h: np.ndarray
    l: np.ndarray
    c: np.ndarray


@dataclass
class Setup:
    ticker: str
    swing: int   # bar index of the swing high
    ob: int      # order block bar
    bos: int     # break-of-structure bar
    top: float
    bot: float


@dataclass
class Trade:
    ticker: str
    entry_i: int
    exit_i: int
    entry: float
    stop: float
    target: float
    exit: float
    reason: str
    setup: Setup | None = None


def load(final: bool = False, path: Path = Path(__file__).parent / "data" / "prices.csv") -> dict[str, Bars]:
    """Prices per ticker. Test-period bars are dropped unless final=True."""
    df = pd.read_csv(path)
    df = df[df.date <= (TEST_END if final else BUILD_END)]
    return {
        t: Bars(*(g[k].to_numpy() for k in ("date", "open", "high", "low", "close")))
        for t, g in df.sort_values("date").groupby("ticker")
    }


def find_setups(b: Bars, ticker: str = "") -> list[Setup]:
    out, swing, broken = [], None, True
    for t in range(2 * SWING, len(b.c)):
        k = t - SWING  # newest bar whose 3 later days have passed
        if b.h[k] > b.h[k - SWING:k].max() and b.h[k] > b.h[k + 1:t + 1].max():
            swing, broken = k, False
        if broken or b.c[t] <= b.h[swing]:
            continue
        broken = True
        ob = next((i for i in range(t - 1, max(t - OB_LOOKBACK, 0) - 1, -1) if b.c[i] < b.o[i]), None)
        if ob is None:
            continue
        if any(b.l[m + 1] > b.h[m - 1] for m in range(ob + 1, t)):
            out.append(Setup(ticker, swing, ob, t, float(b.h[ob]), float(b.l[ob])))
    return out


def run_exit(b: Bars, i: int, stop: float, target: float) -> tuple[int, float, str]:
    """Exit bar, price and reason for a position opened during bar i."""
    if b.l[i] <= stop:
        return i, stop, "stop"
    last = min(i + HOLD, len(b.c) - 1)
    for j in range(i + 1, last + 1):
        if b.l[j] <= stop:
            return j, float(min(b.o[j], stop)), "stop"
        if b.h[j] >= target:
            return j, target, "target"
    return last, float(b.c[last]), "time" if last == i + HOLD else "end of data"


def net_return(entry: float, exit_: float, cost: float) -> float:
    return exit_ * (1 - cost) / (entry * (1 + cost)) - 1


def smc_portfolio(data: dict[str, Bars], tickers: list[str], start: str, cost: float, cash0: float = 100_000.0):
    """Returns (trades, daily equity Series, average share invested)."""
    cal = np.unique(np.concatenate([data[t].date for t in tickers]))
    index = {t: {d: i for i, d in enumerate(data[t].date)} for t in tickers}
    rate = tbill(data, cal)
    waiting = {t: find_setups(data[t], t) for t in tickers}
    live: dict[str, list[Setup]] = {t: [] for t in tickers}
    cash, equity, held = cash0, cash0, {}  # held: ticker -> (Trade, shares)
    trades, curve, invested = [], [], []

    for n, day in enumerate(cal):
        active = day >= start
        if active and curve:
            cash *= 1 + rate[n - 1]
        free = SLOTS - len(held)
        busy = set(held)
        fills = []
        for t in tickers:
            i = index[t].get(day)
            if i is None:
                continue
            b, keep = data[t], []
            for s in live[t]:
                if i > s.bos + ORDER_LIFE or b.o[i] <= s.bot:
                    continue
                if b.l[i] > s.top:
                    keep.append(s)
                    continue
                price = float(min(b.o[i], s.top))
                if active and t not in busy and (price - s.bot) / price >= MIN_RISK:
                    fills.append((s, i, price))
            live[t] = keep
            while waiting[t] and waiting[t][0].bos <= i:  # known at today's close, usable tomorrow
                live[t].append(waiting[t].pop(0))
        if not active:
            continue

        # One per ETF (its most recent break), then most recent break across ETFs, then A-Z.
        fills.sort(key=lambda f: f[0].ticker)
        fills.sort(key=lambda f: data[f[0].ticker].date[f[0].bos], reverse=True)
        taken = set()
        for s, i, price in fills:
            if s.ticker in taken or len(taken) >= free:
                continue
            taken.add(s.ticker)
            spend = min(WEIGHT * equity, cash)
            shares = spend / (price * (1 + cost))
            cash -= spend
            target = price + REWARD * (price - s.bot)
            j, px, why = run_exit(data[s.ticker], i, s.bot, target)
            tr = Trade(s.ticker, i, j, price, s.bot, target, px, why, s)
            trades.append(tr)
            held[s.ticker] = (tr, shares)

        for t in list(held):
            tr, shares = held[t]
            if data[t].date[tr.exit_i] == day:
                cash += shares * tr.exit * (1 - cost)
                del held[t]
        value = 0.0
        for t, (tr, shares) in held.items():
            i = np.searchsorted(data[t].date, day, side="right") - 1
            value += shares * data[t].c[i]
        equity = cash + value
        curve.append((day, equity))
        invested.append(value / equity)
    s = pd.Series(dict(curve))
    return trades, s, float(np.mean(invested))


def random_sets(data: dict[str, Bars], trades: list[Trade], start: str, cost: float, n: int = 1000, seed: int = 20261228) -> np.ndarray:
    """Average net return of n sets of random entries, each matched to the SMC trades (ETF, year, stop and target %)."""
    rng = np.random.default_rng(seed)
    total = np.zeros(n)
    for tr in trades:
        b = data[tr.ticker]
        year = b.date[tr.entry_i][:4]
        days = np.flatnonzero((b.date >= max(start, year)) & (b.date < str(int(year) + 1)))
        i = rng.choice(days, n)
        risk = (tr.entry - tr.stop) / tr.entry
        entry = b.o[i]
        stop, target = entry * (1 - risk), entry * (1 + REWARD * risk)
        end = len(b.c) - 1
        last = np.minimum(i + HOLD, end)
        px = np.where(b.l[i] <= stop, stop, np.nan)
        for k in range(1, HOLD + 1):
            j = np.minimum(i + k, end)
            open_ = np.isnan(px) & (i + k <= last)
            hit_stop = open_ & (b.l[j] <= stop)
            hit_target = open_ & ~hit_stop & (b.h[j] >= target)
            px = np.where(hit_stop, np.minimum(b.o[j], stop), np.where(hit_target, target, px))
        px = np.where(np.isnan(px), b.c[last], px)
        total += px * (1 - cost) / (entry * (1 + cost)) - 1
    return total / len(trades)


def buy_and_hold(data: dict[str, Bars], tickers: list[str], start: str, cost: float, cash0: float = 100_000.0, min_bars: int = 252) -> pd.Series:
    """Equal weight in every ETF with enough history, rebalanced at the first open of each year."""
    o = pd.DataFrame({t: pd.Series(data[t].o, data[t].date) for t in tickers}).sort_index()
    c = pd.DataFrame({t: pd.Series(data[t].c, data[t].date) for t in tickers}).sort_index()
    bars = c.notna().cumsum()
    c_ff = c.ffill()
    o = o.fillna(c_ff)
    shares, cash, year, out = pd.Series(0.0, tickers), cash0, None, {}
    for day in c.index[c.index >= start]:
        if day[:4] != year:
            year = day[:4]
            px = o.loc[day]
            before = bars.loc[:day].iloc[-2] if len(bars.loc[:day]) > 1 else bars.loc[day] * 0
            ok = before[before >= min_bars].index
            now = (shares * px).fillna(0.0)
            wealth = cash + now.sum()
            want = pd.Series(0.0, tickers)
            want[ok] = wealth / len(ok)
            fee = cost * (want - now).abs().sum()
            want[ok] = (wealth - fee) / len(ok)
            shares, cash = (want / px).fillna(0.0), 0.0
        out[day] = cash + (shares * c_ff.loc[day]).fillna(0.0).sum()
    return pd.Series(out)


def tbill(data: dict[str, Bars], cal: np.ndarray) -> np.ndarray:
    """Daily T-bill return for each calendar day (^IRX is a yearly percent)."""
    irx = pd.Series(data["^IRX"].c, data["^IRX"].date)
    full = irx.reindex(np.union1d(irx.index, cal)).ffill().reindex(cal).fillna(0.0)
    return full.to_numpy() / 100 / 252


def stats(curve: pd.Series, rf: np.ndarray, cash0: float = 100_000.0) -> dict:
    r = curve.to_numpy() / np.r_[cash0, curve.to_numpy()[:-1]] - 1
    ex = r - rf
    path = np.r_[cash0, curve.to_numpy()]
    return {
        "yearly_return": (path[-1] / cash0) ** (252 / len(r)) - 1,
        "volatility": r.std(ddof=1) * 252 ** 0.5,
        "sharpe": ex.mean() / ex.std(ddof=1) * 252 ** 0.5,
        "worst_drawdown": (path / np.maximum.accumulate(path) - 1).min(),
    }


def sharpe_gap(a: pd.Series, b: pd.Series, rf: np.ndarray, n: int = 5000, block: int = 20, seed: int = 20261228):
    """Sharpe(a) - Sharpe(b) with a 95% circular block-bootstrap interval."""
    x = np.column_stack([s.to_numpy()[1:] / s.to_numpy()[:-1] - 1 - rf[1:] for s in (a, b)])
    sh = lambda m: m.mean(-2) / m.std(-2, ddof=1) * 252 ** 0.5
    rng = np.random.default_rng(seed)
    T, gaps = len(x), []
    for _ in range(n):
        at = (rng.integers(0, T, -(-T // block))[:, None] + np.arange(block)).ravel()[:T] % T
        s = sh(x[at])
        gaps.append(s[0] - s[1])
    s = sh(x)
    return float(s[0] - s[1]), tuple(np.percentile(gaps, [2.5, 97.5]).tolist())
