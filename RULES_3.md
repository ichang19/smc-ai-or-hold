# Study 3: do order blocks, alone or combined with other signs, beat random entries on crypto?

Version 2, 2026-12-29. Version 1 is in git (commit 001e0b8). What changed and why is
in the change log. The test period (2022 to 2026) has not been looked at.

Two questions:

1. **Plain:** do order blocks drawn the way Ian's notes describe beat random entries?
2. **Combined:** can a small model that weighs seven signs from the notes and macro
   timing pick out order blocks that beat random entries?

## Data

- 4-hour and 1-hour bars from Binance's public archive (`get_crypto.py`), checksums
  verified. 12 coins against USDT: BTC, ETH, BNB, LTC, NEO, XRP, ADA, EOS, XLM, TRX, ETC,
  IOTA. All were large in 2018, and several did badly later, which limits survivorship
  bias. If a coin's data stops, its trades end at the last bar.
- **Learning years:** up to 2019-12-31. **Tuning years:** 2020 and 2021.
- **Test years:** 2022-01-01 to 2026-11-30. Run once, everything together.
- All times are UTC. A signal uses only what was known at that moment.
- "Bar" means one 4-hour bar or one 1-hour bar. The rules use the same number of bars.

## The order block trade

Written for buying (bullish order block). **Shorting is the exact mirror image:** a swing
low, a close below it, the last up candle at the start of the move down, sell at the bottom
of that candle, stop at the end of its upper wick, target at the low of the move.

1. **Swing high:** a bar whose high is above the highs of the 10 bars before and after.
   It counts only once the 10 later bars have closed.
2. **Break of structure:** the first close above the latest swing high. Each swing high
   can be broken once.
3. **Start of the move:** the bar with the lowest low after the swing high, up to the bar
   before the break (the latest one if tied).
4. **Order block:** the last down candle (close below open) at or before the start of the
   move, at most 10 bars back. The zone is that one candle, from its low to its high.
   If any later bar up to the break trades below its low, the block is dead: skip.
5. **Entry:** a buy order at the top of the zone, live for 60 bars after the break. Filled
   there, or at the open if lower. Cancelled if a bar opens at or below the stop.
6. **Stop:** the end of the order block candle's lower wick. If price gaps below, the open.
7. **Target:** the high of the move: the highest high from the order block to the bar
   before entry. Sell everything there.
8. **Skip** if the stop is less than 0.5% below entry, or the target is closer than the stop.
9. **Time exit:** the close of the 60th bar after entry.
10. One open trade per coin and bar size, long or short. If both trigger on the same bar,
    take the one with the more recent break (long if tied). If a bar touches stop and target, the stop counts.
    The target can't fill on the entry bar.

Costs: 0.15% per buy and per sell (0.10% fee plus 0.05% slippage), for longs and shorts. A
short's return is its price gain minus costs, as a share of the entry price, with no
leverage.

## The seven signs

Each is yes or no, and known before the buy order fills.

For shorts, each sign is mirrored too.

| Sign | Yes if (for a long) |
|---|---|
| Liquidity sweep | The order block's low is below the latest swing low confirmed before it |
| 2x gap candle | One of the 3 bars after the order block is an up candle with a body at least 2x the order block's body |
| Fair value gap | A three-bar gap up (bar 3 low above bar 1 high) between the order block and the break |
| At a level (support, or resistance for shorts) | A swing high or low confirmed before the order block, from the last 200 bars, lies inside the zone. The swing high that was broken doesn't count |
| Slow return | Price took at least as many bars to fall from the high of the move as it took to rise from the order block to that high |
| With the trend | The last finished day's close is above the average of the last 50 daily closes (for a short: not above) |
| Macro event near | A scheduled Fed decision, US jobs report or US CPI report falls on the entry day or the next day (`events_crypto.csv`). Only the timing is used, never the numbers |

Swing lows mirror rule 1.

## The model

- One ridge regression for both bar sizes. Inputs: the seven signs, the bar size, and long
  or short. No combinations are added.
