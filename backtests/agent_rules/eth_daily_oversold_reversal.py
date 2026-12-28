"""Rule: eth_daily_oversold_reversal

Buy ETHUSDT on the hourly bar following any UTC day where the price drop
exceeds 4%, and close after 48 hours.
"""
import numpy as np
import pandas as pd


def rule_eth_daily_oversold_reversal(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat.
    Entry at the open of the first hourly bar of the new day after any UTC
    day whose close-to-open daily drop exceeds 4 %.  Hold for 48 bars
    (48 hours) then exit.

    Warm-up bars (insufficient history) are flat (0).  The output has no NaN.
    """
    open_ = d["open"]
    close_ = d["close"]
    n = len(d)

    # Daily open / close per bar (broadcast: same value for all bars of a day)
    dates = d.index.date
    daily_open = open_.groupby(dates).transform("first")
    daily_close = close_.groupby(dates).transform("last")
    daily_drop = (daily_open - daily_close) / daily_open

    # Oversold flag per day (> 4 % drop from open to close)
    oversold = daily_drop > 0.04

    # Map each date to its oversold status
    date_to_oversold = {}
    for i in range(n):
        date_to_oversold[dates[i]] = oversold.iloc[i]

    # Build signal: plain loop
    signal = np.zeros(n, dtype=int)
    for i in range(n):
        if i == 0:
            continue
        if dates[i] != dates[i - 1]:
            # First bar of a new UTC day -> check previous day
            prev_date = dates[i - 1]
            if date_to_oversold.get(prev_date, False):
                entry = i
                end = min(entry + 48, n)
                signal[entry:end] = 1

    return pd.Series(signal, index=d.index)


RULES = {"eth_daily_oversold_reversal": rule_eth_daily_oversold_reversal}