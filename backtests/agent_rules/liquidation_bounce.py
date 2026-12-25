"""Rule: liquidation_bounce

Buy at the open of the bar immediately after any 1-hour bar in ETHUSDT
where the bar's drop is at least 5 percent of its open and the bar's volume
is at least 2.5x the 24-bar rolling average volume; sell 6 hours later at
the open of the 6th bar after the signal.
"""
import numpy as np
import pandas as pd


def rule_liquidation_bounce(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    A trigger bar i has:
      (open[i] - close[i]) / open[i] >= 0.05   (drop >= 5% of open)
      volume[i] >= 2.5 * 24-bar rolling avg volume

    If triggered at bar i, signal[i+1 : i+6] = 1:
    entry at open of bar i+1, exit at open of bar i+6.
    """
    open_ = d["open"]
    close = d["close"]
    volume = d["volume"]

    # --- trigger condition ---
    drop_frac = (open_ - close) / open_
    vol_avg = volume.rolling(24, min_periods=24).mean()

    trigger = (drop_frac >= 0.05) & (volume >= 2.5 * vol_avg)

    # --- build signal array ---
    signal = np.zeros(len(d), dtype=int)
    n = len(d)

    for i in range(n):
        if not trigger.iloc[i]:
            continue
        # Signal at bar i -> buy at open of bar i+1
        # Sell at open of bar i+6 (the 6th bar after the signal)
        entry = i + 1
        exit_bar = i + 6  # index where position becomes flat
        if entry >= n:
            continue
        end = min(exit_bar, n)
        signal[entry:end] = 1

    return pd.Series(signal, index=d.index)


RULES = {"liquidation_bounce": rule_liquidation_bounce}