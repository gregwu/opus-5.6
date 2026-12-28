"""premarket_div_macd_cross: bullish divergence in pre-market + MACD cross up entry.

Bullish divergence: two consecutive swing lows 5-60 bars apart where the later low
is lower in price and the oscillator value at the later low is higher. A swing low
at bar i has low[i] strictly below the 5 bars before it and not undercut by the 1
bar after (the confirm bar). Divergence is known at the confirm-bar close (pivot+1).

Qualification: first divergence whose confirm bar closes 05:30-06:30 PT.
Entry: at or after the confirm bar, a bar closing 06:00-09:00 PT where the MACD
line is below 0 and crosses above its signal line -> buy next bar's open.
Exit: next bar's open after MACD crosses below signal, or at the 13:00 PT close.
One trade per ticker per day.

Port of rustish `all_divergences` / `wilder_rsi` / `macd_line` helpers.
"""
import numpy as np
import pandas as pd
from backtests.minute_tools import bars, to_minutes, pt_minutes, pt_date

# ---------- helpers -------------------------------------------------------

def _ema(v, n):
    """Exponential moving average seeded with the first value (rustish style)."""
    k = 2.0 / (n + 1.0)
    out = np.empty(len(v), dtype=np.float64)
    out[0] = v[0]
    for i in range(1, len(v)):
        out[i] = v[i] * k + out[i - 1] * (1.0 - k)
    return out


def _macd_line_signal(close, fast, slow, sig_len):
    """Return (macd_line, signal_line). NaN before bar slow+sig_len (rustish)."""
    ml = _ema(close, fast) - _ema(close, slow)
    sig = _ema(ml, sig_len)
    ml[:slow + sig_len] = np.nan
    sig[:slow + sig_len] = np.nan
    return ml, sig


def _wilder_rsi(close, n=14):
    """Wilder RSI seeded with simple average of first n price changes."""
    out = np.full(len(close), np.nan, dtype=np.float64)
    if len(close) < n + 1:
        return out
    d = np.diff(close)
    ag = np.maximum(d[:n], 0).mean()
    al = np.maximum(-d[:n], 0).mean()
    def _r(g, l):
        return 100.0 if l == 0 else 100.0 - 100.0 / (1.0 + g / l)
    out[n] = _r(ag, al)
    for i in range(n, len(d)):
        ag = (ag * (n - 1) + max(d[i], 0.0)) / n
        al = (al * (n - 1) + max(-d[i], 0.0)) / n
        out[i + 1] = _r(ag, al)
    return out


# ---------- divergence detection ------------------------------------------

_PIVOT, _RIGHT, _MIN_GAP, _MAX_GAP = 5, 1, 5, 60


def _div_confrms(low, osc):
    """Sorted list of confirm-bar indices where a bullish divergence is confirmed.

    A pivot at bar i: low[i] strictly < rolling_min of 5 before,
    not undercut by 1 after. Two consecutive pivots form a bullish divergence if the
    later is lower-low and higher-osc, and they are 5..60 bars apart.
    Known at pivot + 1.
    """
    n = len(low)
    if n < _PIVOT + _RIGHT + _MIN_GAP:
        return []
    s = pd.Series(low)
    left_min = s.shift(1).rolling(_PIVOT).min().values
    right_min = s[::-1].shift(1).rolling(_RIGHT).min().values[::-1]
    is_piv = (low < left_min) & ~(right_min < low)
    is_piv[:_PIVOT] = False
    is_piv[n - _RIGHT:] = False
    pivs = np.flatnonzero(is_piv & np.isfinite(osc))
    if len(pivs) < 2:
        return []
    out, c = [], 0
    for i in range(1, len(pivs)):
        g = pivs[i] - pivs[i - 1]
        if _MIN_GAP <= g <= _MAX_GAP and low[pivs[i]] < low[pivs[i - 1]] and osc[pivs[i]] > osc[pivs[i - 1]]:
            out.append(pivs[i] + _RIGHT)
            c += 1
    return out[:c] if c else []


# ---------- main rule -----------------------------------------------------

