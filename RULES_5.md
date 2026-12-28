# Study 5: Ian's method across timeframes, only when 5 or more signs agree

Written 2026-12-29, before the data was downloaded. Commit this before downloading.

Ian's idea, after the one-timeframe version failed (IAN_METHOD.md): read the week, day, 4-hour and
1-hour charts for trend, channel, resistance and liquidity, then time the entry with an order block
and FVG on a small chart. Skip unless more than 4 signs agree.

## Data

- 15-minute bars from Binance's public archive (`get_crypto_15m.py`), combined into 1-hour, 4-hour,
  daily and weekly bars. UTC; weeks start on Monday.
- **Practice coins** (used in studies 3 and 4): BTC ETH BNB LTC NEO XRP ADA EOS XLM TRX ETC IOTA.
  Only for building and checking the code, and reported as practice.
- **Test coins, never used in this project:** SOL DOGE LINK DOT AVAX ATOM UNI AAVE FIL VET ALGO ZEC,
  from 2021-01-01 to 2026-11-30. Chosen by name as large in early 2021, before seeing any of their
  data here. Run once.
- A signal uses only bars that have closed on every timeframe.

## The entry sign (required)

On 15-minute bars, an FVG in the trade's direction whose middle candle's body is at least 1 average
15-minute range and at least 2x the body of the order block (the last opposite candle before it, at
most 10 bars back). This counts as sign 1.

## The bigger signs

Each counts once, for a long (shorts are the mirror image). "Range" = average true range of 20 bars
of that timeframe. "Comes back to" a level means the same as rule 3 of IAN_METHOD.md, measured on that
timeframe: within the last 24 hours price got within 0.25 range of it, or poked through by up to 1
range, is back above it now, and had closed at least 0.5 range above it in the 48 hours before that.

2. **Weekly trend:** last closed week above the average of the last 10 weekly closes.
3. **Daily trend:** last closed day above the average of the last 20 daily closes.
4. **Daily level:** comes back to a daily swing high or low (5 bars each side, last 150 days).
5. **4-hour level:** comes back to a 4-hour swing high or low (10 bars each side, last 150 bars).
6. **1-hour level:** the same on 1-hour bars.
7. **Channel:** comes back to a channel line on the daily, 4-hour or 1-hour chart (channel as in
   IAN_METHOD.md rule 2).
8. **Liquidity sweep:** price poked through one of the levels in 4 to 7 before coming back.
9. **1-hour order block and FVG:** the entry sign's rule on 1-hour bars, same direction, completed in
   the last 24 hours, and price hasn't fallen below that order block since.

**Trade only if at least 5 of the 9 agree, including sign 1 and at least one of 4 to 7.**

## The trade

- **Entry:** waiting order at the top of the 15-minute gap, live for 6 hours. Cancelled if target 1
  comes first.
- **Stop:** half a 1-hour range below the lowest point of the last 24 hours. Skip if it is less than 1%
  or more than 2 four-hour ranges from the entry. The 1% floor keeps costs (0.3% for both sides) under
  about a third of the risk.
- **Targets, selling 75% at target 1 or everything at clear resistance, and break-even stop:** as in
  IAN_METHOD.md rule 7, using the 4-hour and daily levels. Closed after 10 days.
- One open trade per coin.
- **No 1-minute entries.** With a 0.3% stop, costs alone would equal the whole risk.

## How it is scored

- 1,000 random sets: same coin, quarter, side and distances. Trades signalled in the same week move
  together.
- **It passes only if, on the test coins, fewer than 5% of random sets do as well and the average trade
  makes money after costs.** One test, one run.
- With fewer than 200 test trades, a fail is reported as "not enough trades to tell".
- Reported but not deciding: results with 1 to 9 signs (to see if more agreement helps), each sign,
  longs and shorts, by year, and the practice coins.

## Known limits

- This is the fifth study, and several versions failed before it. With that many tries, one pass could
  still be luck. A pass would need live paper trading before anyone believed it.
- The test coins are new, but they mostly moved with Bitcoin in the same years.
- **This is the last rule version.** If it fails, the report says so and testing stops.

## Change log

(none)

## Result (run once, 2026-12-29)

**Fail.** Test coins: 8,206 trades, average -0.107 times the risk after costs, random trades -0.046,
99.8% of random sets as good. Practice coins: 10,947 trades, -0.133, 99.9%. A separate replay
matched all 10,947 practice trades. The study5.py used is fingerprinted in `out/study5_hashes.txt`;
it was not yet in git when it ran. Rule testing ends here.
