"""Rule: soxl_ai_selloff_bounce

Buy SOXL at the open of the first regular trading day after any day where
SOXL's close is at least 5% below its 10-day simple moving average;
hold for 3 trading days and sell at the open.
"""
import numpy as np
import pandas as pd


def rule_soxl_ai_selloff_bounce(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.
    """
    n = len(d)
    if n == 0:
        return pd.Series([], index=d.index, dtype=int)

    dates = d.index.date

    # --- identify the last hourly bar of each calendar day ---
    is_last_of_day = np.zeros(n, dtype=bool)
    prev_date = None
    for i in range(n):
        cur = dates[i]
        if prev_date is not None and prev_date != cur:
            is_last_of_day[i - 1] = True
        prev_date = cur
    if n > 0:
        is_last_of_day[-1] = True

    # --- map each date -> first hourly-bar index on that date ---
    first_bar_of_day = {}
    prev_date = None
    for i in range(n):
        cur = dates[i]
        if cur != prev_date:
            first_bar_of_day[cur] = i
            prev_date = cur
    sorted_dates = sorted(first_bar_of_day.keys())

    # bars per trading day (constant for regular trading hours)
    if len(sorted_dates) >= 2:
        bars_per_day = first_bar_of_day[sorted_dates[1]] - first_bar_of_day[sorted_dates[0]]
    else:
        bars_per_day = 13  # fallback: not enough data to determine

    # --- daily close (last hourly bar of each day) ---
    daily_close = d.loc[is_last_of_day, "close"]

    # 10-day simple moving average of daily close
    sma_10 = daily_close.rolling(10, min_periods=10).mean()

    # trigger: close is at least 5% below 10-day SMA
    trigger = daily_close <= 0.95 * sma_10
    trigger_dates = set()
    for ts in trigger[trigger].index:
        trigger_dates.add(ts.date())
    trigger_dates_frozen = frozenset(trigger_dates)

    # --- build signal with holding counter ---
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif is_last_of_day[i] and dates[i] in trigger_dates_frozen:
            # Trigger on this day: enter at open of next trading day,
            # hold for 3 trading days (sell at open of day 4)
            cur_date = dates[i]
            try:
                date_idx = sorted_dates.index(cur_date)
            except ValueError:
                continue
            if date_idx + 1 < len(sorted_dates):
                bars_left = bars_per_day * 3

    return pd.Series(signal, index=d.index)


RULES = {"soxl_ai_selloff_bounce": rule_soxl_ai_selloff_bounce}