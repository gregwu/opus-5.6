"""Rule: soxl_volume_snap

Buy SOXL at the open of the next RTH session after a prior RTH session whose
total volume falls below 40% of the 10-session rolling average of RTH daily
volume; sell at the close of the following RTH session.
"""
import numpy as np
import pandas as pd


def rule_soxl_volume_snap(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.
    1 = long, 0 = flat, -1 = short.
    Backtester shifts +1 bar so entry happens at the open of the next bar.
    """
    n = len(d)
    if n == 0:
        return pd.Series([], index=d.index, dtype=int)

    dates = d.index.date
    open_p = d["open"].values.astype(float)
    close_p = d["close"].values.astype(float)

    # --- identify each calendar day's first and last RTH bar ---
    first_bar_of_day = {}
    last_bar_of_day = {}
    for i in range(n):
        cur = dates[i]
        if cur not in first_bar_of_day:
            first_bar_of_day[cur] = i
        last_bar_of_day[cur] = i

    # --- daily volume: sum of hourly volumes within each RTH day ---
    daily_volume = {}
    for date, f_idx in first_bar_of_day.items():
        l_idx = last_bar_of_day[date]
        daily_volume[date] = d["volume"].iloc[f_idx:l_idx + 1].sum()

    # --- 10-session rolling average of daily volume ---
    sorted_dates = sorted(first_bar_of_day.keys())
    vol_values = [daily_volume[dt] for dt in sorted_dates]
    vol_series = pd.Series(vol_values, index=sorted_dates)
    roll_avg = vol_series.rolling(10, min_periods=10).mean()

    # --- trigger days: volume < 40% of 10-session rolling average ---
    trigger_set = set()
    for dt in sorted_dates:
        avg = roll_avg.get(dt)
        if not np.isnan(avg) and daily_volume[dt] < 0.4 * avg:
            trigger_set.add(dt)

    # --- signal dates: trigger day itself (decision at close) + next RTH session ---
    date_idx = {dt: i for i, dt in enumerate(sorted_dates)}
    signal_dates = set()
    for dt in trigger_set:
        signal_dates.add(dt)                       # trigger day
        nxt = date_idx[dt] + 1
        if nxt < len(sorted_dates):
            signal_dates.add(sorted_dates[nxt])    # next RTH session

    # --- expand per-date signal to per-bar signal ---
    output = np.zeros(n, dtype=int)
    for date, f_idx in first_bar_of_day.items():
        l_idx = last_bar_of_day[date]
        if date in signal_dates:
            output[f_idx:l_idx + 1] = 1

    return pd.Series(output, index=d.index)


RULES = {"soxl_volume_snap": rule_soxl_volume_snap}