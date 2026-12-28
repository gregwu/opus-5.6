# Skill: quick backtest and sweep (backtests/quick.py)

Test a minute-bar rule on all 20 tickers in seconds, scored EXACTLY as the desk scores a card (the desk's own trade
builder: in at the next bar's open, out at the open after the position ends, no cost since 2026-12-28 (greg); its t and daily t).
Read the data ONCE per script, then score as many settings as you like in that same script.

Speed (measured 2026-12-28): load 7 s; one setting 2 s (one timeframe) to 15 s (four timeframes + daily %B).

## The pieces

```python
import sys; sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q
data = Q.load()               # {ticker: 1m bars}, every row before the exam (load(["NVDA", "MU"]) for a few)
```

- `Q.rth(d)`: regular hours only. `Q.on(d, tf)`: tf-minute bars (30, 60, 120, 240) or `"D"` (daily), each placed
  where it is COMPLETE. Build signals on these bars.
- `Q.back(x, d)`: a VALUE on tf bars carried onto 1m bars (held). `Q.at(flag, d)`: an EVENT on tf bars (a cross, a
  divergence) on the one 1m bar where its tf bar completes.
- Indicators, as rustish computes them: `Q.rsi(c, 14)`, `Q.ema(c, n)`, `Q.macd(c, 12, 26, 9)` -> (line, signal),
  `Q.pctb(c, 20, 2)`, `Q.cross_up(a, b)`, `Q.cross_down(a, b)`, `Q.bull_div(low, ind)` (rustish divergence: swing
  lows 5 bars left, 1 confirm bar, 5-60 bars apart; True on the confirm bar).
- Positions: `Q.position(entry, exit)` (long from entry to exit), `Q.hold(entry, n)` (long n bars).
- A RULE is `def rule(d, **settings)` -> a 0/1 position per 1m bar of d. The same function is a card's rule.
- `Q.report(Q.score(data, rule, **settings))`: all / half 1 / half 2 (trades, mean net, t, days, daily t, win) and
  whether it clears today's bar. `Q.sweep(data, rule, Q.grid(a=[...], b=[...]))`: every setting, ranked by HALF 1.

## Example 1: MACD cross on 60m bars (one setting)

```python
def macd_cross(d, fast=12, slow=26, sig=9, tf=60):
    b = Q.on(d, tf)
    line, signal = Q.macd(b.close, fast, slow, sig)
    return Q.back(Q.position(Q.cross_up(line, signal), Q.cross_down(line, signal)), d)
Q.report(Q.score(data, macd_cross), "MACD 12/26/9 60m")
```
Printed (2026-12-28): all 6,426 trades t +1.88 daily t +0.83; half 1 daily t -2.16; half 2 +1.13. Fails.

## Example 2: Double RSI, rustish defaults (daily %B picks the buy and sell timeframes)

```python
LADDER = {0: (30, 240), 1: (30, 240), 2: (240, 120), 3: (240, 60), 4: (240, 30)}   # %B level -> (buy tf, sell tf)
def double_rsi(d, fast=14, slow=50):
    r = Q.rth(d)
    pb = Q.back(Q.pctb(Q.on(r, "D").close), d)                       # the last CLOSED daily bar's %B
    level = pd.cut(pb, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1)
    buy = pd.Series(False, index=d.index); sell = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(r, tf).close
        buy |= Q.at(Q.cross_up(Q.rsi(c, fast), Q.rsi(c, slow)), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
        sell |= Q.at(Q.cross_down(Q.rsi(c, fast), Q.rsi(c, slow)), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
    return Q.position(buy, sell)
Q.report(Q.score(data, double_rsi), "Double RSI 14/50")
```
Printed: all 1,689 trades t +3.28 daily t +2.05; half 1 t +2.17 daily +1.19; half 2 t +2.25 daily +1.40. Fails
(each half under t 3 and daily t 2), but the closest of the three examples.

## Example 3: divergence alone, and a sweep

```python
def div_hold(d, tf=60, hold_bars=7):
    b = Q.on(Q.rth(d), tf)
    line, _ = Q.macd(b.close, 12, 26, 9)
    return Q.back(Q.hold(Q.bull_div(b.low, line), hold_bars), d)
table = Q.sweep(data, div_hold, Q.grid(tf=[30, 60, 240], hold_bars=[3, 7, 14]))   # 9 settings, 18 s
```
Printed: the half-1 winner (30m, hold 7) got half 2 daily t -2.01. Fails. 240m had under 100 trades a half.

## Rules for sweeps (the desk's, not optional)

1. Fix the grid BEFORE you run it and keep it small (at most ~50 settings). Write the grid in your note.
2. The sweep ranks by HALF 1 only. Report the half-1 winner's HALF 2: that is the only fair number. Never pick the
   setting with the best half 2 or the best 'all'.
3. Every setting is a trial: the best of N worthless settings reaches t ~ luck_bar(N) by luck (the sweep prints it).
4. A card: only a setting that clears the bar in BOTH halves (`Q.passes`). Put the swept neighbours in its Variants
   line (at most 11), not the winner alone.
5. Print summaries only (report/sweep print a few lines): never whole frames. Keep scripts in work/; they rebuild
   everything, so save no data files.
