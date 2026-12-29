# SMC, AI or hold?

**Can short-term "smart money" chart trading or an AI beat simply holding, or even random trades?**

I believed in smart money concepts (SMC), a popular way of trading from chart patterns. So I wrote the ideas down as exact rules, fixed a pass mark before each main test, and compared them with 1,000 sets of random trades.

**Answer: no fixed SMC rule passed.** From 2016 to 2026, holding 28 ETFs returned 10.9% a year against 1.4% for SMC. One AI model beat random picks over 60 weeks, but a stronger model did not.

![Share of random trade sets that did as well as each strategy](images/random_share.png)

**Full report:** [SMC, AI or Hold? Testing Trading Strategies against Random Trades](https://docs.google.com/document/d/14BvVxPVtqm7Y5C6d7I1dxAlsqkac1ch9OtjN-AselS8/edit)

## Results

| Test | Data | Random sets that did as well | Passed? |
| --- | --- | --- | --- |
| 1. Daily SMC | 28 ETFs, 2016 to 2026, 1,010 trades | 36.4% | No |
| 1. AI: Claude Haiku 4.5 | 28 ETFs, 60 weeks | 3.0% | Yes |
| 1. AI: Claude Opus 4.5 | same 60 weeks | 49.9% | No |
| 2. Eight common improvements | 28 ETFs, 1999 to 2015 (practice) | 14.8% at best | No |
| 3. Order blocks, 4-hour | 12 coins, 2022 to 2026, 910 trades | 69.4% | No |
| 3. Order blocks, 1-hour | same coins, 3,189 trades | 10.0% | No |
| 3. Small model choosing trades | same coins, 1,518 trades | 17.6% | No |
| 4. Me, reading charts with the future hidden | 25 charts, 13 filled trades | 2.6% | Yes |
| My own method as rules | same coins as study 3, 2,619 trades | 54.1% | No |
| 5. Five or more signs must agree | 12 new coins, 8,206 trades | 99.8% | No |

Lower is better. The usual pass mark was under 5%, and stricter where several tests were run.

### The two passes are weak evidence

- **AI:** a rule with no AI, buying the ETFs that rose most over the past three months, returned 26.6% against Haiku's 25.8%. Opus, the stronger model, returned 11.3%, about the same as random.
- **My chart reading:** only 13 trades were filled. Without the best one it would not have passed.

![AI, holding and simple rules over the same 60 weeks](images/ai_returns.png)

## How it was tested

```mermaid
flowchart LR
  A[Write rules and<br/>pass mark] --> B[Save in git]
  B --> C[Build on<br/>practice data]
  C --> D[Run once on<br/>unseen data]
  D --> E[Report it<br/>either way]
```

- **Random baseline:** random trades use the same asset, period, direction, stop and target. What is left is the value of the entry signal.
- **Costs:** 0.05% per side on ETFs and 0.15% on crypto. If one bar touched both the stop and the target, the stop counted.
- **No peeking:** automated tests cut off the future and check that earlier signals don't change.
- **Checking the test itself:** with fake strategies that had no edge, 0 to 2% passed. A real edge of 0.2% per trade was caught 88% of the time on 1-hour bars, but only 9% on 4-hour bars.

## What to keep in mind

- These results cover the exact rules in this repository, not every SMC trader.
- The process was not perfect. I marked 15 of the 25 blind charts before saving study 4's rules. My method as rules and study 5's code were fingerprinted, not committed, before they ran.
- Opus was run twice. In the first run an answer limit cut off 38 of 60 answers, and it failed (72.0%). I raised the limit and repeated it once, after seeing that score.
- Git dates come from my own computer. They show the order of the work but are not independent proof.
- This is a research project, not financial advice.

## Files

| What | Where |
| --- | --- |
| Rules, written first | `RULES.md` (study 1 and AI), `RULES_2.md` to `RULES_5.md`, `IAN_METHOD.md`, `CHECKS.md` |
| My predictions | `PREDICTION*.md` |
| Studies | `run.py` (1), `study2.py`, `study3_v2.py`, `human.py` (4), `method_sim.py`, `study5.py` |
| AI test | `ask_ai.py` asks, `score_ai.py` scores, `ai_review.py` checks |
| Results, including every AI prompt and answer | `out/` |
| Automated tests | `tests/` |

Commit IDs mentioned in the rule files come from the private project this folder was copied from. In this copy, the private project's name was removed from three files (`RULES.md`, `RULES_2.md`, `ask_ai.py`) and my email from every commit, so `RULES.md` no longer matches its fingerprint in `out/final_hashes.txt`. The rules themselves are the same.

## Run it

```
pip install -r requirements.txt
python3 -m pytest tests
```

Price files are not included, so the tests that need them are skipped: 48 of 79 run without them. `get_crypto.py` and `get_crypto_15m.py` download the crypto prices from [Binance's public archive](https://github.com/binance/binance-public-data/). The ETF studies need `data/prices.csv` with the columns `ticker,date,open,high,low,close`; mine came from Yahoo Finance.

## How AI was used

Claude wrote most of the code and drafted most of the rules and this page. I chose the question, supplied the trading notes and method, made the predictions and marked the charts.
