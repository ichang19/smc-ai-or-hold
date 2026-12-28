"""Checks 1 and 2 of CHECKS.md. python3 checks.py volatility | python3 checks.py edge "plain 4h" """
import json, pickle, sys, time
from multiprocessing import Pool

import numpy as np
import pandas as pd

import study3_v2 as s

BEGIN = s.hours_of("2022-01-01")
SIZES = (0, .0005, .001, .0015, .002, .003, .004, .006)
FAKES = 100
BEGAN, MINUTES = time.time(), 2.2  # stop, save and exit after this long; run the same command again to go on


def world():
    data, events, cands = s.everything(True)
    model = json.loads((s.HERE / "out" / "study3_model.json").read_text())
    plain = s.one_at_a_time(cands, BEGIN)
    tests = {"plain 4h": [t for t in plain if t.size == "4h"], "plain 1h": [t for t in plain if t.size == "1h"],
             "model picks": s.pick(cands, model, BEGIN)}
    return data, events, tests


def volatility(b):
    prev = np.r_[b.c[0], b.c[:-1]]
    tr = np.maximum(b.h, prev) - np.minimum(b.l, prev)
    return pd.Series(tr).rolling(20).mean().shift(1).to_numpy() / b.o


def groups_of(trades):
    g = {}
    for t in trades:
        g.setdefault(t.t, []).append(t)
    return list(g.values())


def returns_at(b, t, times):
    """Net returns of trade t moved to the given bar times (b is already flipped for shorts)."""
    i = np.searchsorted(b.t, times)
    p = b.o[i]
    return s.net(p, s.exits(b, i, p * (t.stop / t.entry), p * (t.target / t.entry))[1], t.side)


def volatility_check(data, trades, n=1000, seed=s.SEED):
    rng, total, alone, vol = np.random.default_rng(seed), np.zeros(n), 0, {}
    real, drawn = [], []

    def pool(t):
        b = data[t.size][t.coin]
        v = vol.setdefault((t.size, t.coin), volatility(b))
        k = np.flatnonzero((b.q == b.q[t.i]) & (b.t >= BEGIN))
        near = k[np.argsort(np.abs(v[k] - v[t.i]), kind="stable")[:100]]
        real.append(v[t.i]); drawn.append(v[near].mean())
        return np.sort(b.t[near])

    for group in groups_of(trades):
        pools = [pool(t) for t in group]
        both = pools[0]
        for p in pools[1:]:
            both = np.intersect1d(both, p)
        shared = len(both) >= 20
        alone += not shared
        draw = rng.choice(both, n) if shared else None
        for t, p in zip(group, pools):
            total += returns_at(s.view(data[t.size][t.coin], t.side), t, draw if shared else rng.choice(p, n))
    rand, avg = total / len(trades), float(np.mean([t.ret for t in trades]))
    usual = np.mean([np.nanmean(vol[t.size, t.coin][(data[t.size][t.coin].q == data[t.size][t.coin].q[t.i])]) for t in trades])
    return dict(trades=len(trades), smc_avg=avg, random_avg=rand.mean(), random_95=np.percentile(rand, [2.5, 97.5]).tolist(),
                share_as_good=(rand >= avg).mean(), groups_drawn_alone=alone, groups=len(groups_of(trades)),
                volatility_at_trades=float(np.mean(real)), volatility_matched=float(np.mean(drawn)), volatility_quarter_average=float(usual))


# ---- fake edge ----

def pools_for(data, trades):
    out, cache = [], {}
    for group in groups_of(trades):
        both = None
        for t in group:
            b = data[t.size][t.coin]
            key = t.size, t.coin, b.q[t.i]
            if key not in cache:
                cache[key] = b.t[(b.q == key[2]) & (b.t >= BEGIN)]
            both = cache[key] if both is None else np.intersect1d(both, cache[key])
        out.append((group, both))
    return out


def moved(data, t, time, ret):
    b = data[t.size][t.coin]
    i = int(np.searchsorted(b.t, time))
    p = s.view(b, t.side).o[i]
    return s.Trade(t.size, t.coin, t.side, i, p, p * (t.stop / t.entry), p * (t.target / t.entry), True, 0, 0, i, 0.0, ret, time, time, True)


