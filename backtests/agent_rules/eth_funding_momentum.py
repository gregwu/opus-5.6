"""Rule: eth_funding_momentum

Buy ETHUSDT at market when the 8-hour rolling average of the Binance
ETHUSDT funding rate exceeds +0.0050%, sell at market 72 hours later;
if funding rate turns negative before 72 hours, close early at the next
bar close.
"""
import numpy as np
import pandas as pd


def rule_eth_funding_momentum(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger at bar i:
      - 8-hour rolling average of funding[i] > 0.0050% (0.000050 in decimal)
      - need at least 8 bars of history (min_periods=8)

    If triggered at bar i: enter at open of bar i+1, hold up to 72 bars.
    Early exit: if funding becomes negative during the hold, close at
    the next bar close (signal 0 at that bar index, flat from next bar open).
    """
    funding = d["funding"]
    n = len(d)

    # 8-hour rolling average of funding rate (warmup = 7 bars)
    funding_8h = funding.rolling(8, min_periods=8).mean()

    # Threshold: +0.0050% = 0.000050 in decimal
    THRESHOLD = 0.000050

    # Trigger: 8h avg funding exceeds threshold; NaN from warmup => False
    trigger = funding_8h > THRESHOLD

    # Build signal with holding loop
    signal = np.zeros(n, dtype=int)
    bars_left = 0  # how many more bars to hold a position

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            # Early exit: if funding turns negative during the hold,
            # close at the next bar close (signal[i]=1 keeps position
            # for bar i+1 open; signal[i+1]=0 means flat from i+2).
            if funding.iloc[i] < 0:
                bars_left = 1  # one more bar after this, then exit
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1, hold 72 bars
            if i + 1 < n:
                bars_left = 72

    return pd.Series(signal, index=d.index)


RULES = {"eth_funding_momentum": rule_eth_funding_momentum}