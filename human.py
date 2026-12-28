"""Study 4 (RULES_4.md).
python3 human.py charts          picks the charts: out/human_charts.json (for the page) and out/human_key.json
python3 human.py score FILE      scores Ian's pasted answers"""
import json, re, sys

import numpy as np

import study3_v2 as s

SHOW, WAIT, SETS, SEED = 150, 60, 1000, 20261231
USED = 25  # charts scored, out of the 100 picked (RULES_4.md, change log 4)
EVIDENCE = dict(o="order block", f="fair value gap", t="trend line", c="channel", s="liquidity sweep", m="macro", x="other")


def pick_charts():
    events, rng = s.event_days(), np.random.default_rng(SEED)
    late, early = s.load("4h", True), s.load("4h")
    begin, key = s.hours_of("2022-01-01"), []

    def draw(data, n, first, label):
        times, tries = [], 0
        coins = list(data)
        while len(times) < n:
            tries += 1
            assert tries < 200_000
            coin = coins[rng.integers(len(coins))]
            b = data[coin]
            ok = np.arange(SHOW - 1, len(b.c) - 2 * WAIT - 1)
            ok = ok[b.t[ok] >= first]
            i = int(rng.choice(ok))
            if all(abs(b.t[i] - t) >= 240 for t in times):
                times.append(b.t[i])
                key.append(dict(kind=label, coin=coin, bar=i))
                yield b, i

    charts = []
    for data, n, first, label in ((early, 5, 0, "practice"), (late, 100, begin, "scored")):
        for b, i in draw(data, n, first, label):
            w = slice(i - SHOW + 1, i + 1)
            bars = np.array([b.o[w], b.h[w], b.l[w], b.c[w]]).T / b.c[i] * 100
            charts.append(dict(macro=bool(s.macro_near([b.t[i] + 4], events)[0]), bars=np.round(bars, 3).tolist()))
    out = s.HERE / "out"
    (out / "human_charts.json").write_text("[" + ",\n".join(json.dumps(c, separators=(",", ":")) for c in charts) + "]")
    (out / "human_key.json").write_text(json.dumps(key, indent=1))
    print(len(charts), "charts, macro flag on", sum(c["macro"] for c in charts[5:]))


def read(text):
    """'12=L,now,95.2,110,of' -> trades by chart number; S means skip."""
    out = {}
    for n, body in re.findall(r"(?<![P\d])(\d+)=([^;\s]+)", text):
        p = body.split(",")
        if p[0] == "S":
            out[int(n)] = None
            continue
        entry = None if p[1] == "now" else float(p[1])
        t = dict(side=dict(L=1, H=-1)[p[0]], entry=entry, stop=float(p[2]), target=float(p[3]), why=p[4] if len(p) > 4 else "")
        e = entry or 100
        assert t["side"] * (e - t["stop"]) >= .00499 * e and t["side"] * (t["target"] - e) > 0, f"chart {n}: stop or target is on the wrong side"
        out[int(n)] = t
    return out


def play(b, i, t, side=None):
    """Results per unit of planned risk for trade t decided at the close of bars i (array). NaN = never filled."""
    side = side or t["side"]
    if side != t["side"]:   # coin flip: mirror the distances
        t = {k: (200 - t[k] if k in ("stop", "target") or (k == "entry" and t[k]) else t[k]) for k in t}
    v = s.view(b, side)
    unit = np.abs(v.c[i]) / 100
    level = lambda x: side * x * unit
    stop, target, end = level(t["stop"]), level(t["target"]), len(v.c) - 1
    fill_i, fill = np.full(len(i), -1), np.full(len(i), np.nan)
    if t["entry"] is None:
        ok = i + 1 <= end
        fill_i[ok], fill[ok] = i[ok] + 1, v.o[i[ok] + 1]
        plan = level(100)
    else:
        plan = level(t["entry"])
        dip = plan <= v.c[i]
        live = np.ones(len(i), bool)
        for k in range(1, WAIT + 1):
            live &= i + k <= end
            j = np.minimum(i + k, end)
            hit = live & np.where(dip, v.l[j] <= plan, v.h[j] >= plan)
            fill_i[hit] = j[hit]
            fill[hit] = np.where(dip, np.minimum(v.o[j], plan), np.maximum(v.o[j], plan))[hit]
            live &= ~hit & (v.h[j] < target)
    good = (fill_i >= 0) & (fill > stop) & (fill < target)
    res = np.full(len(i), np.nan)
    if good.any():
        px = s.exits(v, fill_i[good], stop[good], target[good])[1]
        res[good] = s.net(fill[good], px, side) / ((plan - stop) / np.abs(plan))[good]
    return res


def score(text, final=True):
    key = [k for k in json.loads((s.HERE / "out" / "human_key.json").read_text()) if k["kind"] == "scored"]
    data, answers, rng = s.load("4h", final), {n: t for n, t in read(text).items() if n <= USED}, np.random.default_rng(SEED)
    begin, events = s.hours_of("2022-01-01"), s.event_days()
    rows, rand, flips = [], [], []
    for n, t in answers.items():
        if t is None:
            continue
        k = key[n - 1]
        b, i = data[k["coin"]], np.array([k["bar"]])
        r = play(b, i, t)[0]
        rows.append(dict(chart=n, side=t["side"], why=t["why"], result=r, macro=bool(s.macro_near([b.t[i[0]] + 4], events)[0])))
        pool = np.flatnonzero((b.q == b.q[i[0]]) & (b.t >= begin))
        rand.append(play(b, rng.choice(pool, SETS), t))
        flips.append([r, play(b, i, t, -t["side"])[0]])
    r, rand, flips = np.array([x["result"] for x in rows]), np.array(rand), np.array(flips)
    filled = ~np.isnan(r)
    sets = np.nanmean(rand, 0)
    coin = rng.integers(0, 2, (SETS, len(r)))
    flipped = np.nanmean(np.where(coin == 0, flips[:, 0], flips[:, 1]), 1)
    part = lambda m: dict(trades=int((m & filled).sum()), avg=float(np.nanmean(r[m])) if (m & filled).any() else None)
    has = {name: np.array([c in x["why"] for x in rows]) for c, name in EVIDENCE.items()}
    kinds = sum(v.astype(int) for v in has.values())
    side, macro = np.array([x["side"] for x in rows]), np.array([x["macro"] for x in rows])
    avg = float(np.nanmean(r))
    share = float((sets >= avg).mean())
    return dict(answered=len(answers), skipped=sum(t is None for t in answers.values()), trades=len(r), filled=int(filled.sum()), avg=avg,
                win_rate=float((r[filled] > 0).mean()), random_avg=float(sets.mean()), random_95=np.percentile(sets, [2.5, 97.5]).tolist(), share_as_good=share,
                passed=share < .05, coin_flip_side_share=float((flipped >= avg).mean()), longs=part(side > 0), shorts=part(side < 0), macro_near=part(macro),
                evidence={k: part(v) for k, v in has.items()}, one_kind=part(kinds == 1), two_kinds=part(kinds == 2), three_or_more=part(kinds >= 3), rows=rows)


if __name__ == "__main__":
    if sys.argv[1] == "charts":
        if (s.HERE / "out" / "human_key.json").exists():
            sys.exit("The charts are already picked.")
        pick_charts()
    else:
        text = open(sys.argv[2]).read()
        missing = USED - len([n for n in read(text) if n <= USED])
        if missing:
            sys.exit(f"{missing} charts have no answer yet. Scoring waits for all {USED}.")
        res = score(text)
        (s.HERE / "out" / "human_result.json").write_text(json.dumps(res, indent=1))
        print(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=1))
