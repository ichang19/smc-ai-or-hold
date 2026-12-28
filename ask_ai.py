"""Study 1, Method 3: asks the AI for up to 10 ETFs each week, using only prices up to that week's last close.
Run on your own computer: python3 study/ask_ai.py          (about 60 short calls; saves each answer; safe to run again)
Second model (Claude Opus 4.5):  python3 study/ask_ai.py --opus
Same, with room to finish its answers:  python3 study/ask_ai.py --opus --long
See one question without calling the AI:  python3 study/ask_ai.py --show
The API key is read from the parent folder's .env file on this computer and sent only to api.anthropic.com."""
import csv, json, subprocess, sys, time
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
OPUS, LONG = "--opus" in sys.argv, "--long" in sys.argv
MODEL, FIRST_TRADE = "claude-opus-4-5-20251101" if OPUS else "claude-haiku-4-5-20251001", "2025-10-06"
ANSWERS = f"ai_answers{'_opus' * OPUS}{'_long' * LONG}.jsonl"
MAX_TOKENS = 4000 if LONG else 300
NAMES = dict(XLB="US materials", XLE="US energy", XLF="US financials", XLI="US industrials", XLK="US technology", XLP="US consumer staples", XLU="US utilities",
             XLV="US health care", XLY="US consumer discretionary", EWJ="Japan", EWG="Germany", EWU="United Kingdom", EWC="Canada", EWA="Australia", EWZ="Brazil",
             EWH="Hong Kong", EWT="Taiwan", EWY="South Korea", EWS="Singapore", EWW="Mexico", EWL="Switzerland", EWQ="France", EWP="Spain", EWI="Italy",
             EWD="Sweden", EWN="Netherlands", FXI="China", INDA="India")
PROMPT = """You manage a simulated ETF portfolio and rebalance once a week. Choose the ETFs you expect to do best over the next week.

Rules: pick 0 to 10 ETFs from the table. They get equal weights. Trading costs 0.05% per buy or sell, so change picks only when it is worth it. An empty list means cash.

You hold now: {held}

Data at the last close (returns and volatility in percent):
{table}

Answer with only JSON in this form: {{"picks": ["XLK", "EWJ"]}}"""


def load():
    out = {t: [] for t in NAMES}
    for r in csv.DictReader(open(HERE / "data" / "prices.csv")):
        if r["ticker"] in out:
            out[r["ticker"]].append((r["date"], float(r["close"])))
    return {t: sorted(v) for t, v in out.items()}


def decision_days(prices):
    """Last trading day of each week whose next trading day is on or after FIRST_TRADE and in the data."""
    days = [d for d, _ in prices["XLK"]]
    week = lambda d: date.fromisoformat(d).isocalendar()[:2]
    return [a for a, b in zip(days, days[1:]) if week(a) != week(b) and b >= FIRST_TRADE]


def table(prices, day):
    rows = ["ETF | what it holds | 1 week | 1 month | 3 months | 12 months | 3-month volatility | below 12-month high"]
    for t, name in NAMES.items():
        c = [p for d, p in prices[t] if d <= day]
        back = lambda n: (c[-1] / c[-1 - n] - 1) * 100
        r = [b / a - 1 for a, b in zip(c[-64:], c[-63:])]
        mean = sum(r) / 63
        vol = (sum((x - mean) ** 2 for x in r) / 62 * 252) ** .5 * 100
        rows.append(f"{t} | {name} | {back(5):+.1f} | {back(21):+.1f} | {back(63):+.1f} | {back(252):+.1f} | {vol:.0f} | {(c[-1] / max(c[-252:]) - 1) * 100:.1f}")
    return "\n".join(rows)


def picks_from(text):
    """List of tickers, or None if the answer is not valid."""
    try:
        p = json.loads(text[text.index("{"):text.rindex("}") + 1])["picks"]
        return p if isinstance(p, list) and len(p) <= 10 and len(set(p)) == len(p) and all(t in NAMES for t in p) else None
    except (ValueError, KeyError, TypeError):
        return None


def api_key():
    for line in open(HERE.parent / ".env"):
        if line.startswith("ANTHROPIC_API_KEY="):
            key = line.split("=", 1)[1].strip().strip("\"'")
            if key:
                return key
    sys.exit("No ANTHROPIC_API_KEY in the parent folder's .env file.")


def ask(prompt, key):
    body = json.dumps(dict(model=MODEL, max_tokens=MAX_TOKENS, temperature=0, messages=[dict(role="user", content=prompt)]))
    head = f'header = "x-api-key: {key}"\nheader = "anthropic-version: 2023-06-01"\nheader = "content-type: application/json"\n'
    tmp = HERE / "out" / "ask_body.json"
    tmp.write_text(body)
    for n in range(6):
        r = subprocess.run(["curl", "-sS", "-m", "180", "-K", "-", "--data-binary", f"@{tmp}", "https://api.anthropic.com/v1/messages"], input=head, capture_output=True, text=True)
        try:
            got = json.loads(r.stdout)
        except ValueError:
            got = {}
        if got.get("type") == "message":
            return got["content"][0]["text"] if got["content"] else "", got["usage"], got["model"]
        kind = got.get("error", {}).get("type", "")
        if kind in ("authentication_error", "permission_error", "not_found_error", "invalid_request_error"):
            sys.exit(f"The AI service refused: {got['error'].get('message')}")
        time.sleep(2 ** n)
    sys.exit("No answer from the AI service. Run the same command again to go on.")


if __name__ == "__main__":
    prices = load()
    days, file = decision_days(prices), HERE / "out" / ANSWERS
    if "--show" in sys.argv:
        print(PROMPT.format(held="nothing (cash)", table=table(prices, days[0])), f"\n\n[{len(days)} weekly questions, {days[0]} to {days[-1]}]")
        sys.exit()
    done = [json.loads(x) for x in open(file)] if file.exists() else []
    key, held = api_key(), next((d["picks"] for d in reversed(done) if d["picks"] is not None), [])
    for n, day in enumerate(days, 1):
        if n <= len(done):
            continue
        prompt = PROMPT.format(held=", ".join(held) or "nothing (cash)", table=table(prices, day))
        text, usage, model = ask(prompt, key)
        picks = picks_from(text)
        held = held if picks is None else picks
        with open(file, "a") as f:
            f.write(json.dumps(dict(day=day, model=model, prompt=prompt, answer=text, picks=picks, input_tokens=usage["input_tokens"], output_tokens=usage["output_tokens"])) + "\n")
        print(f"{n}/{len(days)} {day}: {'not valid, keeps old picks' if picks is None else ', '.join(picks) or 'cash'}", flush=True)
    print("Done.")
