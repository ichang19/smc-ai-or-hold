# Checks on study 3, added after its results were known

Written 2026-12-29, after the final run and before any check was run. None of these can
change a study 3 result: all three tests failed and stay failed.

## 1. Fake edge test: can the scoring catch a real edge?

- Take the real test-year trades (2022 to 2026) of each test. Move every group of trades
  that opened together to a random bar, keeping coin, quarter, side, stop % and target %.
  That gives a strategy with no edge.
- Plant an edge: for a share of the groups, look at two random bars and cheat by keeping
  the one that turns out better. The share is set to give an average planted edge of 0,
  0.05, 0.1, 0.15, 0.2, 0.3, 0.4 or 0.6% per trade.
- Score each fake strategy with study 3's own rules (both checks under 1.67%), 100 fakes
  per size.
- Good result: almost no passes at zero edge, and nearly all pass once the edge is large.

## 2. Volatility check

- Volatility = average true range of the previous 20 bars, divided by price, known at the open.
- Random trades must start on one of the 100 bars in the same coin and quarter whose
  volatility is closest to the real trade's. Everything else is as in check A. Trades that
  opened together share a bar when their lists have at least 20 bars in common.
- Reported for all three tests, test years. Exploratory only.

## 3. Blind marking: does the code find the order block Ian would mark?

- 20 plain charts from the years up to 2021, 10 breaks up and 10 breaks down, chosen at
  random. In 15 the code found an order block, in 5 it didn't. Each chart ends on the bar
  that breaks structure. Coin, date and price are hidden.
- Ian clicks the order block candle, or "no order block". The code's answers are in
  `out/blind_key.json`, which he shouldn't open first.
- Reported: how often he picked the same candle, a candle within one bar, and how often both
  agreed there was none.