def _rule(d, tf, macd_cfg, div_type):
    """Core rule logic shared by all variants."""
    b = bars(d, tf)
    if len(b) < 30:
        return pd.Series(0, index=d.index, dtype=int)

    c = b["close"].values.astype(np.float64)
    lo = b["low"].values.astype(np.float64)
    fast, slow, sl = macd_cfg

    # MACD line & signal on tf bars
    ml, sig = _macd_line_signal(c, fast, slow, sl)
    gap = ml - sig

    # Cross events
    cu = np.zeros(len(c), dtype=bool)
    cd = np.zeros(len(c), dtype=bool)
    for i in range(1, len(c)):
        if gap[i] >= 0 and gap[i - 1] < 0:
            cu[i] = True
        if gap[i] < 0 and gap[i - 1] >= 0:
            cd[i] = True

    # Oscillator(s) for divergence
    rsi = _wilder_rsi(c) if div_type in ("rsi", "either") else np.full(len(c), np.nan, dtype=np.float64)
    mld = ml.copy() if div_type in ("macd", "either") else np.full(len(c), np.nan, dtype=np.float64)

    # Divergence confirm bars (set of indices)
    if div_type == "rsi":
        ds = set(_div_confrms(lo, rsi))
    elif div_type == "macd":
        ds = set(_div_confrms(lo, mld))
    else:
        ds = set(_div_confrms(lo, rsi)) | set(_div_confrms(lo, mld))

    tm = pt_minutes(b.index).values
    day = pt_date(b.index).values

    # Time windows (Pacific minutes at bar close)
    QUAL_LO, QUAL_HI = 5 * 60 + 30, 6 * 60 + 30   # 330, 390  (05:30, 06:30]
    ENTRY_LO, ENTRY_HI = 6 * 60, 9 * 60            # 360, 540  [06:00, 09:00]
    FLAT = 13 * 60                                  # 780       13:00

    # Qualify per day: first confirm bar in the window
    qualified = {}
    for ci in sorted(ds):
        if ci >= len(c):
            continue
        if QUAL_LO < tm[ci] <= QUAL_HI and day[ci] not in qualified:
            qualified[day[ci]] = ci

    # Position loop (one trade per day)
    pos = np.zeros(len(b), dtype=int)
    held = False
    traded_day = None
    for i in range(len(b)):
        dd = day[i]
        if dd != traded_day:
            traded_day, held = dd, False
        if held:
            if cd[i] or tm[i] >= FLAT:
                pos[i] = 0
                held = False
            else:
                pos[i] = 1
        else:
            qb = qualified.get(dd)
            if qb is not None and i >= qb and cu[i] and ml[i] < 0 and ENTRY_LO <= tm[i] <= ENTRY_HI:
                pos[i] = 1
                held = True

    return to_minutes(pd.Series(pos, index=b.index), d).fillna(0).astype(int)


# ---------- per-variant wrappers ------------------------------------------

def rule_premarket_div_macd_cross(d):
    return _rule(d, 5, (12, 26, 9), "either")

def rule_premarket_div_macd_cross__5m_5_34_5_either(d):
    return _rule(d, 5, (5, 34, 5), "either")

def rule_premarket_div_macd_cross__5m_8_21_5_either(d):
    return _rule(d, 5, (8, 21, 5), "either")

def rule_premarket_div_macd_cross__5m_12_26_9_rsi(d):
    return _rule(d, 5, (12, 26, 9), "rsi")

def rule_premarket_div_macd_cross__5m_12_26_9_macd(d):
    return _rule(d, 5, (12, 26, 9), "macd")

def rule_premarket_div_macd_cross__5m_5_34_5_rsi(d):
    return _rule(d, 5, (5, 34, 5), "rsi")

def rule_premarket_div_macd_cross__5m_5_34_5_macd(d):
    return _rule(d, 5, (5, 34, 5), "macd")

def rule_premarket_div_macd_cross__1m_5_34_5_either(d):
    return _rule(d, 1, (5, 34, 5), "either")

def rule_premarket_div_macd_cross__1m_8_21_5_either(d):
    return _rule(d, 1, (8, 21, 5), "either")

def rule_premarket_div_macd_cross__1m_5_34_5_rsi(d):
    return _rule(d, 1, (5, 34, 5), "rsi")

def rule_premarket_div_macd_cross__1m_5_34_5_macd(d):
    return _rule(d, 1, (5, 34, 5), "macd")


RULES = {
    "premarket_div_macd_cross": rule_premarket_div_macd_cross,
    "premarket_div_macd_cross__5m_5_34_5_either": rule_premarket_div_macd_cross__5m_5_34_5_either,
    "premarket_div_macd_cross__5m_8_21_5_either": rule_premarket_div_macd_cross__5m_8_21_5_either,
    "premarket_div_macd_cross__5m_12_26_9_rsi": rule_premarket_div_macd_cross__5m_12_26_9_rsi,
    "premarket_div_macd_cross__5m_12_26_9_macd": rule_premarket_div_macd_cross__5m_12_26_9_macd,
    "premarket_div_macd_cross__5m_5_34_5_rsi": rule_premarket_div_macd_cross__5m_5_34_5_rsi,
    "premarket_div_macd_cross__5m_5_34_5_macd": rule_premarket_div_macd_cross__5m_5_34_5_macd,
    "premarket_div_macd_cross__1m_5_34_5_either": rule_premarket_div_macd_cross__1m_5_34_5_either,
    "premarket_div_macd_cross__1m_8_21_5_either": rule_premarket_div_macd_cross__1m_8_21_5_either,
    "premarket_div_macd_cross__1m_5_34_5_rsi": rule_premarket_div_macd_cross__1m_5_34_5_rsi,
    "premarket_div_macd_cross__1m_5_34_5_macd": rule_premarket_div_macd_cross__1m_5_34_5_macd,
}