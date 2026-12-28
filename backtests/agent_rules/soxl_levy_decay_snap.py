"""Rule: soxl_levy_decay_snap

Buy SOXL at the open of the next RTH session when the prior RTH session's
absolute return exceeds 2% (a volatile day) AND the close of the last RTH
hour is below the open of the first RTH hour (negative daily return despite
the large absolute move); sell at the open of the next RTH session.
"""
import numpy as np
import pandas as pd


def rule_soxl_levy_decay_snap(d: pd.DataFrame) -> pd.Series:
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

    # --- daily net return and absolute return per RTH day ---
    day_abs_ret = {}
    day_net_ret = {}
    for date, f_idx in first_bar_of_day.items():
        l_idx = last_bar_of_day[date]
        net = (close_p[l_idx] - open_p[f_idx]) / open_p[f_idx]
        day_net_ret[date] = net
        day_abs_ret[date] = abs(net)

    # --- trigger days: absolute return > 2% AND net return < 0 ---
    trigger_set = set()
    for date in day_abs_ret:
        if day_abs_ret[date] > 0.02 and day_net_ret[date] < 0:
            trigger_set.add(date)

    # --- sorted unique dates, map date -> index in that list ---
    sorted_dates = sorted(first_bar_of_day.keys())
    date_idx = {dt: i for i, dt in enumerate(sorted_dates)}

    # --- dates that should carry signal=1 ---
    #   last bar of trigger day  (decision made at close)
    #   all bars of next day      (holding the position through the session)
    signal_dates = set()
    for dt in trigger_set:
        signal_dates.add(dt)                       # trigger day itself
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


RULES = {"soxl_levy_decay_snap": rule_soxl_levy_decay_snap}