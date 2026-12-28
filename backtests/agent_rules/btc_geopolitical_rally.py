"""Rule: btc_geopolitical_rally

Buy ETHUSDT at the open of the first 1-hour bar after any day where
Bitcoin's daily close is above its daily open AND Bitcoin's daily gain
is at least 3%, following a prior 7-day period where Bitcoin's total
decline was at least 15%; sell 48 hours later at the open of the 48th bar.

NOTE: This rule requires BTCUSDT daily price data. Without it the
trigger conditions cannot be evaluated and the signal stays flat.
"""
import numpy as np
import pandas as pd


def rule_btc_geopolitical_rally(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Requires BTCUSDT daily data.  Without a 'btc_close'/'btc_open' column
    in the DataFrame the conditions cannot be checked and the signal is
    always 0 (flat).
    """
    # --- BTC conditions require daily data that is not in this file ---
    # The idea card states: "needs new data: BTCUSDT daily price bars"
    # If those columns are absent we cannot evaluate the rule.
    btc_close = d.get("btc_close")
    btc_open = d.get("btc_open")
    if btc_close is None or btc_open is None:
        return pd.Series(np.zeros(len(d), dtype=int), index=d.index)

    # --- BTC daily conditions (per bar, using only past) ---
    btc_daily_gain = (btc_close - btc_open) / btc_open
    # BTC close above open and gain >= 3%
    daily_bullish = (btc_close > btc_open) & (btc_daily_gain >= 0.03)

    # 7-day total decline: ratio of first bar's close to last bar's close
    # over the previous 7 bars.  Decline >= 15% means price dropped 15%.
    close_series = btc_close
    # 7-day total decline: price 7 bars ago / price now >= 1/0.85 means
    # the price fell by 15% or more over the 7-bar window.
    seven_day_decline = close_series.shift(7) / close_series >= 1.0 / 0.85

    # --- trigger: daily_bullish AND seven_day_decline ---
    trigger = daily_bullish & seven_day_decline

    # --- build signal with holding counter ---
    n = len(d)
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1, hold 48 bars
            if i + 1 < n:
                bars_left = 48

    return pd.Series(signal, index=d.index)


RULES = {"btc_geopolitical_rally": rule_btc_geopolitical_rally}