"""Rule: double_rsi  (coded by hand after the local Quant agent failed twice)

Buy when RSI(14) crosses above RSI(50) on the buy timeframe the last closed daily Bollinger %B picks;
sell when RSI(14) crosses back under RSI(50) on the CURRENT %B's sell timeframe. Long only.

Port of rustish apps/server/src/double_rsi.rs with its default settings (strategies/double_rsi.json):
  RSI: Wilder's, seeded with a first change of 0 (pandas ewm(alpha=1/n, adjust=False)), fast 14, slow 50.
  %B: daily closes, 20 days, 2 standard deviations (population sd), updated at the day's last bar.
  levels at %B cuts 0, 0.25, 0.75, 1 (exactly 1 is level 4, still inside the band):
      level      %B < 0   0..0.25   0.25..0.75   0.75..1   > 1
      buy on     30m      30m       4h           4h        4h
      sell on    4h       4h        2h           1h        30m
  A cross is read only at the close of a bar of that timeframe, from that timeframe's 51st close on.
  When flat a buy cross enters; when long a sell cross exits (a sell on the entry bar itself is ignored).

Desk differences from rustish (stated on the idea card): regular-hours 30-minute bars only, so the 1h/2h/4h
bars are built from 09:30-16:00 ET, cut on rustish's (Webull's) bucket edges:
  1h  09:30-10:30, ... , 14:30-15:30, 15:30-16:00
  2h  09:30-10:00, 10:00-12:00, 12:00-14:00, 14:00-16:00
  4h  09:30-13:30, 13:30-16:00
A bucket closes only at its clock end, never because a later row exists, so no bar looks ahead.
"""
import numpy as np
import pandas as pd

FAST, SLOW = 14, 50
BB_LEN, BB_MULT = 20, 2.0
CUTS = (0.0, 0.25, 0.75, 1.0)
BUY_TF = (30, 30, 240, 240, 240)
SELL_TF = (240, 240, 120, 60, 30)
# ET start minute of the 30-minute bars that END a bucket of each timeframe
CLOSE_STARTS = {
    30: None,                                  # every bar
    60: {600, 660, 720, 780, 840, 900, 930},
    120: {570, 690, 810, 930},
    240: {780, 930},
}
DAY_CLOSE_START = 930                          # the 15:30 bar ends the regular session


def _rsi(c, n):
    a = 1.0 / n
    up = dn = 0.0
    out = np.empty(len(c))
    for k in range(len(c)):
        d = 0.0 if k == 0 else c[k] - c[k - 1]
        up = (1 - a) * up + a * max(d, 0.0)
        dn = (1 - a) * dn + a * max(-d, 0.0)
        out[k] = 100.0 - 100.0 / (1.0 + up / (dn if dn != 0.0 else 1e-12))
    return out


def _crosses(close, rows):
    """{row: +1 cross up, -1 cross down} at the closing rows of one timeframe."""
    c = close[rows]
    fast, slow = _rsi(c, FAST), _rsi(c, SLOW)
    out = {}
    for k in range(SLOW + 1, len(c)):
        now, before = fast[k] > slow[k], fast[k - 1] > slow[k - 1]
        if now and not before:
            out[rows[k]] = 1
        elif before and not now:
            out[rows[k]] = -1
    return out


def _level(pb):
    if pb < CUTS[0]:
        return 0
    if pb < CUTS[1]:
        return 1
    if pb < CUTS[2]:
        return 2
    if pb <= CUTS[3]:
        return 3
    return 4


def rule_double_rsi(d: pd.DataFrame) -> pd.Series:
    """1 = long, 0 = flat, decided at the CLOSE of each 30-minute bar from rows up to that bar."""
    idx = d.index
    et = (idx.tz_localize("UTC") if idx.tz is None else idx).tz_convert("America/New_York")
    minute = np.asarray(et.hour * 60 + et.minute)
    close = d["close"].to_numpy(dtype=float)
    n = len(d)

    x = {}
    for tf, starts in CLOSE_STARTS.items():
        rows = np.arange(n) if starts is None else np.flatnonzero(np.isin(minute, list(starts)))
        x[tf] = _crosses(close, rows)

    # daily %B, known from the close of each day's last bar on
    pb = np.full(n, np.nan)
    day_rows = np.flatnonzero(minute == DAY_CLOSE_START)
    dc = close[day_rows]
    cur = np.nan
    j = 0
    for i in range(n):
        while j < len(day_rows) and day_rows[j] <= i:
            if j + 1 >= BB_LEN:
                w = dc[j + 1 - BB_LEN: j + 1]
                m, sd = w.mean(), w.std()   # population sd, as rustish
                cur = (dc[j] - (m - BB_MULT * sd)) / (2 * BB_MULT * sd) if sd > 0 else 0.5
            j += 1
        pb[i] = cur

    sig = np.zeros(n, dtype=int)
    held = False
    for i in range(n):
        if not np.isnan(pb[i]):
            lv = _level(pb[i])
            if held:
                if x[SELL_TF[lv]].get(i) == -1:
                    held = False
            elif x[BUY_TF[lv]].get(i) == 1:
                held = True
        sig[i] = 1 if held else 0
    return pd.Series(sig, index=d.index)


RULES = {"double_rsi": rule_double_rsi}
