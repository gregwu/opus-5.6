---
name: rsi_macd_div
owner: greg
status: closed
lead: analyst
runs_per_day: none
total_runs: none
stop_after_rejects: none
focus: no
---
CLOSED (greg, 2026-12-28): all 8 steps measured, nothing cleared the bar in both halves. Double RSI's profit was
mostly being long in a rising market (step 7), rustish's live version failed too (step 8). No new data is coming for
this family; reopen only with a new question from greg.

QUESTION (greg, 2026-12-28): can a DOUBLE RSI rule or a MACD DIVERGENCE rule, as rustish defines them, be traded on the
desk's minute data after 0.2% round-trip costs? Keep working on these two families until one passes the desk's bar
(below) or the human stops you. The desk works on nothing else meanwhile but premarket_movers, the same family
(focus), so every card you write is the desk's next trial: each one raises the luck bar, so measure first and card only what held in BOTH halves.

THE TWO FAMILIES (rustish, read-only: /rustish paths below are the human's code, restated here so you need not read it):
1. DOUBLE RSI (rustish double_rsi.rs, strategies/double_rsi.json): long only. Buy when RSI(fast) crosses OVER
   RSI(slow) on the BUY timeframe; sell when it crosses back UNDER on the SELL timeframe (sell_rule cross; variant
   'below': any close of the sell timeframe with fast under slow). Which timeframes: the last CLOSED %B bar
   (bb_tf, default daily; Bollinger 20, 2) picks one of five levels split at %B 0, 0.25, 0.75, 1:
   buy_tf 30m, 30m, 4h, 4h, 4h and sell_tf 4h, 4h, 2h, 1h, 30m (lowest %B level first). Defaults RSI 14/50; the MACD
   form uses the MACD line over its signal line (5/34/5) instead of the two RSIs. Rule of thumb (the human's): "easy
   buy, ride the trend, hard sell when %B is low; easy sell, hard buy when %B is high".
2. MACD / RSI DIVERGENCE (rustish macd_divergence.rs, rsi_div_cross.rs): a swing low is a bar whose low is strictly
   below the lows of the 5 bars before it and not undercut by the 1 bar after it (the confirm bar); a bullish
   divergence is two consecutive swing lows 5 to 60 bars apart where the later price low is lower and the indicator
   (RSI 14, or the MACD line) is higher; it is known only at the later low's confirm bar close. rsi_div_cross enters on
   an RSI cross after such a divergence; the MACD form enters on a MACD-line cross over its signal (below zero).

DATA ON THE DESK: data/minute_sip, one <TICKER>_1m.csv per ticker (20 tickers: AAPL AMD AMZN AVGO GOOG GOOGL INTC IWM
LITE META MRVL MSFT MU NVDA QQQ SNDK SOXL SPCX SPY TSLA), 1-minute bars, timestamp = UTC bar START, pre-market from
04:00 ET, mostly 2024-04..2026-10 (AMD, MU, NVDA, SOXL from 2022). backtests/minute_tools.py: bars(d, n) builds n-minute
bars (30, 60, 120, 240), daily(d) regular-session daily bars, each usable only from the minute it is complete. Also
data/SOXL_30m_rth.csv (SOXL regular hours from 2022-03) and data/SOXL_1h_rth.csv. Daily history is short: mind the
warmup of daily %B and of RSI(50). Practice halves: 2024-04-01..2025-06-30 and 2025-07-01..2026-10-31.

WHAT THE DESK ALREADY KNOWS (do not repeat these as cards):
- Trial 37: double_rsi with the defaults on SOXL 30m bars: 252 trades, t = 1.40 (bar 3.00): rejected.
- Trials 101-120: premarket_div_macd_cross (a pre-market RSI/MACD divergence, then a MACD cross up, 1m and 5m, 18
  settings): every one negative, t -5 to -88. Entering in the pre-market and the first hour on 1m/5m bars loses.
- premarket_movers (ensembles/premarket_movers/memory.md): a 5m divergence lifted the +5%-day rate in half 1 only;
  oversold readings pick out volatile days but the mean return from the open was negative (about -0.2%).
So: the short timeframes failed. Look at 30m, 1h, 2h, 4h and daily signals, regular hours, holding hours to days.

ONE STEP PER TURN: your context is small. Each turn takes the NEXT step below that memory.md does not mark done,
appends the numbers to the note, and ends by writing in memory.md 'step N done' (or 'step N failed: why'). After step 8,
loop: steps 5-6 again with the next idea from your memory's list. Run work/ scripts, don't read them whole.
  1. Rebuild Double RSI with the defaults on every ticker (30m/1h/2h/4h bars from the 1m bars, regular hours, daily %B).
     Trades, mean net return after 0.2% round trip and t per ticker and per half. Check it against trial 37 on SOXL.
  2. Which part carries the result: per %B level (the five levels), per buy timeframe, per ticker group (SOXL; the
     volatile names AMD MU NVDA SNDK LITE MRVL INTC TSLA; the mega caps; the index ETFs). Counts with every rate.
  3. MACD form of Double RSI (5/34/5 and 12/26/9) and sell_rule below vs cross: same tables.
  4. Divergence as an ENTRY FILTER on 30m/1h/4h bars: a bullish RSI or MACD divergence confirmed in the last N bars
     before a Double RSI buy (N fixed before you look: 5). Does it raise the mean net return in BOTH halves?
  5. Divergence ALONE on 1h/4h/daily bars: buy at the next bar's open after the confirm bar, hold K bars (fix K before
     looking: 1h 7, 4h 5, daily 5) or until the MACD line crosses under its signal. Per timeframe and ticker group.
  6. Combine at most 3 features that held in BOTH halves into ONE rule and card it only if it clears the bar below on
     the tradable version (all days it fires, entries at a price you could get). Variants: fix them in the card.
  7. (greg, 2026-12-28) IS IT TIMING OR JUST BEING LONG? Double RSI made money in step 1 (+0.91% net per trade), but
     it is long only and these stocks mostly rose. Same run as step 1 (defaults, same trades), per half:
     a) buy-and-hold of each ticker and of the equal-weight basket (first regular-session open to last close);
     b) the fraction of regular-session minutes the rule is long, per ticker;
     c) the rule's summed net return per ticker vs buy-and-hold x that fraction (the drift it would earn by being
        long that much at random). Table per ticker and per half, with counts. If the rule does not beat (c), its
        profit is market drift, not timing: write that in memory.md as the step's verdict.
  8. (greg, 2026-12-28) RUSTISH'S LIVE VERSION, exactly. rustish's live settings differ from step 1 in two ways:
     a) 24-hour sessions: rustish builds its bars on Webull's buckets over every session, not regular hours only;
        its daily %B (bb_tf 1440) uses those days. The desk's minute files have no after-hours (bars 04:00-15:59 ET),
        so here that means pre-market plus regular hours: say in the note that after-hours is missing.
        Rebuild step 1 that way (RSI 14/50, the same ladder), fills still at the next minute, costs still 0.2%.
     b) SOXL's own settings (rustish strategies/double_rsi_tickers.json): %B on the last closed 30m bar, RSI 9/30,
        buy_tf 240,30,240,240,240 and sell_tf 60,60,60,30,60 by level, a 3% stop under the entry price. Its
        5-minute 'ema9_reclaim' entry filter is not restated here: leave it out and say so in the note.
     Same tables as step 1 per half. These settings were picked by rustish's own sweep on past data, so half 1 vs
     half 2 is the check: report both, never re-tune them. Each run is a trial: count it in memory.md.
  Keep a short list in memory.md of what to try next (one line each); write 'tried: <what>, t <x>/<y> per half'.

THE PASS BAR (plain code scores your card, you never grade your own): t > 3 in EACH half after 0.2% round-trip costs,
at least 100 trades in each half, the desk's daily t > 2, and today's luck bar (max(3, the luck bar after every trial
so far)). Compute t on independent observations: one return per day for a basket of tickers (stocks that trade the
same day move together; counting each ticker-trade as its own observation inflates t). An edge may not exist: a
measured 'no' is a result, write it down; a weak card is a wasted trial.

NO PEEKING: a signal uses only bars complete before the bar it trades; %B and the timeframe choice use the last CLOSED
bar. Never use data after 2026-10-31 (the exam). Costs: 0.1% per side on every trade.
