# Study 3: does a more realistic SMC beat random entries on 4-hour or 1-hour crypto?

Status: DRAFT, written 2026-12-29 before the data was downloaded. Commit this
file before the download is used. Later changes go in the change log.

Studies 1 and 2 found no reliable edge on daily ETF bars. Those results stand.
Their rules had weaknesses: daily bars were too slow for stops about 1.2% away,
country ETFs trade while their home markets are closed (so some gaps are only time
zones), swing highs were minor, the order block could sit mid-move, and the target
ignored the chart. This study fixes those five things in **one** set of rules, run
separately on 4-hour and 1-hour bars. No other alternatives are tried.

## Data

- 4-hour and 1-hour bars from Binance's public archive (`get_crypto.py`), checksums verified.
- 12 coins against USDT: BTC, ETH, BNB, LTC, NEO, XRP, ADA, EOS, XLM, TRX, ETC,
  IOTA. All were large in 2018. Several did badly later, which limits survivorship
  bias. If a coin's data stops, its trades end at the last bar.
- **Build period:** up to 2021-12-31, for building and checking the code.
- **Test period:** 2022-01-01 to 2026-11-30. Run once.
- All times are UTC. A signal uses only bars that have closed.

"Bar" means one 4-hour bar in the 4-hour test and one 1-hour bar in the 1-hour test.
The rules use the same number of bars in both, so everything is 4 times faster on
1-hour bars. Rule 1 always uses daily closes.

## The trade (long only)

1. **Direction:** the last finished day's close is above the average of the last
   50 daily closes, checked at the break.
2. **Swing high:** a bar whose high is above the highs of the 10 bars before and
   the 10 bars after. It counts only once those 10 later bars have closed.
3. **Break of structure:** the first close above the latest swing high. Each swing
   high can be broken once.
4. **Start of the move:** the bar with the lowest low after the swing high, up to
   the bar before the break (the latest one if tied).
5. **Order block:** the last down bar (close below open) at or before the start of
   the move, at most 10 bars back. The zone top is that bar's high.
6. **Fair value gap:** at least one three-bar gap (bar 3 low above bar 1 high) whose
   middle bar is after the start of the move and before the break.
7. **Entry:** a buy order at the zone top, live for 60 bars after the break
   (10 days on 4-hour bars, 2.5 days on 1-hour). Filled at the zone top, or at the open if lower. Cancelled if a bar opens
   at or below the stop.
8. **Stop:** the lowest low of the move (rule 4). If price gaps below it, the open.
9. **Target:** the highest high from the start of the move to the bar before entry.
   Sell everything there.
10. **Skip** the trade if the stop is less than 0.5% below entry, or if the target is
    closer than the stop.
11. **Time exit:** the close of the 60th bar after entry.
12. One open trade per coin. If a bar touches both stop and target, the stop counts.
    The target can't fill on the entry bar.

Costs: 0.15% per buy and per sell (0.10% fee plus 0.05% slippage).

## How it is scored

- Average return per trade after costs, against 1,000 random sets. Each random trade
  uses the same coin, same calendar quarter, same stop % and target %, same time exit.
- Trades that opened on the same bar move together to the same random bar.
- **Check A:** random bars from the whole quarter.
- **Check B:** only random bars where rule 1 (direction) is true, so the trend filter
  can't take credit for SMC.
- The 4-hour and 1-hour tests are scored separately. Two tests are two chances to get
  lucky, so the 5% limit is split between them.
- **A test passes only if fewer than 2.5% of random sets do as well in both checks.**
- With fewer than 300 test trades, a fail is reported as "not enough trades to tell".

Reported but not decisive: how much of the average risk per trade goes to costs,
results by year, costs at 0.075%, and a side check where
ties go to the target and an entry-bar target counts if the trade opened at the open.

**Compared with holding** (reported, not part of the pass mark): each coin gets 1/12 of
the starting money. Holding buys every coin at the first open of the test period and
keeps it. SMC uses a coin's whole share for each of its trades and sits in cash, earning
nothing, in between. Reported for both: total return, worst drop, and share of time
invested.

## Known limits

- This is the third SMC study. Even with no edge, three tries at 5% give about a 14%
  chance of one pass by luck, so a pass would need live paper trading to confirm it.
- The rules were changed after seeing two failures, though on other markets.
- Stops are tighter on 1-hour bars, so the same costs take a bigger share of each trade.
- The 4-hour and 1-hour tests cover the same coins and years, so they are not
  independent evidence.
- Crypto coins move together, so there are fewer independent trades than it looks.
- Long only, no judgment.

## Change log

1. 2026-12-29, before any returns were computed: added the comparison with holding.
