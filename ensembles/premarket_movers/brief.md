---
name: premarket_movers
owner: greg
status: open
lead: analyst
runs_per_day: none
total_runs: none
stop_after_rejects: none
focus: yes
---
QUESTION (greg, 2026-12-26): which PRE-MARKET patterns pick out a ticker that will rise more than 5% after the open,
usually within the first hour (06:30-07:30 PT)? And can a rule that buys those tickers be traded after 0.2% round-trip
costs?

FORCED FLOW to look for (find and cite research yourself, web): overnight news and earnings re-price a stock before
the open and the regular session finishes the move; short sellers caught by a pre-market gap must cover at the open;
the opening auction gathers orders that pre-market could not fill; a 3x ETF (SOXL) follows its index gap. A chart
pattern with no such reason gets a weak prior.

DATA ON THE DESK: data/minute_sip, one <TICKER>_1m.csv per ticker (20 tickers: AAPL AMD AMZN AVGO GOOG GOOGL INTC IWM
LITE META MRVL MSFT MU NVDA QQQ SNDK SOXL SPCX SPY TSLA), 1-minute bars, timestamp = UTC bar START, pre-market from
04:00 ET (01:00 PT), mostly 2024-04..2026-10 (AMD, MU, NVDA, SOXL from 2022). Convert to Pacific with daylight saving;
backtests/minute_tools.py has the helpers (bars, to_minutes, pt_minutes, pt_date, daily): bars(d, 60) and bars(d, 240)
are 1h and 4h bars, daily(d) regular-session daily bars, each usable only from the minute it is complete. Daily history
is short (mostly 2024-04 on): mind the warmup of daily indicators. Pre-market volume is thin.
Base rate the human's desk measured (2026-12-26, all of data/minute_sip): the first hour's HIGH was at least 5% above the
09:30 ET open on 426 of 14,428 ticker-days (3%): SOXL 118, SNDK 78, LITE 67, MU 34, INTC 30, AMD 22, MRVL 19, TSLA 13,
SPCX 12, NVDA 9, the rest 0-6. A first-hour HIGH is not a tradable return: a card must buy at a price it could get.

ONE STEP PER TURN (greg, 2026-12-26): your context is small. Each turn takes the NEXT step below that memory.md does
not mark done, measures only its 2-3 features, appends the numbers to the note, and ends by writing in memory.md
'step N done' (or 'step N failed: why'). Never start a second step in the same turn. Run work/ scripts, don't read
them whole (head -20 shows what one does); keep printed output to summary tables.
  1. Labels: every ticker-day in data/minute_sip, all of them, not only gappers. Your count must match the 426 of
     14,428 base rate below; if not, find why before going on. Plus the gap vs the prior close.
  2. Pre-market volume vs its 20-day average; pre-market range and where the last price sits in it.
  3. RSI and MACD divergence in the last pre-market hour on 1m and 5m bars.
  4. Divergence or oversold readings on 1h, 4h and daily bars as of 06:30 PT; daily trend and prior days' returns.
  5. 1h and 4h %B as of 06:30 PT, and their path over the last week.
  6. Distance to EMA(50) on 1h and 4h; volume spike on 1h and 4h; yesterday's RVOL.
  7. VWAP: pre-market VWAP distance and reclaim; prior-session VWAP; 20-session low-anchored VWAP.
  8. Combine what held in BOTH halves (at most 3 features); then the TRADABLE version on ALL days the rule fires,
     never only on days already known to be +5% days. Card it only if it clears costs.
  A feature's return is what a buyer at the 06:30 PT open could get, never the first-hour high. No feature may use a
  bar that is not complete before 06:30 PT.

