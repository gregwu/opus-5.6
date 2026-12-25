"""Rule: funding_reset_bounce

Buy at the open of the first 1-hour bar after ETHUSDT's funding rate has been
negative for 12 consecutive hours, with the bar's close above its 15-bar simple
moving average; sell 12 hours later at the open.
"""
import numpy as np
import pandas as pd


def rule_funding_reset_bounce(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.
    """
    funding = d["funding"]
    close = d["close"]
    sma15 = close.rolling(15, min_periods=15).mean()

    n = len(d)
    signal = np.zeros(n, dtype=int)

    consecutive = 0
    hold_until = -1  # bar index where any current position is expected to exit

    for i in range(n):
        if funding.iloc[i] < 0:
            consecutive += 1
        else:
            consecutive = 0

        # Trigger exactly when the 12th consecutive negative bar occurs
        # and the close is above the 15-bar SMA (sma15 is NaN before 15 bars,
        # so the comparison fails safely until enough history exists).
        if consecutive == 12 and not np.isnan(sma15.iloc[i]) and close.iloc[i] > sma15.iloc[i]:
            # Signal at bar i means buy at the open of bar i+1.
            # Hold for 12 bars (i+1 through i+12), exit at open of i+13.
            entry = i + 1
            end = min(entry + 12, n)
            if entry < n:
                signal[entry:end] = 1

    return pd.Series(signal, index=d.index)


RULES = {"funding_reset_bounce": rule_funding_reset_bounce}