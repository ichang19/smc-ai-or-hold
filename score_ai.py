"""Scores study 1, Method 3 from out/ai_answers.jsonl: AI picks against random picks, holding and SMC. python3 score_ai.py
Second model (Claude Opus 4.5): python3 score_ai.py --opus"""
import json

import numpy as np
import pandas as pd

import ask_ai
import engine as e

COST, SETS, SEED = 0.0005, 1000, 20261229
PRICE = (5e-6, 25e-6) if ask_ai.OPUS else (1e-6, 5e-6)   # dollars per input and output token assumed for this model


def panel(data, field):
    return pd.DataFrame({t: pd.Series(getattr(data[t], field), data[t].date) for t in e.ETFS}).sort_index().ffill()


def weekly(picks, o, c, days, rate, cost=COST):
    """Daily value of $1. picks[k] (sets of column numbers) is traded at the first open after days[k]."""
    dates = list(o.index)
    trade = {dates.index(d) + 1: p for d, p in zip(days, picks)}
    O, C, start = o.to_numpy(), c.to_numpy(), dates.index(days[0]) + 1
    units, cash, curve = np.zeros(O.shape[1]), 1.0, []
    for i in range(start, len(dates)):
        if curve:
            cash *= 1 + rate[i - 1]
        if i in trade:
            now = units * O[i]
            wealth, want = cash + now.sum(), np.zeros(O.shape[1])
            p = list(trade[i])
            if p:
                want[p] = wealth / len(p)
            fee = cost * np.abs(want - now).sum()
            if p:
                want[p] = (wealth - fee) / len(p)
            units, cash = want / O[i], (0.0 if p else wealth - fee)
        curve.append(cash + (units * C[i]).sum())
    return pd.Series(curve, dates[start:])


def random_like(picks, rng, n=len(e.ETFS)):
    """Random picks with the same number of ETFs, keeping as many from the week before as the AI kept."""
    out, before = [], None
    for k, p in enumerate(picks):
        keep = len(set(p) & set(picks[k - 1])) if k else 0
        stay = list(rng.choice(sorted(out[-1]), keep, replace=False)) if keep else []
        free = [x for x in range(n) if x not in (out[-1] if k else [])]
        need = len(p) - keep
        new = list(rng.choice(free, min(need, len(free)), replace=False))
        out.append(set(map(int, stay + new)))
    return out


def score(answers, data):
    o, c = panel(data, "o"), panel(data, "c")
    rate, column = e.tbill(data, o.index.to_numpy()), {t: k for k, t in enumerate(e.ETFS)}
    held, picks = set(), []
    for a in answers:
        held = held if a["picks"] is None else {column[t] for t in a["picks"]}
        picks.append(held)
    days = [a["day"] for a in answers]
    bill = sum(a["input_tokens"] * PRICE[0] + a["output_tokens"] * PRICE[1] for a in answers)
    ai = weekly(picks, o, c, days, rate)
    rng = np.random.default_rng(SEED)
    rand = np.array([weekly(random_like(picks, rng), o, c, days, rate).iloc[-1] - 1 for _ in range(SETS)])
    begin = ai.index[0]
    hold, spy = e.buy_and_hold(data, e.ETFS, begin, COST), e.buy_and_hold(data, ["SPY"], begin, COST)
    trades, smc, _ = e.smc_portfolio(data, e.ETFS, begin, COST)
    drop = lambda s, first: float((np.r_[first, s] / np.maximum.accumulate(np.r_[first, s]) - 1).min())
    ret = float(ai.iloc[-1] - 1 - bill / 100_000)
    kept = [len(picks[k] & picks[k - 1]) / max(len(picks[k]), 1) for k in range(1, len(picks))]
    return dict(period=[begin, ai.index[-1]], weeks=len(answers), invalid=sum(a["picks"] is None for a in answers), ai_cost_dollars=bill, ai_return=ret,
                random_average=float(rand.mean()), random_95=np.percentile(rand, [2.5, 97.5]).tolist(), share_as_good=float((rand >= ret).mean()),
                hold_return=float(hold.iloc[-1] / 1e5 - 1), spy_return=float(spy.iloc[-1] / 1e5 - 1), smc_return=float(smc.iloc[-1] / 1e5 - 1), smc_trades=len(trades),
                worst_drop=dict(ai=drop(ai, 1), hold=drop(hold, 1e5), spy=drop(spy, 1e5), smc=drop(smc, 1e5)), picks_kept_each_week=float(np.mean(kept)),
                most_picked=pd.Series([e.ETFS[k] for p in picks for k in p]).value_counts().head(8).to_dict())


if __name__ == "__main__":
    answers = [json.loads(x) for x in open(e.Path(__file__).parent / "out" / ask_ai.ANSWERS)]
    need = len(ask_ai.decision_days(ask_ai.load()))
    if len(answers) != need:
        raise SystemExit(f"{len(answers)} of {need} answers so far. Run ask_ai.py again first.")
    res = score(answers, e.load(True))
    (e.Path(__file__).parent / "out" / ask_ai.ANSWERS.replace("answers", "result").replace("jsonl", "json")).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
