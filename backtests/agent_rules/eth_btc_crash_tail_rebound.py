"""Rule: eth_btc_crash_tail_rebound

Buy ETHUSDT at the open of the next hourly bar when BTC's 24-hour rolling
price change exceeds -10 % (i.e. drawdown is less severe than -10 %) and
ETH's 24-hour rolling price change is worse than BTC's by more than
5 percentage points (ETH underperformed BTC on a sharp drawdown);
sell at the open 24 hours later.
"""
import numpy as np
import pandas as pd


def rule_eth_btc_crash_tail_rebound(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    At bar i:
      btc_pct  = (btc_close[i] - btc_close[i-24]) / btc_close[i-24]  if i >= 24
      eth_pct  = (close[i]   - close[i-24])   / close[i-24]   if i >= 24
      trigger  = btc_pct > -0.10  AND  (eth_pct < btc_pct - 0.05)

    If triggered at bar i: signal[i+1] through signal[i+23] = 1
    (buy at open of i+1, sell at open of i+24, 24 hours later).
    """
    close = d["close"]
    n = len(d)

    # Check if BTC price data is available; return all-flat if not
    if "btc_close" not in d.columns:
        return pd.Series(np.zeros(n, dtype=int), index=d.index)

    btc_close = d["btc_close"]

    # 24-hour rolling price change for BTC and ETH
    btc_pct = btc_close.pct_change(24)
    eth_pct = close.pct_change(24)

    # Trigger: BTC drawdown > -10% and ETH underperformed BTC by > 5pp
    trigger = (btc_pct > -0.10) & (eth_pct < btc_pct - 0.05)

    # Build signal with holding counter
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            bars_left = 23  # hold 23 bars (i+1 .. i+23), sell at open of i+24

    return pd.Series(signal, index=d.index)


RULES = {"eth_btc_crash_tail_rebound": rule_eth_btc_crash_tail_rebound}