"""Rule: bitmine_supply_squeeze

Buy ETHUSDT when the 24-hour rolling sum of net exchange outflows
(as measured by daily or 12-hour intervals of net withdrawal volume
from major exchanges) is positive and exceeds the 30-day rolling
average of that sum by two standard deviations; sell after 72 hours
at the open.

Holding: 72 one-hour bars after the entry bar.
Data requirement: exchange net flow column (not currently available);
returns all zeros when data is missing so the backtester can still
run without crashing.
"""
import numpy as np
import pandas as pd


def rule_bitmine_supply_squeeze(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Signal logic (per bar):
      - net_flow: positive = withdrawals (outflows from exchanges)
      - net_flow_24h = 24-bar rolling sum of net_flow
      - stats_30d  = 30-bar rolling mean and std of net_flow_24h
      - trigger    = net_flow_24h > 0  AND  net_flow_24h > mean + 2*std
    On a trigger bar i: signal[i+1 : i+73] = 1 (72-hour hold).
    """
    open_ = d["open"]
    close = d["close"]
    volume = d["volume"]
    n = len(d)

    # --- 1. Extract net exchange flow if available ---
    # The rule needs a column with hourly net exchange outflows
    # (positive = withdrawals / supply leaving exchanges).
    # Look for common column names for exchange flow data.
    flow_candidates = [
        "net_flow", "net_withdrawal", "net_withdrawals",
        "exchange_outflow", "exchange_outflows", "net_outflow",
        "exchange_net_flow", "net_exchange_flow", "withdrawals",
    ]
    net_flow = None
    for col in flow_candidates:
        if col in d.columns:
            net_flow = d[col]
            break

    # If no exchange flow data is present, return all zeros
    if net_flow is None:
        return pd.Series(np.zeros(n, dtype=int), index=d.index)

    # --- 2. 24-hour rolling sum of net flow ---
    net_flow_24h = net_flow.rolling(24, min_periods=24).sum()

    # --- 3. 30-day (720-hour) rolling stats of net_flow_24h ---
    # "30-day" in the card: 30 days * 24 hours/day = 720 bars
    win_30d = 30 * 24  # 720
    mean_30d = net_flow_24h.rolling(win_30d, min_periods=win_30d).mean()
    std_30d = net_flow_24h.rolling(win_30d, min_periods=win_30d).std()

    # --- 4. Trigger condition ---
    # net_flow_24h is positive AND exceeds mean + 2*std
    threshold = mean_30d + 2.0 * std_30d
    trigger = (net_flow_24h > 0) & (net_flow_24h > threshold)
    trigger = trigger.fillna(False)

    # --- 5. Holding period: 72 hours after entry ---
    # Trigger at bar i -> enter at open of bar i+1, hold 72 bars.
    signal = np.zeros(n, dtype=int)
    days_left = 0  # holding counter per position

    for i in range(n):
        if days_left > 0:
            signal[i] = 1
            days_left -= 1
        elif trigger.iloc[i]:
            # Entry at next bar; hold 72 bars starting from i+1
            if i + 1 < n:
                days_left = 72

    return pd.Series(signal, index=d.index)


RULES = {"bitmine_supply_squeeze": rule_bitmine_supply_squeeze}