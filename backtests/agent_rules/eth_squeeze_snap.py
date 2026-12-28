"""Rule: eth_squeeze_snap

Buy ETHUSDT when its hourly close rises at least 3% above the prior bar's
close AND the Binance 8-hour rolling funding rate is below -0.01%; hold for
12 hours or until funding turns positive, whichever is first.
"""
import numpy as np
import pandas as pd


def rule_eth_squeeze_snap(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger bar i:
      (close[i] - close[i-1]) / close[i-1] >= 0.03
      funding.rolling(8, min_periods=8).mean()[i] < -0.0001

    If triggered at bar i: hold for up to 12 bars (12 hours),
    exit early if funding > 0 at any bar during the hold.
    """
    close = d["close"]
    funding = d["funding"]
    n = len(d)

    # Percent change from prior bar (needs 2+ bars; warmup -> NaN -> False)
    pct_change = close.pct_change(1)

    # 8-hour rolling average funding rate (needs 8 bars warmup)
    funding_8h = funding.rolling(8, min_periods=8).mean()

    # Trigger: both conditions (NaN from warmup makes comparison False)
    trigger = (pct_change >= 0.03) & (funding_8h < -0.0001)

    # Build signal: plain loop with holding counter
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            # During hold: if funding turned positive, exit immediately
            if funding.iloc[i] > 0:
                bars_left = 0
            else:
                signal[i] = 1
                bars_left -= 1
        elif trigger.iloc[i]:
            bars_left = 12

    return pd.Series(signal, index=d.index)


RULES = {"eth_squeeze_snap": rule_eth_squeeze_snap}