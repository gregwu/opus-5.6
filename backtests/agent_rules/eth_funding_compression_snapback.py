"""Rule: eth_funding_compression_snapback

Buy ETHUSDT on the hourly bar at or after 00:00 UTC when the 24-hour rolling
average funding rate is below the 90-day rolling average funding rate and the
24-hour price change from the previous bar is negative; hold for 48 hours then sell.
"""
import numpy as np
import pandas as pd


def rule_eth_funding_compression_snapback(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger bar i requires:
      - timestamp is at 00:00 UTC
      - 24h rolling avg funding[i] < 90d rolling avg funding[i]
      - 24-hour price change ending at bar i-1 is negative

    If triggered at bar i: enter at open of bar i+1, hold 48 bars.
    """
    funding = d["funding"]
    close = d["close"]
    n = len(d)

    # 24-hour rolling average funding rate (needs 24 bars warmup)
    funding_24h = funding.rolling(24, min_periods=24).mean()

    # 90-day rolling average funding rate: 90 days * 24 hours = 2160 bars
    funding_90d = funding.rolling(2160, min_periods=2160).mean()

    # 24-hour price change: diff(24) at bar j = close[j] - close[j-24]
    # We need the change ending at bar i-1: shift(1) the diff result back by 1
    # Before enough history, this is NaN -> comparison fails safely (treated as False)
    price_change_neg = (close.diff(24) < 0).shift(1)

    # Must be at or after 00:00 UTC (hourly bars at midnight)
    is_midnight = (d.index.hour == 0) & (d.index.minute == 0)

    # Trigger: all three conditions must hold (NaN from warmup makes comparison False)
    trigger = (funding_24h < funding_90d) & price_change_neg & is_midnight

    # Build signal: plain loop holding counter per position
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1 (open), hold 48 bars
            if i + 1 < n:
                bars_left = 48

    return pd.Series(signal, index=d.index)


RULES = {"eth_funding_compression_snapback": rule_eth_funding_compression_snapback}