"""Rule: soxl_sp500_corr_momentum

Buy SOXL on the first daily bar after the S&P 500 daily closes below its
50-day simple moving average when SOXL's daily price also closes below its
own 50-day simple moving average (both indices confirmed); sell 5 trading
days later at the close.
"""
import math

import numpy as np
import pandas as pd


def rule_soxl_sp500_corr_momentum(p: dict) -> pd.DataFrame:
    """Signal decided at the CLOSE of each daily bar using only rows up to that bar.

    1 = hold that stock, 0 = not. The desk holds from the signal close to the
    next close (equal weight, 0.1% per side). Warm-up bars are flat (0).

    Both indices must be below their 50-day SMA on the same close: the S&P 500
    (broad market, the forced-flow signal) and SOXL (semiconductor ETF, the
    3x leveraged amplifier). When confirmed, hold for 5 trading days and exit
    at the close of the 5th bar after entry.

    Column names: SOXL is the SOXL column; the S&P 500 index column is found
    from the usual names (SP500, SPX, SPY, S&P500, .SPX, etc.) - the desk's
    panel may name it differently. If neither index column exists the rule is
    flat everywhere (it cannot be scored without both inputs).
    """
    c = p["close"]
    n = len(c)
    if n == 0:
        return pd.DataFrame([], index=c.index, columns=c.columns, dtype=int)

    admitted = p["admitted"]

    # 50-day simple moving averages (this bar included; causal).
    # SOXL is a single-ticker column in p; SP500 is the S&P 500 index column.
    # The card names the broad market "the S&P 500"; accept the usual panel names.
    soxl_ticker = "SOXL"
    sp500_ticker = next((t for t in ("SP500", "SPX", "SPY", "S&P500", "SP500TR", ".SPX", "^SPX") if t in c.columns), None)

    if soxl_ticker not in c.columns or sp500_ticker is None:
        return pd.DataFrame(0, index=c.index, columns=c.columns, dtype=int)

    soxl = c[soxl_ticker]
    sp500 = c[sp500_ticker]

    soxl_sma50 = soxl.rolling(50, min_periods=50).mean()
    sp500_sma50 = sp500.rolling(50, min_periods=50).mean()

    # Both indices confirmed below their 50-day SMA on the same close.
    both_below = (soxl < soxl_sma50) & (sp500 < sp500_sma50)

    # The desk holds a single stock per bar here (SOXL only), so the rule is
    # a holding counter on the SOXL column. Warm-up: both SMAs must exist.
    # fix: build the column with a plain list (frame .values can be read-only)
    signal_col = [0] * n
    bars_remaining = 0  # remaining bars to hold after entry bar
    soxl_s50 = soxl_sma50.tolist()
    sp500_s50 = sp500_sma50.tolist()
    below_list = both_below.tolist()
    admitted_list = admitted[soxl_ticker].tolist()
    for i in range(n):
        # exit condition: 5 bars held -> signal goes to 0 at this bar's close
        if bars_remaining > 0:
            signal_col[i] = 1
            bars_remaining -= 1
        elif (not math.isnan(soxl_s50[i])
              and not math.isnan(sp500_s50[i])
              and below_list[i]
              and admitted_list[i]):
            # trigger at bar i (decided at close i): hold 5 bars total
            # (i, i+1, i+2, i+3, i+4), selling at the close of bar i+4.
            signal_col[i] = 1
            bars_remaining = 4

    signal = pd.DataFrame(0, index=c.index, columns=c.columns, dtype=int)
    signal[soxl_ticker] = signal_col
    return signal


RULES = {"soxl_sp500_corr_momentum": rule_soxl_sp500_corr_momentum}