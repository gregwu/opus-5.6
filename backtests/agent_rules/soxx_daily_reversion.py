"""Rule: soxx_daily_reversion

When SOXX's daily return deviates by more than 1.5 times the 20-day rolling
standard deviation from the 20-day rolling mean daily return, trade in the
opposite direction the next day and hold for one day.
"""
import numpy as np
import pandas as pd


def rule_soxx_daily_reversion(d):
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.
    """
    # Daily returns of SOXX from the 'soxx' column
    soxx = d["soxx"]
    daily_ret = soxx.pct_change()

    # 20-day rolling mean and std of daily returns (only past rows)
    roll_mean = daily_ret.rolling(20, min_periods=20).mean()
    roll_std = daily_ret.rolling(20, min_periods=20).std()

    # Thresholds: mean +/- 1.5 * std
    upper = roll_mean + 1.5 * roll_std
    lower = roll_mean - 1.5 * roll_std

    # Warm-up bars default to 0 (no signal)
    signal = pd.Series(0, index=d.index, dtype=int)

    # Unusually positive return -> short next day (signal -1)
    signal[daily_ret > upper] = -1
    # Unusually negative return -> long next day (signal 1)
    signal[daily_ret < lower] = 1

    return signal


RULES = {"soxx_daily_reversion": rule_soxx_daily_reversion}