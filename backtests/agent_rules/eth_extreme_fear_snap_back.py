"""Rule: eth_extreme_fear_snap_back

Buy ETHUSDT on the hourly bar that CLOSES below its 200-hour simple moving
average when the CoinGlass Fear & Greed index for ETH is <= 20 (Extreme
Fear); sell exactly 48 hours later.

No Fear & Greed series exists in the sandbox data; the rule reads column
'fgi' if joined externally, and stays flat (0) when it is absent. The
200h SMA warms up over 200 bars (flat before that).
"""
import numpy as np
import pandas as pd


def rule_eth_extreme_fear_snap_back(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester trades the signal on the next bar.

    Trigger at bar i (close of bar i):
      - close[i] < 200-bar SMA of close (min 200 bars of history), and
      - Fear & Greed index <= 20 (column 'fgi', joined externally).

    On trigger: signal 1 from bar i through bar i+48 -> entry fills at the
    open of bar i+1 and exits 48 hours later (open of bar i+49).
    """
    close = d["close"]
    n = len(d)

    # 200-hour simple moving average, past-only (rolling, no peeking).
    sma200 = close.rolling(200, min_periods=200).mean()

    # Extreme Fear reading; if the fgi column is absent the trigger never fires.
    fgi_ok = pd.Series(False, index=d.index)
    if "fgi" in d.columns:
        fgi_ok = d["fgi"] <= 20

    below_ma = close < sma200  # NaN where warm-up is short -> False

    trigger = (below_ma & fgi_ok).fillna(False)

    # --- plain loop: holding counter per position ---
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Enter at open of bar i+1, hold exactly 48 hours:
            # signal 1 on bars i..i+48 -> exit fills at open of bar i+49.
            if i + 1 < n:
                signal[i] = 1
                bars_left = 48

    return pd.Series(signal, index=d.index)


RULES = {"eth_extreme_fear_snap_back": rule_eth_extreme_fear_snap_back}