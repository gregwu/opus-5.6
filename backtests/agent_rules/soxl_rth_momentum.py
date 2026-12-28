"""Rule: soxl_rth_momentum

Buy SOXL at the close of the first regular-hours RTH bar after the prior
regular-hours RTH session closed with the SOXL closing price at or above
its 20-bar simple moving average on the 1-hour RTH chart, holding until the
close of the third subsequent regular-hours RTH bar, then sell at market.
"""
import numpy as np
import pandas as pd


def rule_soxl_rth_momentum(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.
    """
    n = len(d)
    if n == 0:
        return pd.Series([], index=d.index, dtype=int)

    dates = d.index.date
    close_price = d["close"]

    # 20-bar SMA on close, using only past rows (min_periods=20 for warm-up)
    sma20 = close_price.rolling(20, min_periods=20).mean()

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

    # --- bars per trading day (7 for RTH hourly) ---
    bars_per_day = 7

    # --- trigger: last bar of each day, close >= 20-bar SMA at that bar ---
    # Signal 1 on the trigger bar; backtester shifts +1 for entry next bar.
    trigger = np.zeros(n, dtype=int)
    for i in range(n):
        if is_last_of_day[i] and pd.notna(sma20.iloc[i]):
            if close_price.iloc[i] >= sma20.iloc[i]:
                trigger[i] = 1

    # --- holding period: 3 full trading days after trigger day ---
    output = np.zeros(n, dtype=int)
    bars_left = 0
    for i in range(n):
        if bars_left > 0:
            output[i] = 1
            bars_left -= 1
        elif trigger[i] == 1:
            bars_left = bars_per_day * 3

    return pd.Series(output, index=d.index)


RULES = {"soxl_rth_momentum": rule_soxl_rth_momentum}