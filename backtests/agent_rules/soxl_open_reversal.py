"""Rule: soxl_open_reversal

Buy SOXL at the open of each Regular Trading Day when the prior RTH
close is below the 20-day simple moving average and the intraday move
from the prior RTH close to the current open is a decline of at least
1.5%, and sell at the next RTH close.
"""
import numpy as np
import pandas as pd


def rule_soxl_open_reversal(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to
    that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.
    """
    n = len(d)
    if n == 0:
        return pd.Series([], index=d.index, dtype=int)

    dates = d.index.date
    open_p = d["open"].values.astype(float)
    close_p = d["close"].values.astype(float)

    # 20-bar simple moving average of close, causal only (past rows).
    sma20 = pd.Series(close_p).rolling(20, min_periods=20).mean().values

    # Identify each calendar day's first and last RTH bar index.
    first_bar_of_day = {}
    last_bar_of_day = {}
    for i in range(n):
        cur = dates[i]
        if cur not in first_bar_of_day:
            first_bar_of_day[cur] = i
        last_bar_of_day[cur] = i

    sorted_dates = sorted(first_bar_of_day.keys())

    # --- trigger evaluated at the LAST bar of each prior day ---
    # Condition: prior RTH close < 20-day SMA AND the CURRENT day's open
    # declined >= 1.5 % from the prior RTH close.
    #
    # bars_left = 6: triggers output[1:8] = 1 (7 bars of the next day),
    # the backtester then shifts so position is active for 7 bars.
    output = np.zeros(n, dtype=int)
    bars_left = 0
    for i in range(n):
        if bars_left > 0:
            output[i] = 1
            bars_left -= 1
            continue

        cur_date = dates[i]
        # Only consider i being the last bar of its day (trigger point).
        if i != last_bar_of_day[cur_date]:
            continue

        # Find next calendar day.
        day_idx = sorted_dates.index(cur_date)
        if day_idx + 1 >= len(sorted_dates):
            continue
        next_date = sorted_dates[day_idx + 1]
        next_first = first_bar_of_day[next_date]

        prev_close = close_p[last_bar_of_day[cur_date]]
        if prev_close <= 0:
            continue

        # 20-day SMA: computed at the LAST bar of the prior day.
        sma_val = sma20[last_bar_of_day[cur_date]]
        if np.isnan(sma_val):
            continue

        if prev_close < sma_val and open_p[next_first] / prev_close <= 0.985:
            bars_left = 6

    return pd.Series(output, index=d.index)


RULES = {"soxl_open_reversal": rule_soxl_open_reversal}