THE HUMAN'S OBSERVATION (2026-12-26): an RSI divergence or a MACD divergence may be the pattern. Test that first, then
explore OTHER possibilities, and on more timeframes than 1m/5m: 1h, 4h and 1d bars too (e.g. a divergence or an
oversold reading on the 1h/4h/daily chart as of the pre-market, the prior days' trend, a multi-day squeeze or base,
the distance from the 20-day high or low, and whether a higher timeframe agrees with the pre-market signal).
ALSO MEASURE (greg, 2026-12-26), each on 1h AND 4h bars as of the last bar complete before 06:30 PT:
  - Bollinger %B = (close - lower band) / (upper band - lower band), bands = SMA(20) +/- 2 standard deviations of
    the closes (say if you use other settings); below 0 = under the lower band, above 1 = over the upper band;
  - distance to EMA(50) = close / EMA(50) of closes - 1, in % (EMA seeded with the first value, as rustish);
  - volume spike = the bar's volume / the mean volume of the 20 bars before it (1h, 4h), and pre-market volume so far
    vs the same pre-market window on each of the 20 days before (thin pre-market bars: count the zero-volume ones).
  - VWAP (greg, 2026-12-26): VWAP = running sum of typical price x volume / running sum of volume, typical price =
    (high + low + close) / 3, from 1m bars (zero-volume bars add nothing). Measure, as of 06:30 PT: the last price vs
    the PRE-MARKET VWAP (anchored at 04:00 ET), in %; a VWAP RECLAIM (price below the pre-market VWAP earlier, closing
    back above it in the last pre-market hour); the last price vs the PRIOR session's VWAP (09:30-16:00 ET of the day
    before); and vs a multi-day VWAP anchored at the lowest low of the last 20 sessions. Pre-market VWAP rests on thin
    volume: report how many shares it is built on.
  Bucket each one (e.g. %B < 0, 0-0.2, ..., > 1; distance in 2% steps; spike 1-2x, 2-4x, > 4x; VWAP distance in 1%
  steps) and report the +5%-day rate per bucket with counts against the 3% base rate, alone and combined with a
  divergence.
Divergence as rustish defines it (rsi_div_cross.rs, macd_divergence.rs; restated in ideas/premarket_div_macd_cross.md):
swing lows 5 bars strict on the left, 1 confirm bar, 5-60 bars apart, known at the confirm bar's close.

NOT ONLY PRE-MARKET (greg, 2026-12-26): a feature may use ANY bar complete before the 06:30 PT open, not just this
morning's pre-market: yesterday's session, the last days and weeks. For example yesterday's RVOL (its regular-session
volume / the mean of the 20 sessions before it, and its last hour's volume vs the same hour on those days); the 1h AND
4h %B PATH over the last week (on each: its lowest reading of the last 5 sessions, how many bars closed under the
lower band, a %B that was under 0 and is now back above it, and whether 1h and 4h agree); the daily trend and the prior days' returns. Report the lookback you
used.

MEASURE FIRST: label each ticker-day (first-hour high >= +5% over the open: yes/no), then measure how the features
known by 06:30 PT (this morning's pre-market and the days before) change that rate, in BOTH halves of the practice days. Ideas: gap vs the prior 13:00 PT
close; pre-market volume vs its own 20-day average; pre-market range and trend; where the last pre-market price sits
in the pre-market range or vs its VWAP; RSI or MACD divergence in the last pre-market hour, on each timeframe.
(ideas/premarket_div_macd_cross.md, already queued with its sweep, tests ONE trading rule built on a pre-market
divergence: don't card that rule again; measuring divergence as a predictor of the +5% day is yours.) Report hit rate vs the 3% base rate with
counts, per ticker group (the 3x ETF, the high-volatility names, the mega caps). Then, and only for a feature that
holds in both halves, measure a TRADABLE version: buy at the 06:30 PT open (or the next bar's open after a signal),
sell after the first close at or above +5%, else by 07:30 PT, after 0.2% round trip.

CARDS: Data that tests it: data/minute_sip. The desk scores minute rules per ticker (one Series per 1m bar, decided at
its close, filled at the next bar's open). Use the card's Variants line for a sweep (thresholds, 1m vs 5m bars,
indicator lengths): each variant is one more trial, so fix them before scoring and keep them few.

LIMITS: 20 tickers is a small, hand-picked universe (several were picked because they moved a lot), so selection bias
is real; say so in Caveats. Most real pre-market gappers are small caps the desk has no bars for: if the pattern needs
them, write 'needs new data: pre-market gappers from rustish's minute cache' in your memory and the human decides.

NOT TRIED BEFORE on this desk, except trials 101-103 (premarket_div_macd_cross on 1m bars, MACD 12/26/9: net t -20 to -24).
