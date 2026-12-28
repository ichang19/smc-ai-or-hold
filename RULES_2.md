# Study 2: can common improvements give SMC an edge?

Status: DRAFT, written 2026-12-29 before any returns were computed for these
ideas. Commit this file before running anything. Later changes go in the change
log at the bottom, with the reason.

Study 1 found that basic daily SMC entries did not beat random entries on 28
ETFs, 2016 to 2026. That result stands whatever happens here.

## Question

Does any one of eight ideas make SMC entries beat random entries, and does the
winner hold up on assets SMC was never tested on?

## The eight ideas

Ideas 1 to 7 each change one thing in `RULES.md`, Method 1. Idea 8 is a separate
entry. Ideas 2, 3, 7 and 8 follow Ian's own trading notes (`Trading_Self_Study.pdf`),
written before this study.
No combinations and no tuning: the numbers below are fixed.

"Normal daily range" = average true range of the previous 20 trading days.

1. **Trend filter.** Use the setup only if the break day's close is above the
   average close of the last 200 days.
2. **Big gap candle** (notes: order block and FVG, "Gap"). Use the setup only if
   the middle day of a fair value gap is an up day whose body (open to close) is
   at least 2 x the order block's body.
3. **Liquidity sweep.** Use the setup only if, in the 10 trading days ending on
   the break day, some day traded below the latest confirmed swing low and closed
   back above it. A swing low mirrors the swing high rule (3 days each side,
   counted only after the 3 later days have passed).
4. **Confirmation.** Don't buy at the touch. After price first touches the zone,
   wait for a close above the zone top, on the touch day or the next 4 trading
   days, and buy at the next open. Cancel if a day closes below the zone low
   first, or if that open is at or below the zone low.
5. **Wider stop.** Stop = zone low minus 1.0 x the normal daily range, measured
   the day before entry. The target stays at 2 x the new, larger risk.
6. **Macro events.** Don't open a trade if the entry day or any of the next 3
   trading days has a scheduled Fed rate decision, a US jobs report or a US
   inflation (CPI) report. The order stays live and can fill later.
   Dates: Federal Reserve meeting pages, and the BLS Employment Situation and
   CPI archives. Unscheduled Fed meetings don't count, because nobody could have
   known about them. Only the timing is used, never the numbers released.
7. **Half out, then break-even** (notes: "Take Profit"). Sell half at the highest
   high between the order block and the day before entry. From the next day, move
   the stop on the rest to the entry price. The rest sells at twice that first
   distance, at the stop, or at the normal time exit. Random trades use the same
   distances in percent.
8. **Fakeout** (notes: "확인 매매"). A day trades below the latest confirmed swing
   low but closes back above it. Buy at the next open. Stop = that day's low,
   target = 2 x the risk, normal time exit. Each swing low can be used once, and
   only on the first day price goes below it. Skip if the stop is less than 0.3%
   below the entry.

## How each idea is scored

- Average return per trade after 0.05% cost per side, against 1,000 random sets
  with the same asset, year, stop %, target % and time exit.
- **Clusters:** trades that opened on the same day move together to the same
  random day. SMC trades bunch up, and Study 1's random sets ignored that.
- One open trade per asset, but no limit of 10 at once, to keep more trades.
- **Second check for ideas 1 and 6:** random days that pass the same filter. This
  shows whether SMC helps, or only the filter.
- Study 1's fill rules apply: stop before target, no target on the entry day.
- Side check: ties go to the target, and an entry-day target counts only if the
  trade was opened at that day's open.

## Step A: practice, 1999 to 2015, the 28 ETFs

Score the basic version and all eight ideas, and report all nine. The idea with
the lowest share of random sets doing as well goes to Step B, but only if that
share is below 5%. If none is below 5%, the study stops there and reports that.

With eight useless ideas there is about a 34% chance that at least one gets under
5% by luck. Passing Step A is therefore not evidence. Step B is.

## Step B: the one real test

- Assets: the 99 US stocks in my earlier project's `measurement_universe`, from 2016-10-17
  to 2026-11-27. SMC has never been run on them.
- Run once, with the one winning idea.
- It passes if fewer than 5% of random sets do as well. Ideas 1 and 6 must
  also pass the second check before SMC gets the credit.
- The basic version is run beside it for comparison only.

## Setups available, counted without looking at returns

| Version | ETFs up to 2015 | Stocks 2016 to 2026 |
|---|---|---|
| Basic | 1,720 | 2,927 |
| 1. Trend filter | 1,260 | 2,149 |
| 2. Big gap candle | 562 | 1,167 |
| 3. Liquidity sweep | 476 | 847 |
| 4. Confirmation | 1,201 | 2,064 |
| 5. Wider stop | 1,720 | 2,927 |
| 6. Macro events | counted once the dates are loaded | |
| 7. Half out, then break-even | 1,720 | 2,927 |
| 8. Fakeout | 1,737 | 4,204 |

Drafts of idea 2 used the break day's size instead. It was replaced by the rule
in Ian's notes before any returns were seen.

## Left out of this study

From the notes: trend lines, channels, wedges and triangles (two people draw them
differently, so they need their own pattern-finding rules), scaling in, shorting,
and lower time frames (the data is daily).

## Known limits

- The stocks are today's S&P 100, so their returns are flattered. Random entries
  use the same stocks, which removes most but not all of this.
- The stocks cover the same years as Study 1's final test, so Step B is new
  assets, not a new time period. Live paper trading is the stronger proof.
- Ideas with few trades can only show a large edge.
- US events only, although 19 of the ETFs hold foreign stocks.

## Change log

(none)
