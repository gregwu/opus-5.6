"""Rule: eth_etf_flow_reversal

Buy ETHUSDT when the cumulative net outflow of spot Ethereum ETFs reverses
(i.e. the 5-day cumulative outflow is negative and the current day's net
flow turns positive); hold for 5 trading days, then exit.
"""
import numpy as np
import pandas as pd


def rule_eth_etf_flow_reversal(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.

    Trigger bar i requires:
      - the 5-bar rolling sum of ETF flow < 0 (net outflow period)
      - the current bar's ETF flow > 0 (reversal to inflow)

    If triggered at bar i: enter at open of bar i+1, hold 120 bars (5 days).
    """
    flow_candidates = [
        "etf_flow", "etf_net_flow", "etf_inflow", "etf_outflow",
        "net_flow", "net_inflow", "net_outflow",
        "exchange_outflow", "exchange_outflows", "exchange_net_flow",
        "withdrawals", "net_withdrawal", "net_withdrawals",
        "exchange_flow", "flow",
    ]
    flow = None
    for col in flow_candidates:
        if col in d.columns:
            flow = d[col]
            break

    n = len(d)
    if flow is None:
        return pd.Series(np.zeros(n, dtype=int), index=d.index)

    # Cumulative net outflow over the previous 5 trading days (rolling 5-bar sum)
    flow_5d = flow.rolling(5, min_periods=5).sum()

    # Trigger: cumulative outflow is negative AND current day turns positive
    trigger = ((flow_5d < 0) & (flow > 0)).fillna(False)

    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            if i + 1 < n:
                bars_left = 120

    return pd.Series(signal, index=d.index)


RULES = {"eth_etf_flow_reversal": rule_eth_etf_flow_reversal}