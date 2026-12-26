"""backtests/minute_tools.py: helpers an agent-written minute-bar rule may import (the desk's, tested).

A minute rule gets ONE ticker's 1-minute bars (index: bar START time, UTC, naive; pre-market from 04:00 ET included)
and returns a position per 1m bar, decided at that bar's CLOSE. These helpers keep the two easy mistakes out:
  - bars(d, tf): tf-minute bars that are only USED once complete. A 5m bar is placed on the 1m bar that closes it
    (09:34 for the 09:30-09:35 bar), never on its first minute, which would read 4 minutes of the future.
  - to_minutes(x, d): put a value computed on bars(d, tf) back on d's 1m index (held until the next value).
  - pt_minutes / et_minutes: minutes after midnight, Pacific / Eastern, of each bar's CLOSE (DST handled).
  - daily(d): regular-session daily bars, each on its 15:59 ET minute (bars(d, 60) / bars(d, 240) give 1h / 4h).
"""
import numpy as np
import pandas as pd


def bars(d, tf):
    """tf-minute OHLCV bars from 1m bars, on the clock (:00, :05, ...), indexed by the START of each one's LAST
    minute (09:34 for 09:30-09:35: the 1m bar at whose close it is complete). tf=1 returns d unchanged."""
    if tf == 1:
        return d
    key = d.index.floor(f"{tf}min")
    g = d.groupby(key)
    b = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last(), "volume": g["volume"].sum()})
    # placed on the bucket's scheduled last minute: a sparse pre-market bucket missing that minute is still not
    # known complete before then (to_minutes shows it on the first 1m bar at or after that minute)
    b.index = pd.DatetimeIndex(b.index) + pd.Timedelta(minutes=tf - 1)
    b.index.name = d.index.name
    # the newest bucket may still be filling (its last minute not there yet): it is not complete, drop it
    last = key[-1] if len(key) else None
    if last is not None and d.index[-1] < last + pd.Timedelta(minutes=tf - 1):
        b = b.iloc[:-1]
    return b


def to_minutes(x, d):
    """A Series on bars(d, tf)'s index, carried onto d's 1m index (each value held until the next)."""
    x = pd.Series(x)
    return x.reindex(x.index.union(d.index)).ffill().reindex(d.index)


def _local_close(index, tz, minutes=1):
    t = (pd.DatetimeIndex(index) + pd.Timedelta(minutes=minutes)).tz_localize("UTC").tz_convert(tz)
    return pd.Series(np.asarray(t.hour * 60 + t.minute), index=index)


def pt_minutes(index):
    """Pacific minutes after midnight at each 1m bar's CLOSE (06:30 PT = 390 = the open)."""
    return _local_close(index, "America/Los_Angeles")


def et_minutes(index):
    """Eastern minutes after midnight at each 1m bar's CLOSE (09:30 ET = 570 = the open)."""
    return _local_close(index, "America/New_York")


def pt_date(index):
    """Pacific trading date of each 1m bar."""
    return pd.Series(pd.DatetimeIndex(index).tz_localize("UTC").tz_convert("America/Los_Angeles").date, index=index)


def daily(d):
    """Regular-session daily bars (09:30-16:00 ET) from 1m bars, one per New York date, each placed on that day's
    15:59 ET minute (the bar at whose close the day is complete; to_minutes carries it from there, so a pre-market
    rule sees the PREVIOUS day's bar). A day the data stops inside of is dropped. Pre-market is left out."""
    et = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    m = np.asarray(et.hour * 60 + et.minute)
    rth = (m >= 570) & (m < 960)
    x = d[rth]
    day = pd.DatetimeIndex(et[rth].normalize())
    g = x.groupby(day)
    b = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last(), "volume": g["volume"].sum()})
    close_at = (b.index + pd.Timedelta(hours=15, minutes=59)).tz_convert("UTC").tz_localize(None)
    b.index = pd.DatetimeIndex(close_at, name=d.index.name)
    if len(b) and d.index[-1] < b.index[-1]:
        b = b.iloc[:-1]   # the last day is not over in this data
    return b
