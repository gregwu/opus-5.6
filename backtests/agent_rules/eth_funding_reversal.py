"""Rule: eth_funding_reversal

Buy ETHUSDT on the first hourly bar after an 8-hour funding period where
the funding rate is more negative than the trailing 72-hour average;
sell after 12 hours.
"""
import numpy as np
import pandas as pd


def rule_eth_funding_reversal(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.

    Trigger at the end of each 8-hour funding period:
      funding rate < trailing 72-hour rolling average of funding.
    If triggered, enter on the first bar after that period (i+1)
    and hold for 12 bars.
    """
    funding = d["funding"]
    n = len(d)

    # 72-hour rolling average of funding (needs 72 bars of history)
    funding_72h = funding.rolling(72, min_periods=72).mean()

    # Last bar of each 8-hour funding period: indices 7, 15, 23, ...
    is_period_end = np.arange(n) % 8 == 7

    # Trigger: funding is more negative (lower) than 72h average at period end
    trigger = is_period_end & (funding < funding_72h)

    # Build signal with plain loop
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i] and i + 1 < n:
            # Trigger detected; enter at bar i+1 (first after period), hold 12 bars
            bars_left = 12

    return pd.Series(signal, index=d.index)


RULES = {"eth_funding_reversal": rule_eth_funding_reversal}