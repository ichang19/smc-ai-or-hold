# How Ian trades, and the rule version of it

## In his own words (2026-12-29)

- Order blocks and FVGs on a smaller scale. Resistance, channels, trend lines and liquidity on a
  bigger scale. He looks for clear moves where the candles clearly show a sign.
- Hits resistance (previous big lows or highs) plus an order block or FVG.
- Channel: expect it to hit the next border and change direction.
- Channel breaks: wait, expect it to come back. If it hits the channel, bounces and goes on with a
  strong order block or FVG, it's a real breakout and the line becomes the new resistance.
- If it comes back in, it was a fakeout. Wait for price to come close to the line again. If it
  turns back into the channel with an order block, take it. He counts this as a liquidity sweep.
- The same works for resistance. If it's real, there should be a clear order block or FVG.
- If it breaks, wait for the retest, and see if it's fake or real by a clear order block or FVG.
- Also uses fractals and RSI, mostly to find where resistance and liquidity are.
- Stop: based on where the resistance breaks, a bit loose because of sweeps, but not too loose.
- Target: the previous peak or resistance line. Often takes half there and lets the rest run to a
  higher one.
- Later the same night: leave RSI out, he doesn't really know it. He uses 1-hour and 15-minute
  charts for entries, sometimes smaller, depending on the time scale of the trade. He takes more than
  half at target 1, because target 2 is riskier, and everything at target 1 if there is clear
  resistance built up over a long time. If that then breaks, he looks for a new entry.

## Rule version (draft, no result computed). Longs; shorts are the mirror image.

"Big" = 4-hour bars. "Small" = 1-hour bars. Range = average true range of 20 bars.

1. **Big levels:** swing highs and lows with 10 bars on each side (large fractals) from the last 150
   big bars, plus the two channel lines.
2. **Channel:** a line through the last two big swing highs and one through the last two big swing
   lows, if they are roughly parallel (over 150 bars the gap changes by less than half) and at least
   3 big ranges apart.
3. **Comes back to a level from above:** within the last 24 small bars price got within 0.25 big
   range of the level, or poked through it by up to 1 big range (a sweep), and is now back above it.
   In the 48 small bars before that, it had closed at least 0.5 big range above the level. So a first
   break upward doesn't count, but its retest does.
4. **Clear sign:** a small-scale FVG upward whose middle candle's body is at least 1 small range and
   at least 2x the body of the order block (the last down candle before it, at most 10 bars back).
5. **Entry:** waiting order at the top of that gap, live for 24 small bars.
6. **Stop:** half a small range below the lowest point of the touch. Skip if that is under 0.5% or over
   2 big ranges from the entry.
7. **Target 1:** the first big level at least 1x the risk away. Skip if there is none.
   - If it is **clear resistance** (at least 2 big swing points within 0.5 big range of it, 30 or more
     big bars apart), sell everything there.
   - Otherwise sell 75% there, and from the next bar move the stop on the rest to the entry.
   **Target 2** for the rest: the next big level at least half a big range further, or the same
   distance again if there is none. Everything is closed after 240 small bars.
8. One open trade per coin. After it closes, any new signal counts, so a broken level can give a new
   entry.
9. RSI and macro timing are not used. Entries use 1-hour bars only. 15-minute entries are left out: that
   data isn't downloaded, and their tighter stops would lose a bigger share to costs.

## Locked 2026-12-29 04:56, before any result was computed

- Ian looked at six example setups with the outcomes hidden and said he would take all six.
  (There were no deliberately bad examples mixed in, so this is agreement, not proof.) On number 5
  he also saw a channel that the code didn't.
- Run once: 12 coins, up to 2021 and 2022 to 2026 separately. 1,000 random sets with the same coin,
  quarter, side and distances. Trades signalled in the same week move together.
- **It counts as a hint of an edge only if fewer than 2.5% of random sets do as well in both
  periods, and the average trade makes money after costs.** These years were already used in
  earlier studies, so it can't be more than a hint.
- No changes after the run.

## Result (run once, 2026-12-29 04:57)

Not a hint of an edge. 2017 to 2021: 2,088 trades, -0.12 times the risk per trade, 87.5% of random
sets as good. 2022 to 2026: 2,619 trades, -0.16, 54% as good. Full numbers in
`out/method_result.json`. The lines above this heading are what was locked before the run.
