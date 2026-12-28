"""Downloads 15-minute bars for study 5 into data/15m/COIN.csv, one file per coin.
Run on your own computer: python3 study/get_crypto_15m.py   (free, no account; run it again if it stops, finished coins are kept)"""
import csv, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import get_crypto as g

PRACTICE = g.COINS
TEST = "SOL DOGE LINK DOT AVAX ATOM UNI AAVE FIL VET ALGO ZEC".split()
FOLDER = Path(__file__).parent / "data" / "15m"

if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    months = [(y, m) for y in range(g.FIRST[0], g.LAST[0] + 1) for m in range(1, 13) if g.FIRST <= (y, m) <= g.LAST]
    missing = []
    for n, coin in enumerate(PRACTICE + TEST, 1):
        out = FOLDER / f"{coin}.csv"
        if out.exists():
            print(f"{n}/24 {coin}: already there")
            continue
        print(f"{n}/24 {coin}: downloading...", flush=True)
        with ThreadPoolExecutor(4) as pool:
            rows = sorted({r[1:] for _, part in pool.map(g.month, [("15m", coin, y, m) for y, m in months]) for r in part})
        if not rows:
            missing.append(coin)
            print(f"{n}/24 {coin}: no data")
            continue
        part = out.with_suffix(".part")
        with open(part, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow("date open high low close volume".split())
            w.writerows(rows)
        part.replace(out)
        print(f"{n}/24 {coin}: {len(rows)} bars, {rows[0][0]} to {rows[-1][0]}", flush=True)
    print("Done." if not missing else "Done, but no data for: " + ", ".join(missing))
