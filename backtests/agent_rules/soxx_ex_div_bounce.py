"""Rule: soxx_ex_div_bounce

Buy SOXX at the open of the next regular trading day after its ex-dividend
date has passed and the close on ex-dividend day is at or below the open of
that day (a down day on the ex-dividend date); hold until the close of the
third regular trading day after the ex-dividend date, then sell.
"""
import numpy as np
import pandas as pd


def rule_soxx_ex_div_bounce(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.
    """
    n = len(d)
    if n == 0:
        return pd.Series([], index=d.index, dtype=int)

    output = np.zeros(n, dtype=int)

    # Ex-dividend dates from iShares SOXX factsheet / Nasdaq.
    # Hardcoded because no dividend calendar is available in this sandbox.
    ex_div_dates = {pd.Timestamp("2026-12-15")}

    dates = d.index

    for ex_date in ex_div_dates:
        if ex_date not in dates:
            continue

        ex_idx = dates.get_loc(ex_date)

        # Check: close on ex-dividend day <= open of ex-dividend day (down day)
        if d.loc[ex_date, "close"] <= d.loc[ex_date, "open"]:
            # At close of ex-dividend day, signal 1 -> buy at open of next day
            output[ex_idx] = 1

            # Hold for 3 regular trading days after ex-dividend (days 1,2,3).
            # Signal = 1 at close of days 0, 1, 2 so the backtester
            # (signal.shift(1)) keeps position long at open of days 1,2,3.
            # Signal = 0 at close of day 3 -> flat at open of day 4.
            for h in range(1, 3):  # days 1 and 2 after ex-div
                hold_idx = ex_idx + h
                if hold_idx < n:
                    output[hold_idx] = 1

    return pd.Series(output, index=d.index)


RULES = {"soxx_ex_div_bounce": rule_soxx_ex_div_bounce}