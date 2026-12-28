"""Rule: eth_funding_snapback

Buy ETHUSDT when the 8-hour funding rate turns negative.
Enter on the next bar after the trigger, hold 24 hours.
"""
import numpy as np
import pandas as pd


def rule_eth_funding_snapback(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.

    Trigger: at the end of each 8-hour funding period, if the funding rate is
    negative (short traders pay long traders), enter long on the next bar and
    hold for 24 bars regardless of price.
    """
    funding = d["funding"]
    n = len(d)

    # Period end bars: indices 7, 15, 23, ... (every 8 hours)
    is_period_end = np.arange(n) % 8 == 7

    # Trigger: funding is negative at period end
    trigger = is_period_end & (funding < 0)

    # Build signal with plain loop
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i] and i + 1 < n:
            # Trigger detected at period end; enter at next bar, hold 24 bars
            bars_left = 24

    return pd.Series(signal, index=d.index)


RULES = {"eth_funding_snapback": rule_eth_funding_snapback}