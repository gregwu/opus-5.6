"""Rule: soxl_weekly_close_reversal

Buy SOXL at the open of the first RTH day after any RTH Friday where the
Friday's close is at least 5 percent below the previous RTH Friday's close;
sell at the open of the third RTH day after the signal.

Signal is written at the CLOSE of the triggering bar: the last bar of the
triggering Friday (its close is the weekly close) and the holding bars of the
two following RTH days. The backtester shifts +1 bar, so the position starts
at the open of the first RTH day after the Friday and ends at the open of the
third RTH day after the signal (the last bar of day 2 carries no signal).
Day/Friday boundaries come from the RTH timestamps only (card caveats: week
boundaries are determined by RTH timestamps); every price used is a close at
or before the bar the signal is written on. No future rows, no whole-series
statistics.
"""
import numpy as np
import pandas as pd


def rule_soxl_weekly_close_reversal(d: pd.DataFrame) -> pd.Series:
    """1 = long, 0 = flat, -1 = short, decided at the CLOSE of each bar
    using only rows up to that bar. Warm-up (no previous RTH Friday yet) is
    flat: 0. Output has no NaN."""
    n = len(d)
    out = np.zeros(n, dtype=int)
    if n == 0:
        return pd.Series(out, index=d.index)

    closes = d["close"].values.astype(float)

    # Ordered unique RTH days, with first/last bar index and day close per day.
    uniq = []
    day_first = {}
    day_last = {}
    day_close = {}
    for i in range(n):
        day = d.index[i].date()
        if day not in day_first:
            day_first[day] = i
            uniq.append(day)
        day_last[day] = i
        day_close[day] = closes[i]

    prev_friday_close = None
    for k, day in enumerate(uniq):
        if day.weekday() != 4:  # not a Friday
            continue
        if prev_friday_close is not None and day_close[day] <= 0.95 * prev_friday_close:
            # Friday close at least 5% below the previous RTH Friday's close.
            if k + 1 < len(uniq):
                # Signal at the Friday's close: last bar of the Friday.
                out[day_last[day]] = 1
                if k + 2 < len(uniq):
                    # Hold days 1 and 2; day 3 (the exit day) gets no signal
                    # on its last bar, so the position is flat at its open.
                    out[day_first[uniq[k + 1]]:day_last[uniq[k + 2]]] = 1
        prev_friday_close = day_close[day]

    return pd.Series(out, index=d.index, dtype=int)


RULES = {"soxl_weekly_close_reversal": rule_soxl_weekly_close_reversal}