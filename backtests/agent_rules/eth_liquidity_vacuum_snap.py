"""Rule: eth_liquidity_vacuum_snap

Buy ETHUSDT at the open of the next bar after a trigger bar where:
  - 24-hour rolling average volume > 150% of 48-hour rolling average volume,
  - 24-hour price change is positive (close > close 24 bars ago);
sell at the open 48 hours later.
"""
import numpy as np
import pandas as pd


def rule_eth_liquidity_vacuum_snap(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.
    """
    close_price = d["close"]
    volume = d["volume"]
    n = len(d)

    # 48-hour rolling average volume (needs 48 bars warmup)
    vol_avg48 = volume.rolling(48, min_periods=48).mean()

    # 24-hour rolling average volume (needs 24 bars warmup)
    vol_avg24 = volume.rolling(24, min_periods=24).mean()

    # 24-hour price change: close above close from 24 bars ago
    price_up_24h = close_price > close_price.shift(24)

    # Trigger: volume vacuum AND price rising over 24h
    trigger = (vol_avg24 > 1.5 * vol_avg48) & price_up_24h

    # Build signal with plain holding counter
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i] and i + 1 < n:
            # Trigger at bar i -> enter at bar i+1 open, hold 48 bars
            bars_left = 48

    return pd.Series(signal, index=d.index)


RULES = {"eth_liquidity_vacuum_snap": rule_eth_liquidity_vacuum_snap}