"""Rule: eth_geopolitical_momentum_breakout

Buy ETHUSDT at the open of the bar after any 1-hour bar where:
  - %B > 0.8 (close in top 20% of its 20-bar Bollinger band),
  - body >= 60% of total range (strong momentum bar),
  - volume > 1.5x the 20-bar rolling average volume;
sell 12 hours later at the open of the 12th bar after the signal.
"""
import numpy as np
import pandas as pd


def rule_eth_geopolitical_momentum_breakout(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    A trigger bar i has all three:
      %B[i] > 0.8    (Bollinger %B, 20-bar, top 20%)
      body_ratio[i] >= 0.6   (body >= 60% of range)
      vol[i] > 1.5 * vol_avg_20[i]  (volume > 50% above 20-bar avg)

    If triggered at bar i: enter at open of i+1, hold 12 bars.
    """
    close_price = d["close"]
    open_price = d["open"]
    high_price = d["high"]
    low_price = d["low"]
    volume = d["volume"]
    n = len(d)

    # --- Bollinger band %B (20-bar, min_periods=20) ---
    sma20 = close_price.rolling(20, min_periods=20).mean()
    std20 = close_price.rolling(20, min_periods=20).std()
    upper_band = sma20 + 2.0 * std20
    lower_band = sma20 - 2.0 * std20
    bandwidth = upper_band - lower_band
    # Avoid division by zero (flat band)
    percent_b = ((close_price - lower_band) / bandwidth).fillna(0.0)

    # --- Body ratio: |close - open| / (high - low) ---
    body = np.abs(close_price - open_price)
    total_range = high_price - low_price
    # Avoid division by zero
    body_ratio = (body / total_range).replace([np.inf, -np.inf], 0.0).fillna(0.0)

    # --- Volume: 20-bar rolling average ---
    vol_avg20 = volume.rolling(20, min_periods=20).mean()

    # --- Trigger: all three conditions ---
    cond_pb = percent_b > 0.8
    cond_body = body_ratio >= 0.6
    cond_vol = volume > 1.5 * vol_avg20
    trigger = cond_pb & cond_body & cond_vol

    # --- build signal with holding counter ---
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1 (open), hold 12 bars
            if i + 1 < n:
                bars_left = 12

    return pd.Series(signal, index=d.index)


RULES = {"eth_geopolitical_momentum_breakout": rule_eth_geopolitical_momentum_breakout}