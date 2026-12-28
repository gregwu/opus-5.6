"""Rule: eth_volume_exhaustion

Sell (short) ETHUSDT when a 24-hour price move exceeds the 90th
percentile of the last 336 two-hourly 24-hour changes and the
current 4-hour rolling volume exceeds 1.5x the 48-hour average
of 4-hour volumes.  Flat 48 hours after entry.
"""
import numpy as np
import pandas as pd


def rule_eth_volume_exhaustion(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    """
    n = len(d)
    close = d['close']
    volume = d['volume']

    # 24-hour price change at each bar (up to that bar only)
    pct_change_24h = close / close.shift(24) - 1.0

    # 4-hour rolling volume at each bar
    vol_4h = volume.rolling(4, min_periods=4).sum()

    # 48-hour average of 4-hour volumes, strictly before signal bar
    avg_vol_48h = vol_4h.shift(1).rolling(48, min_periods=48).mean()

    # 90th percentile of 24h changes over last 336 hours, strictly before
    pct_90 = pct_change_24h.shift(1).rolling(336, min_periods=336).quantile(0.9)

    # Trigger: 24h change above percentile AND volume spike
    trigger = (
        (pct_change_24h > pct_90)
        & (vol_4h > 1.5 * avg_vol_48h)
        & (pct_change_24h.notna())
        & (pct_90.notna())
    ).astype(int)

    # Holding loop: when trigger fires, enter short, hold 48 bars
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = -1
            bars_left -= 1
        elif trigger.iloc[i]:
            bars_left = 48

    return pd.Series(signal, index=d.index)


RULES = {"eth_volume_exhaustion": rule_eth_volume_exhaustion}