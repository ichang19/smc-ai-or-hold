# Study 4: can Ian, reading charts blind, beat random entries?

Written 2026-12-29, before any chart was marked. Commit this file, `human.py` and
`out/human_key.json` before marking. Later changes go in the change log.

## Why

In study 3's blind check, Ian and the code never marked the same order block (0 of 20).
Study 3 tested a written version of the method, not how he reads charts. This study tests
him, using any evidence he likes: order blocks, fair value gaps, trend lines, channels,
liquidity sweeps, macro timing.

## The charts

- 100 scored charts, plus 5 practice charts that don't count.
- Each shows 150 four-hour candles and ends at the decision point. Nothing after it is in
  the page. Coin and date are hidden, and prices are rescaled so the last close is 100.
- Scored charts: study 3's 12 coins, 2022-01-01 to 2026-11-30, chosen at random by
  `human.py`. No two decision points are less than 10 days apart, whatever the coin, so
  results don't overlap much. Practice charts are from before 2022.
- A flag says if a Fed decision, US jobs report or US CPI report is due that day or the next.
- Moments are random, not chosen because a setup is there. Skipping is normal.

## Ian's decision on each chart

Long, short or skip. For a trade: entry (now, or a waiting order at a price), stop, target,
and which evidence he used.

- No looking up coins, dates or prices. No feedback until all 100 are in.
- At most 25 charts per sitting, and not when tired. He can change an answer until he sends it.

## How a trade plays out

- **Now:** filled at the next bar's open. **Waiting order:** filled when price touches it in
  the next 60 bars (10 days), at the order price or the open if price gaps past it.
  Cancelled if the target is reached first.
- No trade if it would fill at or beyond the stop.
- Stop and target as he set them. If a bar gaps past the stop, the open. If a bar touches
  both, the stop counts. The target can't fill on the entry bar.
- Closed after 60 bars if neither is reached.
- Costs: 0.15% per buy and per sell. The stop must be at least 0.5% from the entry.
- A result is the gain or loss after costs, divided by the planned risk (entry to stop).

## How it is scored

- **Main test:** Ian's average result per filled trade, against 1,000 random sets. Each
  random trade uses the same coin, same quarter, same side and the same entry, stop and
  target distances in percent, but starts at a random bar. **He passes if fewer than 5% of
  random sets do as well.** One test, so the limit isn't split.
- With fewer than 40 filled trades, a fail is reported as "not enough trades to tell".

Reported, but not deciding anything: his side against a coin flip (same charts, sides
swapped at random), longs and shorts, each kind of evidence, one kind of evidence against
several, trades near macro events, and how many charts he skipped.

## What to expect

With about 70 trades, only a large edge can show: roughly 0.3 to 0.4 times the risk per
trade. A fail means "no large edge shown", not "no skill". A pass would need a second set
of new charts, or live paper trading, to confirm it.

## Known limits

- One person, one time frame, a few hours of marking.
- He may recognise a famous crash or rally. He should note it if he does.
- He knows studies 1 to 3 failed, and marks in a page, not on his usual chart.

## Change log

1. 2026-12-29 03:28: Ian marked charts 1 to 15 late at night, before this file was committed
   (it was written before he started and is otherwise unchanged). He asked Claude to look for
   patterns. Claude described only his choices, using what the page shows. No outcome was
   computed or shown. Charts 1 to 15 stay as marked (`answers_4_partial.txt`).
