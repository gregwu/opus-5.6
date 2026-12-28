"""Rule: btc_etf_leads_eth

Buy ETHUSDT at the open of the first hourly bar on a business day
(Mon-Fri, 00:00-23:00 UTC) when the prior calendar day's BTC US spot
ETF net inflow exceeds $200 million AND the prior day's ETH US spot
ETF net flow is below $5 million or is negative; sell at the open of
the 24th bar after the signal.
"""
import numpy as np
import pandas as pd


def rule_btc_etf_leads_eth(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger at bar i (first hourly bar of a business day):
      - prior day's btc_etf_inflow > 200_000_000
      - prior day's eth_etf_flow < 5_000_000  (below $5 M or negative)

    If triggered at bar i: hold bars i+1..i+23 (23 bars), sell at open
    of bar i+24 (the 24th bar after the signal bar i).

    If the required ETF-flow columns are absent the rule cannot fire.
    """
    if "btc_etf_inflow" not in d.columns or "eth_etf_flow" not in d.columns:
        return pd.Series(np.zeros(len(d), dtype=int), index=d.index)

    btc_inflow = d["btc_etf_inflow"]
    eth_flow = d["eth_etf_flow"]
    n = len(d)

    # Pre-build date-to-value maps for prior-day lookup
    dates = d.index.date
    date_btc = {}
    date_eth = {}
    for i in range(n):
        date_btc[dates[i]] = btc_inflow.iloc[i]
        date_eth[dates[i]] = eth_flow.iloc[i]

    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif i == 0 or dates[i] != dates[i - 1]:
            # First hourly bar of a new UTC day
            if d.index[i].dayofweek < 5:  # Mon-Fri
                prev_date = dates[i - 1] if i > 0 else None
                if prev_date and prev_date in date_btc:
                    if (date_btc[prev_date] > 200_000_000
                            and date_eth[prev_date] < 5_000_000):
                        bars_left = 23  # hold i+1..i+23, sell at open of i+24

    return pd.Series(signal, index=d.index)


RULES = {"btc_etf_leads_eth": rule_btc_etf_leads_eth}