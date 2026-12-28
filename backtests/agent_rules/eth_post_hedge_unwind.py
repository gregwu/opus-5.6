"""Rule: eth_post_hedge_unwind

After any ETH hourly bar whose absolute price range (high minus low divided by open)
exceeds 5 percent, buy at the close of that bar and sell at the close 24 hours later.
"""
import numpy as np
import pandas as pd


def rule_eth_post_hedge_unwind(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger bar i:
      abs(high[i] - low[i]) / open[i] > 0.05

    If triggered at bar i: enter at open of i+1, hold 24 bars (sell at close of i+24).
    """
    open_ = d["open"]
    high = d["high"]
    low = d["low"]

    # --- 5% absolute range condition (past-only, vectorised) ---
    range_pct = (high - low) / open_
    trigger = range_pct > 0.05

    # --- build signal with holding counter ---
    signal = np.zeros(len(d), dtype=int)
    n = len(d)

    bars_left = 0
    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1 (open), hold 24 bars
            if i + 1 < n:
                bars_left = 24

    return pd.Series(signal, index=d.index)


RULES = {"eth_post_hedge_unwind": rule_eth_post_hedge_unwind}