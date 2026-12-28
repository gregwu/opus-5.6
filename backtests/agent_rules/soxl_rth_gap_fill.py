"""Rule: soxl_rth_gap_fill

Buy SOXL at the RTH open when it opens higher than its previous close by
more than 0.5% of the previous close price; sell at the close of the last
RTH hour.  When it opens lower by more than 0.5%, sell short and cover at
the close of the last RTH hour.
"""
import numpy as np
import pandas as pd


def rule_soxl_rth_gap_fill(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts +1 bar so trades fill on the next bar's open.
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

    # --- sorted unique dates, map date -> index ---
    sorted_dates = sorted(first_bar_of_day.keys())
    date_idx = {dt: i for i, dt in enumerate(sorted_dates)}

    # --- gap threshold: 0.5% of previous close ---
    THRESHOLD = 0.005

    # --- trigger: first RTH bar of each day ---
    output = np.zeros(n, dtype=int)
    for dt in sorted_dates:
        f_idx = first_bar_of_day[dt]
        l_idx = last_bar_of_day[dt]

        # Need the previous calendar day's close
        prev_date_idx = date_idx[dt] - 1
        if prev_date_idx < 0:
            continue  # no prior day, warm-up

        prev_date = sorted_dates[prev_date_idx]
        prev_close = close_p[last_bar_of_day[prev_date]]

        if prev_close == 0:
            continue

        gap_pct = (open_p[f_idx] - prev_close) / prev_close

        if gap_pct > THRESHOLD:
            # gap up: go long, hold through the day
            output[f_idx: l_idx + 1] = 1
        elif gap_pct < -THRESHOLD:
            # gap down: go short, hold through the day
            output[f_idx: l_idx + 1] = -1

    return pd.Series(output, index=d.index)


RULES = {"soxl_rth_gap_fill": rule_soxl_rth_gap_fill}