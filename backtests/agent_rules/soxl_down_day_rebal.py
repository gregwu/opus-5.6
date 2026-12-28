"""Rule: soxl_down_day_rebal

Buy SOXL at the RTH open after a prior RTH session where SOXL's close is below
its open (a down session); sell at the next RTH open.
"""
import numpy as np
import pandas as pd


def rule_soxl_down_day_rebal(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to
    that bar.  1 = long, 0 = flat, -1 = short.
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

    # --- daily net return per RTH day: close of last bar - open of first bar ---
    down_days = set()
    for date, f_idx in first_bar_of_day.items():
        l_idx = last_bar_of_day[date]
        if close_p[l_idx] < open_p[f_idx]:
            down_days.add(date)

    # --- sorted unique dates, map date -> index ---
    sorted_dates = sorted(first_bar_of_day.keys())
    date_idx = {dt: i for i, dt in enumerate(sorted_dates)}

    # --- signal: enter on first bar of the day after a down session ---
    #     hold through that day, sell (flat) at the next day's open
    output = np.zeros(n, dtype=int)
    for dt in down_days:
        nxt = date_idx[dt] + 1
        if nxt < len(sorted_dates):
            entry_date = sorted_dates[nxt]
            f_idx = first_bar_of_day[entry_date]
            l_idx = last_bar_of_day[entry_date]
            output[f_idx: l_idx + 1] = 1

    return pd.Series(output, index=d.index)


RULES = {"soxl_down_day_rebal": rule_soxl_down_day_rebal}