"""Rule: soxl_relative_snap

When SOXL's daily return underperforms SOXX's daily return by more than
2% on the same day, buy at the open of the next trading day and sell at
the open two days later.
"""
import numpy as np
import pandas as pd


def rule_soxl_relative_snap(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts +1 bar so trades fill on the next bar's open.
    """
    n = len(d)
    if n == 0:
        return pd.Series([], index=d.index, dtype=int)

    # daily returns (close-to-close), computed row by row so far
    soxl_ret = d["close"].pct_change().fillna(0).values
    soxx_ret = d["soxx"].pct_change().fillna(0).values

    # trigger: SOXL underperforms SOXX by more than 2% in a single day
    trigger = soxl_ret - soxx_ret < -0.02

    # signal: 1 at trigger bar and the next bar (2 bars of position after shift)
    signal = np.zeros(n, dtype=int)
    bars_remaining = 0  # remaining bars to hold after this bar

    for i in range(n):
        if bars_remaining > 0:
            signal[i] = 1
            bars_remaining -= 1
        elif trigger[i]:
            # trigger at bar i -> enter at bar i+1, hold 2 bars (i+1, i+2)
            signal[i] = 1
            bars_remaining = 1  # carry into i+1

    return pd.Series(signal, index=d.index)


RULES = {"soxl_relative_snap": rule_soxl_relative_snap}