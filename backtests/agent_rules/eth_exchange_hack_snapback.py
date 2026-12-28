"""Rule: eth_exchange_hack_snapback

After a publicly reported hack of a major crypto exchange (loss exceeding
$50 million in USDC or cbBTC), if the affected exchange confirms within
48 hours that customer funds are safe and will cover all losses, buy
ETHUSDT at the open of the next hourly bar after the confirmation; sell
at the open 72 hours later.

This rule expects hack-event annotations in the DataFrame (column
'hack_confirm_time' marking bars where the exchange confirmed funds
are safe within 48 hours of the hack).  Without that column the signal
is always flat -- the desk data has no hack-event file yet (per scout
caveat).
"""
import numpy as np
import pandas as pd


def rule_eth_exchange_hack_snapback(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    A trigger bar i has:
      'hack_confirm_time' column is non-NaN at row i  (exchange confirmed
      within 48 hours that funds are safe)

    If triggered at bar i: enter at open of i+1, hold 72 bars.
    """
    n = len(d)
    signal = np.zeros(n, dtype=int)

    # If no hack_confirm_time column exists (no event data yet), stay flat.
    if "hack_confirm_time" not in d.columns:
        return pd.Series(signal, index=d.index)

    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif pd.notna(d["hack_confirm_time"].iloc[i]):
            # Confirmation bar i -> enter at open of i+1, hold 72 hours.
            if i + 1 < n:
                bars_left = 72

    return pd.Series(signal, index=d.index)


RULES = {"eth_exchange_hack_snapback": rule_eth_exchange_hack_snapback}