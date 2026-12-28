"""Rule: eth_funding_flip_trend

Buy ETH on an hourly bar that closes above its 24-hour simple moving average
when the 24-hour rolling funding rate turns from negative to positive (crosses
above zero), after a sustained negative funding period (funding below zero for
at least the previous 6 bars); hold for 12 hours and sell at the close of the
12th bar after entry.
"""
import math

import numpy as np
import pandas as pd


def rule_eth_funding_flip_trend(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short. The backtester shifts +1 bar so trades
    fill on the next bar. Warm-up bars are flat (0).
    """
    n = len(d)
    if n == 0:
        return pd.Series([], index=d.index, dtype=int)

    close = d["close"]
    funding = d["funding"]

    # 24-hour simple moving average of close (this bar included; causal)
    sma24 = close.rolling(24).mean()

    # 24-hour rolling funding rate
    roll24 = funding.rolling(24).mean()

    # flip: rolling funding was negative on the previous bar and is positive now
    roll24_prev = roll24.shift(1)
    flip = (roll24_prev < 0) & (roll24 > 0)

    # sustained negative period: funding below zero for the previous 6 bars
    neg = (funding < 0).astype(float).shift(1)
    sustained_neg = neg.rolling(6, min_periods=6).sum() == 6.0

    above_sma = close > sma24

    trigger = (above_sma & flip.fillna(False) & sustained_neg.fillna(False)).values

    signal = np.zeros(n, dtype=int)
    bars_remaining = 0  # signal bars left to hold after the trigger bar
    for i in range(n):
        if bars_remaining > 0:
            signal[i] = 1
            bars_remaining -= 1
        elif trigger[i]:
            # trigger at bar i (decided at close i) -> backtester buys bar i+1;
            # signal stays 1 for 12 bars total (i..i+11) so the position holds
            # 12 bars (i+1..i+12) and sells at the close of the 12th bar.
            signal[i] = 1
            bars_remaining = 11

    return pd.Series(signal, index=d.index)


RULES = {"eth_funding_flip_trend": rule_eth_funding_flip_trend}