"""Check 3 of CHECKS.md: Ian's marks against the code's order blocks."""
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).parent / "out"
IAN = dict(enumerate([5, 14, 16, 15, 12, 17, 18, 0, 0, 3, 28, 12, 11, 0, 0, 37, 56, 4, 7, 0], 1))  # 0 = none

key, charts = json.loads((OUT / "blind_key.json").read_text()), json.loads((OUT / "blind_charts.json").read_text())
rows = []
for n, (k, c) in enumerate(zip(key, charts), 1):
    b, code, ian = np.array(c["bars"]), k["order_block"] or 0, IAN[n]
    down = b[:, 3] < b[:, 0]
    right_color = None if not ian else bool(down[ian - 1] == c["up"])
    # position of the lowest low (highest high for a break down) after bar 1
    rows.append(dict(chart=n, up=c["up"], ian=ian, code=code, gap=abs(ian - code) if ian and code else None, right_color=right_color))
both = [r for r in rows if r["ian"] and r["code"]]
res = dict(both_marked=len(both), same=sum(r["gap"] == 0 for r in both), within_one=sum(r["gap"] <= 1 for r in both),
           both_none=sum(not r["ian"] and not r["code"] for r in rows), ian_none_code_yes=sum(not r["ian"] and r["code"] > 0 for r in rows),
           ian_yes_code_none=sum(r["ian"] > 0 and not r["code"] for r in rows),
           ian_earlier=sum(r["ian"] < r["code"] for r in both), ian_later=sum(r["ian"] > r["code"] for r in both), rows=rows)
(OUT / "blind_result.json").write_text(json.dumps(res, indent=1))
for r in rows: print(r)
print({k: v for k, v in res.items() if k != "rows"})
