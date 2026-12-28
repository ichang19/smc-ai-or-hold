"""Downloads 4-hour and 1-hour price bars for 12 coins from Binance's public archive into data/crypto_4h.csv and crypto_1h.csv.
Run on your own computer: python3 study/get_crypto.py   (no account or key needed; safe to run again)"""
import csv, hashlib, io, os, subprocess, sys, time, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

COINS = "BTC ETH BNB LTC NEO XRP ADA EOS XLM TRX ETC IOTA".split()
FIRST, LAST = (2017, 8), (2026, 11)
BASE = os.environ.get("BASE", "https://data.binance.vision/data/spot/monthly/klines")
DATA = Path(__file__).parent / "data"


def fetch(url, tries=8):
    """File content, or None if the archive has no such file. Dropped connections are tried again after a pause."""
    for n in range(tries):
        r = subprocess.run(["curl", "-sS", "--connect-timeout", "15", "-m", "90", "-w", "%{stderr}%{http_code}", url], capture_output=True)
        code = r.stderr.decode()[-3:]
        if code == "404":
            return None
        if r.returncode == 0 and code == "200":
            return r.stdout
        time.sleep(min(2 ** n, 30))
    raise RuntimeError(f"{url}: {r.stderr.decode()}")


def month(job):
    size, coin, y, m = job
    url = f"{BASE}/{coin}USDT/{size}/{coin}USDT-{size}-{y}-{m:02d}.zip"
    blob = fetch(url)
    if blob is None:
        return coin, []
    check = fetch(url + ".CHECKSUM")
    if check is None or hashlib.sha256(blob).hexdigest() != check.split()[0].decode():
        raise RuntimeError(f"Checksum doesn't match: {url}")
    z = zipfile.ZipFile(io.BytesIO(blob))
    rows = []
    for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
        if not r or not r[0].isdigit():
            continue
        t = int(r[0])
        t = t / 1e6 if t > 1e14 else t / 1e3  # microseconds since 2025, milliseconds before
        rows.append((coin, datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M"), *r[1:6]))
    return coin, rows


def download(size):
    out = DATA / f"crypto_{size}.csv"
    if out.exists():
        print(out.name, "is already there, skipping. Delete it to download again.")
        return
    months = [(y, m) for y in range(FIRST[0], LAST[0] + 1) for m in range(1, 13) if FIRST <= (y, m) <= LAST]
    jobs = [(size, c, y, m) for c in COINS for y, m in months]
    data = {c: [] for c in COINS}
    with ThreadPoolExecutor(8) as pool:
        for n, (coin, rows) in enumerate(pool.map(month, jobs), 1):
            data[coin] += rows
            if n % 50 == 0 or n == len(jobs):
                print(f"\r{size}: {n}/{len(jobs)} files", end="", flush=True)
    print()
    if not all(data.values()):
        sys.exit("No data for: " + ", ".join(c for c in COINS if not data[c]))
    DATA.mkdir(exist_ok=True)
    part = out.with_suffix(".part")
    with open(part, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("ticker date open high low close volume".split())
        for c in COINS:
            rows = sorted(set(data[c]), key=lambda r: r[1])
            w.writerows(rows)
            print(f"{c:5} {len(rows):6} bars  {rows[0][1]} to {rows[-1][1]}")
    part.replace(out)
    print("Saved", out)


if __name__ == "__main__":
    for size in ("4h", "1h"):
        download(size)
