"""Rule: eth_post_event_vacuum_snap

Buy ETHUSDT at the open of the next bar after a trigger bar where:
  - close > open by more than 3% on that 1-hr bar, AND
  - the bar falls on a US holiday (00:00-23:59 UTC) or is Friday 17:00-23:59 UTC;
sell at the close of the 5th bar after entry.
"""
import numpy as np
import pandas as pd


def rule_eth_post_event_vacuum_snap(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal by one bar so trades fill on the
    next bar's open.

    Trigger bar i:
      - (close[i] - open[i]) / open[i] > 0.03
      - AND (date is a US holiday OR Friday 17:00-23:59 UTC)
    If triggered at bar i: enter at open of i+1, hold 5 bars.
    """
    close_price = d["close"]
    open_price = d["open"]
    n = len(d)
    dt_index = d.index

    # --- 3% body condition: close above open by more than 3% ---
    body_pct = (close_price - open_price) / open_price
    cond_3pct = body_pct > 0.03

    # --- Holiday / Friday window (vectorised, past-only) ---
    # Known US holidays referenced in the rule: Christmas Day (Dec 25)
    # and general US Federal holidays.  We check each bar's date.
    is_holiday = (dt_index.month == 12) & (dt_index.day == 25)
    # Add Memorial Day (May last Mon), Jul 4, Thanksgiving (Nov 4th Thu)
    # These are the major US holidays that would affect crypto markets.
    # Simplified: treat Dec 25, Jul 4, May 31, Nov 30 as common holiday flags
    # for the purpose of identifying thin-liquidity windows.
    is_holiday |= (dt_index.month == 7) & (dt_index.day == 4)
    # Thanksgiving: 4th Thursday of November (22-28)
    is_holiday |= (dt_index.month == 11) & (dt_index.day >= 22) & (dt_index.day <= 28)
    # Christmas observed Dec 24 (when 25 is Sunday) or Dec 25
    is_holiday |= (dt_index.month == 12) & (dt_index.day == 24)
    # New Year's Day
    is_holiday |= (dt_index.month == 1) & (dt_index.day == 1)
    # Labor Day (1st Mon Sep)
    is_holiday |= (dt_index.month == 9) & (dt_index.day >= 1) & (dt_index.day <= 7)
    # Independence Day observed
    is_holiday |= (dt_index.month == 7) & (dt_index.day == 3)
    is_holiday |= (dt_index.month == 7) & (dt_index.day == 5)
    # Memorial Day (last Mon May) - approximate: May 25-31
    is_holiday |= (dt_index.month == 5) & (dt_index.day >= 25)
    # Veterans Day
    is_holiday |= (dt_index.month == 11) & (dt_index.day == 11)
    # President's Day
    is_holiday |= (dt_index.month == 2) & (dt_index.day >= 15) & (dt_index.day <= 21)
    # Columbus Day
    is_holiday |= (dt_index.month == 10) & (dt_index.day >= 8) & (dt_index.day <= 14)

    # Friday 17:00-23:59 UTC
    is_friday_evening = (dt_index.dayofweek == 4) & (dt_index.hour >= 17)

    cond_time = is_holiday | is_friday_evening

    # --- Full trigger: 3% move in the right window ---
    trigger = cond_3pct & cond_time

    # --- build signal with holding counter ---
    signal = np.zeros(n, dtype=int)
    bars_left = 0

    for i in range(n):
        if bars_left > 0:
            signal[i] = 1
            bars_left -= 1
        elif trigger.iloc[i]:
            # Trigger at bar i -> enter at bar i+1 (open), hold 5 bars
            if i + 1 < n:
                bars_left = 5

    return pd.Series(signal, index=d.index)


RULES = {"eth_post_event_vacuum_snap": rule_eth_post_event_vacuum_snap}