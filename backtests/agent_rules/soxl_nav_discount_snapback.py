"""Rule: soxl_nav_discount_snapback

Buy SOXL at the open of the next RTH session whenever the prior RTH session's
official closing price is more than 0.5% below that session's official NAV;
sell at the close of the same session in which the position was entered.

No NAV series exists in the sandbox data (data/SOXL_SOXX_1d.csv has date,
close, open, soxx only); the rule reads column 'nav' if joined externally
and stays flat (0) when it is absent, so it cannot fire on data without NAV.
"""
import numpy as np
import pandas as pd


def rule_soxl_nav_discount_snapback(d: pd.DataFrame) -> pd.Series:
    """Signal decided at the CLOSE of each bar using only rows up to that bar.

    1 = long, 0 = flat, -1 = short.
    The backtester shifts the signal one bar, so a 1 on bar i trades on bar i+1.

    Trigger at bar i (close of session i): the session's official closing
    price is more than 0.5% below that session's official NAV:
      (nav[i] - close[i]) / nav[i] > 0.005

    Signal 1 on bar i -> position is held during session i+1 (entered at its
    open) and sold at the close of that same session (signal 0 on bar i+1).
    """
    close = d["close"]
    n = len(d)

    # NAV published after the close (column 'nav', joined externally);
    # if it is absent the trigger never fires.
    if "nav" not in d.columns:
        return pd.Series(np.zeros(n, dtype=int), index=d.index)

    nav = d["nav"]

    # Discount of the close below NAV, computed row by row (past-only, no
    # whole-series statistics). NaN where NAV is missing -> not a trigger.
    discount = (nav - close) / nav
    trigger = (discount > 0.005).fillna(False)

    # One-bar position: signal 1 only on the trigger bar; the backtester's
    # shift fills entry at the next bar's open and the following 0 exits at
    # that session's close. No holding counter needed (hold = 1 session).
    signal = trigger.astype(int)

    return pd.Series(signal, index=d.index).fillna(0).astype(int)


RULES = {"soxl_nav_discount_snapback": rule_soxl_nav_discount_snapback}