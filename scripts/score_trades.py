"""scripts/score_trades.py: the desk's verdict on a list of trades exported by rustish's engine (desk_export).

    python scripts/score_trades.py <trades.csv> <trials> [--summary '<desk_export JSON line>']

Each trade's net return = gross return - 0.2% (0.1% per side: fees + spread + slippage), gross from the entry and
exit prices as a return on the money committed at entry: a long earns exit/entry - 1, a short earns 1 - exit/entry
(at most +100%, when the price goes to zero). VERSION 1 used entry/exit - 1 for shorts, which inflates winning
shorts (a 67% drop scored +202%); results carry the scorer VERSION so old ones can be re-scored. The verdict is the desk's, not rustish's:
PASS only if the t-stat of the net return per trade > max(3, luck bar of all trials) AND at least 100 trades AND
rustish's causality check is clean (no batch-only or live-only signals, i.e. the backtest saw nothing live would not)
AND the t-stat of the DAILY average net return (trades grouped by entry day) > 2, because same-day trades move
together and the per-trade t overstates the evidence then,
AND no trade enters before its own signal (entry_ts < signal_ts would mean the fill used a later bar's decision).
Also counted, for the Skeptic (they don't change the verdict): trades held overnight (exit on a later New York
date than the entry) and trades entered outside regular hours (before 09:30 or from 16:00 New York time); neither
the desk's 0.1% nor rustish models overnight gaps on borrowed shares or thin after-hours books.
Prints one JSON line: trades, t, t_daily, days, bar, mean_net, win, causality_ok, entry_before_signal,
overnight, after_hours, pass.
"""
import argparse, json, math, os, sys
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from backtests.run import luck_bar, tstat  # noqa: E402

COST = 0.002  # round trip
VERSION = 2


def net_returns(tr):
    short = tr["short"].astype(str).str.lower().eq("true")
    move = tr["exit_price"] / tr["entry_price"] - 1
    gross = move.where(~short, -move)
    return gross - COST


def verdict(tr, trials, summary=None):
    bar = max(3.0, luck_bar(trials))
    net = net_returns(tr) if len(tr) else pd.Series(dtype=float)
    n = int(len(net))
    t = float(tstat(net)) if n > 1 else 0.0
    caus = (summary or {}).get("causality", {})
    caus_ok = caus.get("batch_only", 1) == 0 and caus.get("live_only", 1) == 0
    daily = net.groupby(pd.to_datetime(tr["entry_ts"], utc=True).dt.date).mean() if n else net
    t_daily = float(tstat(daily)) if len(daily) > 1 else 0.0
    if n:
        e = pd.to_datetime(tr["entry_ts"], utc=True).dt.tz_convert("America/New_York")
        x = pd.to_datetime(tr["exit_ts"], utc=True).dt.tz_convert("America/New_York")
        minute = e.dt.hour * 60 + e.dt.minute
        overnight = int((x.dt.date != e.dt.date).sum())
        after_hours = int(((minute < 570) | (minute >= 960)).sum())
    else:
        overnight = after_hours = 0
    early = int((pd.to_datetime(tr["entry_ts"], utc=True) < pd.to_datetime(tr["signal_ts"], utc=True)).sum()) if n else 0
    return {"trades": n, "t": t, "bar": bar, "mean_net": float(net.mean()) if n else 0.0,
            "win": float((net > 0).mean()) if n else 0.0, "causality_ok": bool(caus_ok), "entry_before_signal": early,
            "t_daily": t_daily, "days": int(len(daily)), "scorer": VERSION, "overnight": overnight, "after_hours": after_hours,
            "pass": bool(t > bar and t_daily > 2 and n >= 100 and caus_ok and early == 0)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("trades")
    ap.add_argument("trials", type=int)
    ap.add_argument("--summary", default="{}")
    a = ap.parse_args(argv)
    tr = pd.read_csv(a.trades)
    print(json.dumps(verdict(tr, a.trials, json.loads(a.summary))))


if __name__ == "__main__":
    main()
