"""Rule: rustish_dip_bounce

Buy at the next daily bar after a -5 % close-to-close drop in a liquid,
normal-volatility stock that is in a downtrend (below a falling 50-day SMA),
and hold for 5 trading days.

Conditions (from rustish settings, checked at each daily CLOSE):
  liquid      : price >= $5  AND  dollar volume >= $1M/day
  normal_vol  : ATR14 / close < 7 %   (Wilder's smoothed)
  downtrend   : close < falling 50-day SMA  (SMA14 < 0)
  big_drop    : close-to-close return <= -5 %

On a trigger bar, signal 1 for the next 5 bars (entry at the bar after
the trigger close, the desk approximates "next open" by "next close").
No stop loss; a new trigger while holding does not reset the clock.

Data: panel p with keys 'open', 'high', 'low', 'close', 'volume', 'admitted'
Desk fills: decided at a daily close, held from that close to the next,
0.1% per side.
"""
import numpy as np
import pandas as pd
import math


def rule_rustish_dip_bounce(p):
    """Return 1 = hold, 0 = not, decided at each daily CLOSE using only rows
    up to that date (panel-wide, vectorised where possible)."""

    close = p["close"]
    high = p["high"]
    low = p["low"]
    volume = p["volume"]

    n_dates = len(close)
    n_tickers = len(close.columns)

    # --- 1. Liquid: price >= $5 and dollar volume >= $1M/day ---
    dollar_volume = close * volume
    liquid = (close >= 5.0) & (dollar_volume >= 1_000_000.0)

    # --- 2. ATR14 / close < 7 % (Wilder's smoothing) ---
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    true_range = pd.DataFrame(
        np.maximum(np.maximum(tr1.values, tr2.values), tr3.values),
        index=tr1.index,
        columns=tr1.columns,
    )
    atr = true_range.ewm(alpha=1.0 / 14.0, adjust=False, min_periods=14).mean()
    atr_pct = (atr / close).fillna(999.0)
    normal_vol = atr_pct < 0.07

    # --- 3. Downtrend: close below a falling 50-day SMA ---
    sma50 = close.rolling(50, min_periods=50).mean()
    sma50_declining = sma50.diff(1) < 0.0
    downtrend = (close < sma50) & sma50_declining & sma50.notna()

    # --- 4. -5 % close-to-close drop ---
    prev_c = close.shift(1).fillna(close)
    daily_ret = (close - prev_c) / prev_c
    big_drop = daily_ret <= -0.05

    # --- Combined trigger (all conditions must hold on the trigger bar) ---
    trigger = big_drop & liquid & normal_vol & downtrend

    # --- 5. Build output: hold 5 bars after each trigger ---
    # Convert to plain arrays for the per-stock loop (holding period)
    tr_arr = trigger.values
    sig = np.zeros((n_dates, n_tickers), dtype=int)

    for j in range(n_tickers):
        days_left = 0
        for i in range(n_dates):
            if days_left > 0:
                # Still holding from a prior trigger
                sig[i, j] = 1
                days_left -= 1
            elif tr_arr[i, j]:
                # Trigger: entry on next bar, hold 5 days
                if i + 1 < n_dates:
                    sig[i + 1, j] = 1
                    days_left = 5  # hold 5 bars (entry at i+1, exit at i+6)

    out = pd.DataFrame(
        sig,
        index=close.index,
        columns=close.columns,
    )

    return out


RULES = {"rustish_dip_bounce": rule_rustish_dip_bounce}