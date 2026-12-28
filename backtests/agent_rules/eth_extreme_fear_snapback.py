"""Rule: eth_extreme_fear_snapback

Buy ETHUSDT at market on the hourly bar that closes when the Crypto Fear &
Greed Index is at or below 20 and the ETH funding rate (8h, Binance) is
negative; sell at market 48 hours later.

FGI column must be joined externally (e.g. from alternative.me).
"""
import numpy as np
import pandas as pd


def rule_eth_extreme_fear_snapback(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger bar i requires:
      - Fear & Greed Index <= 20  (column 'fgi', joined externally)
      - funding rate < 0

    If triggered at bar i: enter at open of bar i+1, hold 48 bars.
    """
    funding = d["funding"]
    n = len(d)

    # FGI column must be joined externally; if absent the condition is never met
    fgi_ok = pd.Series(False, index=d.index)
    if "fgi" in d.columns:
        fgi_ok = d["fgi"] <= 20

    # Both conditions must hold at the close of each bar
    trigger = fgi_ok & (funding < 0)

    # --- plain loop: hold counter per position ---
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1 (open), hold 48 bars
            if i + 1 < n:
                bars_left = 48

    return pd.Series(signal, index=d.index)


RULES = {"eth_extreme_fear_snapback": rule_eth_extreme_fear_snapback}