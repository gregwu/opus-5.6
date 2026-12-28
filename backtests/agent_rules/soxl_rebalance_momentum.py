"""Rule: soxl_rebalance_momentum

Buy SOXL on the next regular trading session open when the prior
session's RTH close was up more than 3% versus the prior session's
RTH open; sell at the next RTH close.
"""
import numpy as np
import pandas as pd


def rule_soxl_rebalance_momentum(d: pd.DataFrame) -> pd.Series:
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

    # --- bars per trading day (7 for RTH hourly) ---
    bars_per_day = 7

    # --- daily open (first hourly bar) and daily close (last hourly bar) ---
    daily_open = {}
    daily_close = {}
    for date_str, bar_idx in first_bar_of_day.items():
        daily_open[date_str] = d.iloc[bar_idx]["open"]

    last_bar_of_day = {}
    for i in range(n):
        last_bar_of_day[dates[i]] = i
    for date_str, last_idx in last_bar_of_day.items():
        daily_close[date_str] = d.iloc[last_idx]["close"]

    # sorted trading dates in order of first appearance
    sorted_dates = sorted(first_bar_of_day.keys())

    # --- find trigger dates: prior session open->close > 3% ---
    trigger_dates = set()
    for i in range(len(sorted_dates)):
        date = sorted_dates[i]
        if date not in daily_open or date not in daily_close:
            continue
        open_price = daily_open[date]
        close_price = daily_close[date]
        if open_price == 0:
            continue
        pct = (close_price - open_price) / open_price
        if pct > 0.03:
            trigger_dates.add(date)

    # --- build signal:
    #     trigger day last bar: signal=1 (so pos=1 at next day open via shift)
    #     next day (1 holding day): signal=1 for all bars
    #     after that: signal=0
    # ---
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif is_last_of_day[i] and dates[i] in trigger_dates:
            # Trigger on this day: signal=1 at this bar so that
            # pos = signal.shift(1) gives pos=1 at next day's first bar.
            # bars_left = bars_per_day - 1 leaves bars_per_day-1=6
            # bars for subsequent days (all of day N+1).
            signal[i] = 1
            bars_left = bars_per_day - 1

    return pd.Series(signal, index=d.index)


RULES = {"soxl_rebalance_momentum": rule_soxl_rebalance_momentum}