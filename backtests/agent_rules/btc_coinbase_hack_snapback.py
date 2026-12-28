"""Rule: btc_coinbase_hack_snapback

Buy at the open of the first 1-hour bar after a bar where volume >= 5x
the 48-bar rolling average AND the bar's price drop >= 2 percent;
sell 24 hours later at the open of the 24th bar after the signal bar.
"""
import numpy as np
import pandas as pd


def rule_btc_coinbase_hack_snapback(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    A trigger bar i has:
      volume[i] >= 5.0 * 48-bar rolling average volume[i]
      AND
      (open[i] - close[i]) / open[i] >= 0.02  (price drop >= 2%)

    If triggered at bar i: enter at open of i+1, hold 24 bars.
    """
    volume = d["volume"]
    open_price = d["open"]
    close_price = d["close"]
    n = len(d)

    # --- trigger condition (warm-up: min_periods=48 -> no trigger until row 47) ---
    vol_avg = volume.rolling(48, min_periods=48).mean()
    price_drop = (open_price - close_price) / open_price
    trigger = (volume >= 5.0 * vol_avg) & (price_drop >= 0.02)

    # --- build signal with holding counter ---
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1 (open), hold 24 bars
            if i + 1 < n:
                bars_left = 24

    return pd.Series(signal, index=d.index)


RULES = {"btc_coinbase_hack_snapback": rule_btc_coinbase_hack_snapback}