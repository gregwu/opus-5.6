"""Rule: soxl_rth_opening_drive

On each RTH trading day, if SOXL's first RTH hour's absolute return
exceeds the 5-day rolling average of the first RTH hour's absolute
return, enter in the direction of the first hour's move at the close
of the first RTH hour and hold through the next two RTH hours
(sell at the close of the third RTH hour).
"""
import numpy as np
import pandas as pd


def rule_soxl_rth_opening_drive(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to
    that bar.  1 = long, 0 = flat, -1 = short."""
    n = len(d)
    if n == 0:
        return pd.Series([], index=d.index, dtype=int)

    dates = d.index.date
    open_p = d["open"].values.astype(float)
    close_p = d["close"].values.astype(float)

    # --- identify each calendar day's first bar index ---
    first_bar_of_day = {}
    for i in range(n):
        cur = dates[i]
        if cur not in first_bar_of_day:
            first_bar_of_day[cur] = i

    # --- first-RTH-hour absolute return per day ---
    day_abs_ret = {}
    for date, idx in first_bar_of_day.items():
        ret = abs(close_p[idx] - open_p[idx]) / open_p[idx]
        day_abs_ret[date] = ret

    # --- 5-day rolling average of first-hour abs return ---
    sorted_dates = sorted(first_bar_of_day.keys())
    abs_ret_values = [day_abs_ret[d] for d in sorted_dates]
    abs_ret_series = pd.Series(abs_ret_values, index=sorted_dates)
    threshold = abs_ret_series.rolling(5, min_periods=5).mean()

    # --- build per-bar trigger ---
    is_trigger = np.zeros(n, dtype=bool)
    for i in range(n):
        if i == first_bar_of_day[dates[i]]:
            thr = threshold.get(dates[i])
            if not np.isnan(thr) and day_abs_ret[dates[i]] > thr:
                is_trigger[i] = True

    # --- signal: 0 before trigger, direction at trigger, hold 2 bars ---
    signal = np.zeros(n, dtype=int)
    bars_left = 0
    pos_dir = 0  # direction from trigger bar, reused during hold
    for i in range(n):
        if bars_left > 0:
            signal[i] = pos_dir  # carry trigger direction into hold
            bars_left -= 1
        elif is_trigger[i]:
            direction = 1 if close_p[i] >= open_p[i] else -1
            signal[i] = direction
            pos_dir = direction
            bars_left = 1  # hold for bars i+1 and i+2 (signal at i + i+1, after shift gives 2 bars)

    return pd.Series(signal, index=d.index)


RULES = {"soxl_rth_opening_drive": rule_soxl_rth_opening_drive}