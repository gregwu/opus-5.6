"""Rule: eth_funding_squeeze

Buy ETHUSDT at the open of the next hour when the 24-hour rolling average
funding rate falls more than one standard deviation below its 30-day rolling
median 24-hour average; sell at the open 24 hours later.
"""
import numpy as np
import pandas as pd


def rule_eth_funding_squeeze(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger bar i requires:
      - 24-hour rolling avg funding[i] < 30-day rolling median(24h avg)[i]
        minus 30-day rolling std(24h avg)[i]
      (30 days * 24 hours = 720 bars)

    If triggered at bar i: enter at open of bar i+1, hold 24 bars.
    """
    funding = d["funding"]
    n = len(d)

    # 24-hour rolling average funding rate (needs 24 bars warmup)
    funding_24h = funding.rolling(24, min_periods=24).mean()

    # 30-day rolling stats of the 24h avg: 30*24 = 720 bars
    window = 720
    funding_24h_median = funding_24h.rolling(window, min_periods=window).median()
    funding_24h_std = funding_24h.rolling(window, min_periods=window).std()

    # Trigger: 24h avg more than 1 std below 30-day median
    # NaN before warmup -> comparison fails safely (treated as False)
    threshold = funding_24h_median - funding_24h_std
    trigger = funding_24h < threshold

    # --- plain loop: hold counter per position ---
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


RULES = {"eth_funding_squeeze": rule_eth_funding_squeeze}