"""Rule: eth_geo_rally_follow

Buy ETHUSDT at the open of the next hourly bar when ETH's 24-hour price
change is positive AND BTC's 24-hour rolling price change exceeds +2 %;
sell at the open 72 hours later.  If BTC data is not present in the
DataFrame the rule cannot fire and returns all-zeros.
"""
import numpy as np
import pandas as pd


def rule_eth_geo_rally_follow(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    At bar i:
      eth_pct = (close[i] - close[i-24]) / close[i-24]  if i >= 24
      btc_pct = (btc_close[i] - btc_close[i-24]) / btc_close[i-24]  if i >= 24
      trigger = eth_pct > 0  AND  btc_pct > 0.02

    If triggered at bar i: signal[i+1] through signal[i+71] = 1
    (buy at open of i+1, sell at open of i+72, 72 hours later).
    """
    close = d["close"]
    n = len(d)

    # Check if BTC price data is available; return all-flat if not
    if "btc_close" not in d.columns:
        return pd.Series(np.zeros(n, dtype=int), index=d.index)

    btc_close = d["btc_close"]

    # 24-hour rolling price change for ETH and BTC
    eth_pct = close.pct_change(24)
    btc_pct = btc_close.pct_change(24)

    # Trigger: ETH rallied (>0%) AND BTC rallied > 2%
    trigger = (eth_pct > 0) & (btc_pct > 0.02)

    # Build signal with holding counter
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            bars_left = 71  # hold 71 bars (i+1..i+71), sell at open of i+72

    return pd.Series(signal, index=d.index)


RULES = {"eth_geo_rally_follow": rule_eth_geo_rally_follow}