def job(a):
    k, size, avg, times, rets = JOBS[a]
    trades = [moved(DATA, t, times[n], rets[n]) for n, t in enumerate(ORDER)]
    r, _ = s.random_sets(DATA, trades, BEGIN, EVENTS, matched=True)
    return k, size, float((r >= avg).mean())


def prepare(trades):
    rng = np.random.default_rng(s.SEED + 1)
    null, _ = s.random_sets(DATA, trades, BEGIN, EVENTS)
    pools = pools_for(DATA, trades)
    # two candidate bars per group for every fake strategy
    m, n = len(SIZES) * FAKES, len(trades)
    times, rets = [], []
    for group, pool in pools:
        t2 = rng.choice(pool, (2, m))
        r = np.array([[returns_at(s.view(DATA[t.size][t.coin], t.side), t, t2[c]) for c in (0, 1)] for t in group])  # trade, bar, fake
        times.append(t2); rets.append(r)
    sums = np.array([r.sum(0) for r in rets])                      # group, bar, fake
    gain = (sums.max(1) - sums.mean(1)).sum(0).mean() / n          # edge if every group cheats
    jobs, fakes = [], {}
    for z, size in enumerate(SIZES):
        for f in range(FAKES):
            k = z * FAKES + f
            cheat = rng.random(len(pools)) < size / gain
            bar = np.where(cheat, sums[:, :, k].argmax(1), 0)
            avg = sums[np.arange(len(pools)), bar, k].sum() / n
            share = (null >= avg).mean()
            fakes[k] = dict(size=size, avg=avg, a=share, b=None)
            if share < s.LIMIT:
                at = [(times[g][bar[g], k], rets[g][j, bar[g], k]) for g, (group, _) in enumerate(pools) for j in range(len(group))]
                jobs.append((k, size, avg, *np.array(at).T))
    return gain, float(null.mean()), fakes, jobs


def edge_test(name, trades):
    global JOBS, ORDER
    ORDER = [t for group in groups_of(trades) for t in group]
    n = len(trades)
    save = s.HERE / "out" / f"progress_{name.replace(' ', '_')}.pkl"
    if save.exists() and save.stat().st_size:
        gain, null_avg, fakes, jobs = pickle.loads(save.read_bytes())
    else:
        gain, null_avg, fakes, jobs = prepare(trades)
        save.write_bytes(pickle.dumps((gain, null_avg, fakes, jobs)))
    JOBS, done_file = jobs, save.with_suffix(".json")
    done = json.loads(done_file.read_text()) if done_file.exists() else {}
    for k, b in done.items():
        fakes[int(k)]["b"] = b
    left = [n for n, j in enumerate(jobs) if fakes[j[0]]["b"] is None]
    with Pool() as p:
        while left and time.time() - BEGAN < MINUTES * 60:
            for k, _, b in p.map(job, left[:8], chunksize=1):
                fakes[k]["b"] = done[str(k)] = b
            done_file.write_text(json.dumps(done))
            left = left[8:]
    if left:
        sys.exit(f"{len(jobs) - len(left)} of {len(jobs)} done. Run the same command again.")
    res = {}
    for size in SIZES:
        some = [x for x in fakes.values() if x["size"] == size]
        res[f"{size:.2%}"] = dict(real_edge=float(np.mean([x["avg"] for x in some]) - null_avg),
                                  pass_A=np.mean([x["a"] < s.LIMIT for x in some]),
                                  pass_both=np.mean([x["b"] is not None and x["b"] < s.LIMIT for x in some]))
    return dict(trades=n, full_cheating_edge=gain, sizes=res)


if __name__ == "__main__":
    DATA, EVENTS, TESTS = world()
    what = sys.argv[1]
    if what == "volatility":
        out = {k: volatility_check(DATA, v) for k, v in TESTS.items()}
    else:
        out = edge_test(sys.argv[2], TESTS[sys.argv[2]])
    name = "check_volatility" if what == "volatility" else "check_edge_" + sys.argv[2].replace(" ", "_")
    (s.HERE / "out" / f"{name}.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))
