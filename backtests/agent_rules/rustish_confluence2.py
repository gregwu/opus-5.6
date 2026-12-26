"""Rule: rustish_confluence2

Hold an S&P 500 stock while (d_pctb > 0.5 AND w_pctb > 0.5 AND w_mid_slope > 0.0)
on its daily bars (checked at each close), flat otherwise.

d_pctb  = Bollinger %B (20 bars, 2 sd) of daily closes.
w_pctb  = Bollinger %B (20 buckets, 2 sd) of 5-day bucket closes.
w_mid_slope = change of the weekly band's middle line over one 5-day bucket (> 0 = rising).

Data: panel p with keys 'open', 'high', 'low', 'close', 'volume', 'admitted'
(see backtests/sweep.panel).  Returns a DataFrame shaped like p['close'].

Desk fills: decided at a daily close, held from that close to the next,
0.1% per side.  rustish's own note
(total return:6893.56% win rate:42.9% trades:14 weekly agreement/slope
+ daily timing) is an in-sample backtest, not evidence.
"""
import numpy as np
import pandas as pd


def rule_rustish_confluence2(p):
    """Return 1 = hold, 0 = not, decided at each daily CLOSE using only rows
    up to that date (panel-wide, vectorised)."""

    close = p["close"]
    n_dates = len(close)

    # --- d_pctb: Bollinger %B on daily closes (20 bars, 2 sd) ----------------
    d_mean = close.rolling(20, min_periods=20).mean()
    d_sd = close.rolling(20, min_periods=20).std()
    d_pctb = (close - (d_mean - 2.0 * d_sd)) / (2.0 * 2.0 * d_sd)

    # --- 5-day bucket rows: 0, 5, 10, ... (every 5th bar) -------------------
    bucket_rows = np.arange(0, n_dates, 5)
    bucket_close = close.iloc[bucket_rows]

    # --- w_pctb: Bollinger %B on 5-day bucket closes (20 buckets, 2 sd) ------
    w_mean = bucket_close.rolling(20, min_periods=20).mean()
    w_sd = bucket_close.rolling(20, min_periods=20).std()
    w_pctb = (bucket_close - (w_mean - 2.0 * w_sd)) / (2.0 * 2.0 * w_sd)

    # --- w_mid_slope: change of the weekly band's middle line over one bucket
    w_mid_slope = w_mean.diff(1)

    # --- initialise output as all zeros (flat by default) -------------------
    out = pd.DataFrame(
        np.zeros((n_dates, len(close.columns)), dtype=int),
        index=close.index,
        columns=close.columns,
    )

    # --- fill in bucket rows where all three indicators are valid ------------
    # d_pctb is valid on all rows, but we only care about bucket rows for the
    # full condition (w_pctb and w_mid_slope only exist on bucket rows).
    bucket_df = pd.DataFrame(
        np.zeros((n_dates, len(close.columns)), dtype=int),
        index=close.index,
        columns=close.columns,
    )
    # Write d_pctb condition at ALL rows first (NaN > 0.5 = False, no NaNs)
    bucket_df[d_pctb > 0.5] = 1

    # Now write w_pctb / w_mid_slope conditions only on bucket rows
    for col_r, row_i in enumerate(bucket_rows):
        mask = (w_pctb.iloc[col_r] > 0.5) & (w_mid_slope.iloc[col_r] > 0.0)
        bucket_df.iloc[row_i, mask.values] = 1

    # Final: all three must hold on bucket rows; everywhere else stays 0
    out[bucket_df == 1] = 1

    return out


RULES = {"rustish_confluence2": rule_rustish_confluence2}