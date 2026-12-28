"""Rule: eth_whale_stake_supply_shock

Buy ETHUSDT when a 24-hour volume spike (above 200% of the 72-hour average)
coincides with a positive 24-hour price change, and hold for 7 bars.
"""
import numpy as np
import pandas as pd


def rule_eth_whale_stake_supply_shock(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger at bar i (both conditions must hold with at least 72 bars history):
      - 24-hour rolling average volume > 200% of 72-hour rolling average volume
      - 24-hour price change is positive (close[i] / close[i-24] > 1)

    If triggered at bar i: enter at open of bar i+1, hold 7 bars (sell at
    the close of bar i+7).
    """
    close = d["close"]
    volume = d["volume"]
    n = len(d)

    # 24-hour rolling average volume (warmup = 23 bars)
    vol_24h = volume.rolling(24, min_periods=24).mean()

    # 72-hour rolling average volume (warmup = 71 bars; dominates 24h)
    vol_72h = volume.rolling(72, min_periods=72).mean()

    # 24-hour price change: positive means price went up over the last 24 hours
    price_24h = (close - close.shift(24)) / close.shift(24)

    # Trigger: 24h vol > 200% of 72h vol AND positive 24h price change
    # NaN from warmup makes the comparison False automatically
    trigger = (vol_24h > 2.0 * vol_72h) & (price_24h > 0)

    # Build signal with holding loop
    signal = np.zeros(n, dtype=int)
    bars_left = 0  # how many more bars to hold a position

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1, hold 7 bars
            if i + 1 < n:
                bars_left = 7

    return pd.Series(signal, index=d.index)


RULES = {"eth_whale_stake_supply_shock": rule_eth_whale_stake_supply_shock}