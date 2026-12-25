"""backtests/fast_drop_variants.py: pre-registered fast_drop variants, PRACTICE ONLY (2026-12-25).

    python backtests/fast_drop_variants.py data/minute_sip [--log]

Why practice only: fast_drop's single exam run is spent (trial 17), and what it showed (most signals on the 09:30
auction bar, 93% stopped on the next bar) partly came from exam-period trades. Variants built on that knowledge
are designed with exam knowledge, so none of them can take an honest exam: they are Exam-clean: no. A fair
out-of-sample test needs data that nobody has looked at yet (from 2027-01 on).

Data: rustish's SIP 1-minute cache for trial 17's 20 tickers, 04:00-16:00 ET, built with
scripts/build_rth_bars.py --extended --before 2026-11-01 (the files hold no exam rows; this script also refuses any
row on or after 2026-11-01). Mostly 2024-04..2026-10 (AMD, MU, NVDA, SOXL from 2022; LITE, MRVL, SNDK, SPCX later).

The variants, fixed BEFORE running (each logged as one trial; no tuning after seeing results):
  fast_drop             the original rules, re-tested on the longer SIP history
  fast_drop_no_open     signals only from 09:45 ET: the auction volume of the first minutes trips the 4x volume test
  fast_drop_no_open_w1  no_open + stop 1.0% under the signal low (0.3% sits inside one minute's noise)
  fast_drop_mid_exit    no_open_w1 + exit at the next bar's open after a close at or above the 20-bar middle
                        Bollinger band (rustish's live exit is a band touch); the 60-minute cap stays
Verdict (the desk's): net t per trade > max(3, luck bar of all trials), daily-average t > 2 (flushes hit these
correlated tickers on the same days), at least 100 trades. 0.1% per side; entry at the next bar's open.
"""
import argparse, os, sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fast_drop as F  # noqa: E402
from run import luck_bar, tstat  # noqa: E402

EXAM = pd.Timestamp("2026-11-01")
VARIANTS = {
    "fast_drop": {},
    "fast_drop_no_open": {"from_et": 9 * 60 + 45},
    "fast_drop_no_open_w1": {"from_et": 9 * 60 + 45, "stop_buffer_pct": 1.0},
    "fast_drop_mid_exit": {"from_et": 9 * 60 + 45, "stop_buffer_pct": 1.0, "mid_exit": True},
}


def trades(d, sig, p):
    """fast_drop.trades plus an optional exit: the first close at or above the 20-bar middle band after entry,
    filled at the NEXT bar's open (decided at that close)."""
    if not p.get("mid_exit"):
        return F.trades(d, sig, p)
    o, lo, c = d["open"].values, d["low"].values, d["close"].values
    mid = d["close"].rolling(20).mean().values
    t = d.index.values
    out, free = [], 0
    for i in np.flatnonzero(sig.values):
        e = i + 1
        if i < free or e >= len(d):
            continue
        entry, stop = o[e], lo[i] * (1 - p["stop_buffer_pct"] / 100)
        end = t[e] + np.timedelta64(p["hold_min"], "m")
        k, exit_px, why = e, None, "time"
        while k < len(d) and t[k] < end:
            if lo[k] <= stop:
                exit_px, why = min(o[k], stop), "stop"
                break
            if c[k] >= mid[k] and k + 1 < len(d):
                k, exit_px, why = k + 1, o[k + 1], "mid band"
                break
            k += 1
        if exit_px is None:
            k = k - 1
            exit_px = c[k]
        gross = exit_px / entry - 1
        out.append({"signal_at": t[i], "entry_at": t[e], "entry": entry, "exit_at": t[k], "exit": exit_px,
                    "why": why, "gross": gross, "net": gross - 2 * p["fee"]})
        free = k + 1
    return out


def load(folder):
    data = F.load(folder)
    for sym, d in data.items():
        if len(d) and d.index.max() >= EXAM:
            raise SystemExit(f"{sym}: rows on or after {EXAM.date()} in {folder}: practice files must stop before the exam")
    return data


def score(tr, trials):
    bar = max(3.0, luck_bar(trials))
    n = len(tr)
    if n < 2:
        return {"trades": n, "t": 0.0, "t_daily": 0.0, "bar": bar, "pass": False}
    daily = tr.groupby(pd.to_datetime(tr["entry_at"]).dt.date)["net"].mean()
    t, td = float(tstat(tr["net"])), float(tstat(daily)) if len(daily) > 1 else 0.0
    return {"trades": n, "t": t, "t_daily": td, "days": int(len(daily)), "bar": bar,
            "mean_net": float(tr.net.mean()), "mean_gross": float(tr.gross.mean()), "win": float((tr.net > 0).mean()),
            "stops": float((tr.why == "stop").mean()), "symbols": int(tr.symbol.nunique()),
            "open_bar_share": float((pd.to_datetime(tr["signal_at"]).dt.tz_localize("UTC").dt.tz_convert("America/New_York")
                                     .dt.strftime("%H:%M") < "09:45").mean()),
            "pass": bool(t > bar and td > 2 and n >= 100)}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--log", action="store_true", help="log each variant as a trial in reports/trials.csv")
    a = ap.parse_args(argv)
    from trials import add, count
    data = load(a.folder)
    span = f"{min(d.index.min() for d in data.values()).date()}..{max(d.index.max() for d in data.values()).date()}"
    for name, over in VARIANTS.items():
        p = {**F.P, **over}
        rows = [{"symbol": s, **x} for s, d in data.items() for x in trades(d, F.rule_fast_drop(d, p), p)]
        tr = pd.DataFrame(rows)
        trials = count() + 1
        r = score(tr, trials)
        note = (f"PRACTICE ONLY on SIP 1m {span}, 20 tickers of trial 17 (Exam-clean: no, fast_drop's exam was spent"
                f" in trial 17): trades={r['trades']} t={r['t']:.2f} daily t={r['t_daily']:.2f} bar={r['bar']:.2f}")
        if r["trades"] > 1:
            note += (f" win={r['win']:.0%} mean net={r['mean_net']:+.3%} gross={r['mean_gross']:+.3%}"
                     f" stops={r['stops']:.0%} signals before 09:45={r['open_bar_share']:.0%} symbols={r['symbols']}")
        print(f"{name:22} {'PASS' if r['pass'] else 'REJECT':6} {note}")
        if a.log:
            add(f"{name} (fast_drop variant, settings {over or 'rustish defaults'})", by="quant (Claude)",
                verdict="PASS" if r["pass"] else "REJECT", notes=note)


if __name__ == "__main__":
    main()
