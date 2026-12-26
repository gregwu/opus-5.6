"""Rule: rustish_nested_confluence_mwd

Hold an S&P 500 stock while (m_pctb > 0.5 AND w_pctb > 0.5
AND w_mid_slope > 0.0 AND d_pctb > 0.5) on its daily bars
(checked at each close), flat otherwise.

d_pctb  = Bollinger %B (20 bars, 2 sd) of daily closes.
w_pctb  = Bollinger %B (20 buckets, 2 sd) of 5-day bucket closes.
m_pctb  = Bollinger %B (20 buckets, 2 sd) of 21-day bucket closes.
w_mid_slope = change of the weekly band's middle line over one
              5-day bucket (> 0 = rising).

Data: panel p with keys 'open', 'high', 'low', 'close', 'volume',
'admitted' (see backtests/sweep.panel).  Returns a DataFrame shaped
like p['close'].

Desk fills: decided at a daily close, held from that close to the
next, 0.1% per side.  rustish's own note
(Total return:2553.11% Win Rate:27.3% Trades:11 monthly regime +
weekly agreement/slope + daily timing, all must align to) is an
in-sample backtest, not evidence.
"""
import math
import numpy as np
import pandas as pd


def rule_rustish_nested_confluence_mwd(p):
    """Return 1 = hold, 0 = not, decided at each daily CLOSE using
    only rows up to that date (panel-wide, vectorised).

    The 4-condition confluence is:
        m_pctb > 0.5  AND  w_pctb > 0.5  AND  w_mid_slope > 0.0
        AND  d_pctb > 0.5

    m_pctb and w_pctb / w_mid_slope are only defined at their
    respective bucket rows; non-bucket rows are flat (0).
    """
    close = p["close"]
    n_dates = len(close)

    # --- d_pctb: Bollinger %B on daily closes (20 bars, 2 sd) --------
    d_mean = close.rolling(20, min_periods=20).mean()
    d_sd = close.rolling(20, min_periods=20).std()
    d_pctb = (close - (d_mean - 2.0 * d_sd)) / (4.0 * d_sd)

    # --- 21-day bucket rows: 0, 21, 42, ... --------------------------
    monthly_rows = np.arange(0, n_dates, 21)
    monthly_close = close.iloc[monthly_rows]

    # --- m_pctb: Bollinger %B on 21-day bucket closes (20 buckets) ---
    m_mean = monthly_close.rolling(20, min_periods=20).mean()
    m_sd = monthly_close.rolling(20, min_periods=20).std()
    m_pctb = (monthly_close - (m_mean - 2.0 * m_sd)) / (4.0 * m_sd)

    # --- 5-day bucket rows: 0, 5, 10, ... ----------------------------
    bucket_rows = np.arange(0, n_dates, 5)
    bucket_close = close.iloc[bucket_rows]

    # --- w_pctb: Bollinger %B on 5-day bucket closes (20 buckets) ----
    w_mean = bucket_close.rolling(20, min_periods=20).mean()
    w_sd = bucket_close.rolling(20, min_periods=20).std()
    w_pctb = (bucket_close - (w_mean - 2.0 * w_sd)) / (4.0 * w_sd)

    # --- w_mid_slope: delta of the weekly middle band over one bucket
    w_mid_slope = w_mean.diff(1)

    # --- stack conditions: start from 0, set 1 where true -----------
    # (NaN stays 0 because the mask is False at NaN positions)
    out = pd.DataFrame(
        np.zeros((n_dates, len(close.columns)), dtype=int),
        index=close.index,
        columns=close.columns,
    )

    # d_pctb condition on ALL rows
    out[d_pctb > 0.5] = 1

    # m_pctb on 21-day bucket rows
    for col_r, row_i in enumerate(monthly_rows):
        mask = m_pctb.iloc[col_r] > 0.5
        out.iloc[row_i, mask.values] = 1

    # w_pctb on 5-day bucket rows
    for col_r, row_i in enumerate(bucket_rows):
        mask = w_pctb.iloc[col_r] > 0.5
        out.iloc[row_i, mask.values] = 1

    # w_mid_slope on 5-day bucket rows
    for col_r, row_i in enumerate(bucket_rows):
        mask = w_mid_slope.iloc[col_r] > 0.0
        out.iloc[row_i, mask.values] = 1

    return out


RULES = {"rustish_nested_confluence_mwd": rule_rustish_nested_confluence_mwd}