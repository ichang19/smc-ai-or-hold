"""python3 run.py           build period only (up to 2015)
python3 run.py --final   the one real test, 2016 to 2026 (RULES.md: run once)"""
import collections, json, sys
from pathlib import Path

import numpy as np

import engine as e

final = "--final" in sys.argv
start = e.TEST_START if final else "1999-01-01"
out = Path(__file__).parent / "out" / ("final.json" if final else "build.json")
out.parent.mkdir(exist_ok=True)
if final and out.exists():
    sys.exit(f"The final test was already run. See {out}")

data, res = e.load(final), {}
for cost in (0.0005, 0.001):
    trades, smc, inv = e.smc_portfolio(data, e.ETFS, start, cost)
    r = np.array([e.net_return(t.entry, t.exit, cost) for t in trades])
    rand = e.random_sets(data, trades, start, cost)
    hold = e.buy_and_hold(data, e.ETFS, start, cost)
    spy = e.buy_and_hold(data, ["SPY"], start, cost)
    hold, spy = hold.reindex(smc.index).ffill(), spy.reindex(smc.index).ffill()
    rf = e.tbill(data, smc.index.to_numpy())
    gap, ci = e.sharpe_gap(smc, hold, rf)
    res[f"cost {cost:.2%}"] = {
        "period": [smc.index[0], smc.index[-1]],
        "smc_trades": len(r), "smc_avg_trade": r.mean(), "smc_win_rate": (r > 0).mean(),
        "exits": dict(collections.Counter(t.reason for t in trades)),
        "random_avg_trade": rand.mean(), "random_95_range": np.percentile(rand, [2.5, 97.5]).tolist(),
        "share_of_random_sets_as_good": (rand >= r.mean()).mean(),
        "smc_share_invested": inv,
        "smc": e.stats(smc, rf), "hold": e.stats(hold, rf), "spy": e.stats(spy, rf),
        "sharpe_gap_smc_minus_hold": gap, "sharpe_gap_95": ci,
    }
out.write_text(json.dumps(res, indent=1, default=float))
print(out.read_text())
