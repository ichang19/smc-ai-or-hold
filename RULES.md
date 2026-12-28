# Do smart money concepts or an AI beat simply holding? Study rules

Status: DRAFT, written 2026-12-28 before any returns were computed. Commit this
file to git before running a test. Any later change goes in the change log at
the bottom, with the reason. Nothing above it gets edited quietly.

## Questions

1. **Main:** do SMC entries make more per trade, after costs, than random
   entries with the same exits? (H0: no difference)
2. Does the SMC portfolio beat buy and hold for the risk it takes?
3. Does the AI pick better than random picks from the same list?

Question 1 decides the headline. The others are secondary.

## Shared by every method

| Item | Rule |
|---|---|
| Assets | 9 US sector ETFs + 19 country ETFs (`us_sectors` and `countries` in `backend/app/config.py`) |
| Why ETFs | Much less survivorship bias than my earlier project's stock list, which is today's S&P 100 |
| Data | Daily open/high/low/close, adjusted for splits and dividends |
| Build period | Up to 2015-12-31. Debug the code only here |
| Test period | 2016-01-01 to 2026-11-27. Run once, after the code is finished |
| Starting money | $100,000 simulated, no borrowing, no shorting |
| Costs | 0.05% per buy and per sell. Repeat at 0.10% as a check |
| Idle cash | Earns the 3-month T-bill rate (^IRX) |
| Taxes | Ignored, and stated as a limitation |

A signal may only use prices up to that day's close. It is acted on the next
trading day at the earliest.

## Method 1: SMC swing trades (long only)

1. **Swing high:** a day whose high is above the highs of the 3 days before and
   the 3 days after. It only counts once those 3 later days have passed.
2. **Break of structure (BOS):** the first close above the latest swing high.
   Each swing high can be broken once.
3. **Order block:** the last down day (close below open) in the 10 trading days
   before the break. The zone is that day's low to its high.
4. **Fair value gap:** at least one three-day gap (day 3 low above day 1 high)
   whose middle day falls after the order block and before the break day. No
   gap, no trade.
5. **Entry:** a buy order at the top of the zone, live for the 20 trading days
   after the break. Filled at the zone top, or at the open if that is lower.
   Cancelled if the day opens at or below the zone low.
6. **Stop:** the zone low, or the open if price gaps below it. Skip the trade
   if the stop is less than 0.3% below the entry.
7. **Target:** entry + 2 x (entry - stop). Not allowed on the entry day.
8. **Time exit:** the close of the 20th trading day after entry.
9. If a day touches both stop and target, assume the stop came first.
10. **Size:** 10% of the account per trade, at most 10 open, one per ETF. If too
    many fill at once, take the most recent break, then alphabetical order.

Setup count, checked without looking at returns and before the 0.3% and size
limits: 1,720 up to 2015 and 1,138 in the test period.

## Method 2: Random entry (the luck check)

For every SMC trade, pick a random day in the same ETF and same calendar year.
Buy at the open, with the same stop and target distances in percent and the same
time exit. Repeat the whole set 1,000 times.

## Method 3: AI

- Model: `claude-haiku-4-5-20251001`, temperature 0, one fixed prompt saved here.
- Clean test: from 2025-10-06 only. The model snapshot is dated 2025-10-01, so it
  cannot have seen later prices. Earlier dates are not used as evidence.
- After each week's last close it sees, per ETF: 1-week, 1-month, 3-month and
  12-month return, 3-month volatility, and distance from the 12-month high.
- It returns up to 10 ETFs. Buy them in equal weights at the next open and hold
  until the next weekly decision. An invalid answer means no change that week.
- Save every prompt and answer. Subtract the API cost from the result.
- Luck check: 1,000 random portfolios with the same number of ETFs each week.

## Method 4: Long-term holding (the baseline)

Equal weight in every ETF with at least 252 days of history, rebalanced on the
first trading day of each year. Also report SPY buy and hold.

## What gets reported

- Per trade: average return after costs, win rate, number of trades.
- Per portfolio: yearly return, volatility, Sharpe ratio, worst drawdown, share
  of time invested.
- Question 1: the share of the 1,000 random sets that did as well as SMC or better.
  SMC "beats luck" only if that share is below 5%.
- Question 2: Sharpe difference with a 95% block-bootstrap interval (20-day blocks).
- Question 3: the same random-share test. About 14 months is short, so this is
  reported as early evidence only.
- Methods are compared only over the same dates. The AI comparison therefore
  uses 2025-10-06 onward for all methods.
- Results are reported whichever way they come out.

## Live paper trading

Starts after the test is finished, with the same rules and no changes. The first
week only checks that signals, fills and logs work. It is not evidence about
which method is best.

## Known limits

- These are one exact version of SMC. Discretionary traders may differ.
- Daily bars only, so nothing here applies to intraday SMC.
- Country and sector ETFs move together, so trades are not fully independent.
- The ETF list was chosen today; funds that closed are missing.

## Change log

1. 2026-12-29, before the final run: added a side check (`friendly.py`). Daily
   bars don't show whether the stop or target was hit first, and in the practice
   years that assumption moved the SMC average from -0.07% to -0.21% per trade.
   The side check repeats question 1 with ties going to the target and the
   target allowed on the entry day. The main result still uses rules 7 and 9.
2. 2026-12-29, before the AI (Method 3) was asked anything: the fixed prompt is `PROMPT` in
   `ask_ai.py`, and the scoring is `score_ai.py`. The first decision uses the close of 2025-10-03 and
   trades on 2025-10-06. An empty list means cash. Random portfolios hold as many ETFs as the AI each
   week and also keep as many from the week before, so trading costs don't favor either side. The AI
   "beats luck" only if fewer than 5% of them do as well. Studies 1 to 5 were already finished.
3. 2026-12-29, after the Haiku 4.5 result was known and before Opus 4.5 was asked anything: one more
   model, `claude-opus-4-5-20251101`, to see whether a stronger model does better. Only the model
   changes; the prompt, settings, weeks, prices and scoring stay the same. Anthropic lists its training
   data as ending in August 2025, before the first trade. The model itself is dated 2025-11-01, so this
   relies on that published date. Newer models trained on later data are not used.
   - This is a second try on the same weeks, so the pass mark is stricter: fewer than 2.5% of random
     portfolios do as well.
   - Also reported, not pass marks: Haiku 4.5's return, the no-AI rule of picking the ETFs that rose
     most over the past 3 months, and the result without South Korea and Taiwan.
   - One run only, and it is reported whatever it shows. No other model is tried after this.
4. 2026-12-29, after the first Opus 4.5 run was scored: 38 of its 60 answers were cut off by the
   300-token answer limit in `ask_ai.py`, so most weeks it never got to give its picks. That limit was
   set for Haiku, which answers briefly. The first run failed (72.0% of random portfolios did as well)
   and stays in the results, but it can't show how good the model's picks are.
   - One repeat, with the limit raised to 4,000 tokens. Nothing else changes: same model, prompt,
     temperature, weeks, prices, scoring and 2.5% pass mark. The prediction stays the one written before
     the first run.
   - Both runs are reported. The repeat was decided after seeing the first score, and the report says so.
   - Nothing is repeated after this, whatever it shows.
5. 2026-12-29, result of the Opus 4.5 repeat (all 60 answers valid): +11.3% against an average of 11.5%
   for random portfolios. 49.9% did as well, so it failed. Prediction ("beat both") was wrong. AI
   testing on these weeks ends here.