- It predicts the trade's result after costs divided by its risk (entry to stop), limited
  to between -1.5 and +5 so a few huge trades can't dominate.
- **Learn** on plain trades that opened and closed by 2019-12-31.
- **Pick rule:** trade if the score is at least the 67th percentile of the learning trades'
  scores, so roughly the best third.
- **Tune** one setting, the ridge strength (1, 10, 100 or 1000): keep the one whose picks
  did best per unit of risk in 2020 and 2021.
- **Refit** once on all trades that closed by 2021-12-31 with that setting, and lock the
  weights and the cutoff in `out/study3_model.json` before the test.
- Reinforcement learning is not used: each setup is one yes or no choice, our trades don't
  move the market, and there are only about 3,600 examples.

## How it is scored

- Average return per trade after costs, against 1,000 random sets: same coin, same side
  (long or short), same calendar quarter, same stop % and target %, same time exit. Trades that opened on the same bar move
  together to the same random bar.
- **Check A:** random bars from the whole quarter.
- **Check B:** random bars with the same trend and macro answers as the real trade, so
  those two can't take credit for the order block. If a quarter has no such bar, the real
  entry bar's own time is used.
- **Three tests:** plain 4-hour, plain 1-hour, and the model's picks (both sizes together).
  Longs and shorts are
  scored together in each. Three chances to get lucky, so the 5% limit is split: **a test passes only if fewer than
  1.67% of random sets do as well in both checks.**
- With fewer than 300 test trades, a fail is reported as "not enough trades to tell".

Reported, but not deciding anything:

- **Did the model help?** Its picks against 1,000 random draws of the same number of plain
  trades.
- The weight of each sign, and the average result with and without it.
- Holding: each coin gets 1/12 of the money, bought at the first open and kept, against
  plain order blocks using a coin's whole share per trade (cash earns nothing).
- Longs and shorts separately. Crypto's own rise or fall helps one side and hurts the other,
  so these are judged against random trades on the same side.
- Results by year, costs at 0.075%, share of risk lost to costs, and a side check where ties
  go to the target and an entry-bar target counts if the trade opened at the open.

## Order of work

1. Commit this file.
2. Build and check everything on data up to 2021, then lock and commit the model.
3. Run the test years once. **No more rule changes after this version,** whatever the build
   years show. Only code that breaks these rules gets fixed.

## Setups available up to 2021, counted without looking at returns

| | 4-hour | 1-hour |
|---|---|---|
| Plain trades | 765 | 2,833 |
| Long / short | 420 / 345 | 1,543 / 1,290 |
| Up to 2019 / 2020 to 2021 | 380 / 385 | 1,347 / 1,486 |

Yes rate (4-hour / 1-hour): sweep 15 / 18%, 2x gap 32 / 36%, fair value gap 83 / 81%, level
55 / 57%, slow return 34 / 34%, with the trend 67 / 60%, macro 16 / 15%.

## Known limits

- The rules were changed after three failures: two studies on ETFs, and version 1 in the
  build years. A pass would need live paper trading to confirm it.
- About 3,600 examples can only teach a very simple model.
- Many 4-hour and 1-hour trades overlap, and crypto coins move together, so there are fewer
  independent trades than it looks.
- Left out from the notes: trend lines, channels, wedges and triangles, taking half out,
  and scaling in.
- Shorting is tested on spot prices. Real shorts would use futures, whose price differs
  slightly and which charge or pay a regular funding fee. Neither is included.

## Change log

1. 2026-12-29, before any returns were computed: added the comparison with holding.
2. 2026-12-29, version 2, **after seeing version 1 lose to random entries in the build years
   (up to 2021)**, and before touching the test years:
   - The order block now follows Ian's notes. Version 1 put the stop at the lowest point of
     the move instead of the order block's wick, which differed in about a third of trades.
   - Fair value gap and uptrend were required in version 1. They are now two of the seven
     signs, because the notes treat extra signs as making a block more reliable.
   - Added shorting, which Ian's notes cover (bearish order blocks).
   - Added the model and the macro sign. Three tests instead of two, so the pass limit went
     from 2.5% to 1.67% each.
