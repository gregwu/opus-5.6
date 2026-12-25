"""Rule: credit_selloff_rebound

Buy at the open of the bar immediately after any daily bar in SOXL where
the bar's drop is at least 4% of its open and volume exceeds the 10-day
rolling average; sell 3 trading days later at the open.
"""
import numpy as np
import pandas as pd


def rule_credit_selloff_rebound(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    A daily bar is the last hourly RTH bar of each calendar day.
    The "drop" is (open - close) / open, i.e. the fractional decline
    from the day's open to its close.
    """
    # --- identify the last hourly bar of each calendar day ---
    dates = d.index.date
    is_last_of_day = np.zeros(len(d), dtype=bool)
    prev_date = None
    for i in range(len(d)):
        cur = dates[i]
        if prev_date is not None and prev_date != cur:
            is_last_of_day[i - 1] = True  # mark previous day's last bar
        prev_date = cur
    if len(d) > 0:
        is_last_of_day[-1] = True  # the final bar of the series

    # --- daily-bar metrics (only past data) ---
    daily_open = d.loc[is_last_of_day, "open"]
    daily_close = d.loc[is_last_of_day, "close"]

    # daily drop fraction  =  (open - close) / open
    daily_drop = (daily_open - daily_close) / daily_open

    daily_volume = d.loc[is_last_of_day, "volume"]
    # 10-day rolling average of daily volume
    vol_avg = daily_volume.rolling(10, min_periods=10).mean()

    # --- trigger: drop >= 4% AND volume > 10-day average ---
    trigger = (daily_drop >= 0.04) & (daily_volume > vol_avg)
    # Convert timestamp index to plain date objects so we can match
    trigger_dates = pd.DatetimeIndex(trigger[trigger].index).date

    # --- map date -> first hourly-bar index on that date ---
    daily_indices = {}  # date -> first hourly-bar index on that date
    prev_date = None
    for i in range(len(d)):
        cur = dates[i]
        if cur != prev_date:
            daily_indices[cur] = i
            prev_date = cur

    # --- build signal array ---
    signal = pd.Series(0, index=d.index, dtype=int)

    for day in trigger_dates:
        if day not in daily_indices:
            continue  # trigger day has no daily bar (shouldn't happen)
        if day not in daily_indices:
            continue
        # The "next bar" after the trigger day is the first bar
        # of the next calendar day.  We need to find the next date
        # after `day` in daily_indices.
        next_day = None
        for dd in sorted(daily_indices.keys()):
            if dd > day:
                next_day = dd
                break
        if next_day is None or next_day not in daily_indices:
            continue  # no bars for next day (end of data)
        entry = daily_indices[next_day]
        # hold for 3 bars starting at entry  (3 trading days)
        exit_bar = min(entry + 3, len(d))
        signal.iloc[entry:exit_bar] = 1

    return signal


RULES = {"credit_selloff_rebound": rule_credit_selloff_rebound}