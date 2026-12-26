"""scripts/rejection_study.py: why the desk's ideas fail, measured from their PRACTICE trade lists. Plain code, no AI.

    python scripts/rejection_study.py            # writes reports/rejection_study.md (+ .json)

The desk manager runs it after every STUDY_EVERY new verdicts; the improvement Scout reads the report and proposes
new idea cards that answer what it found. Inputs: backtests/engine_trades/<idea>_practice.csv (the engine's
trades, practice period only: exam trade lists are never read) and reports/manager_state.json (universe, verdict).
Every number here is measured; the report states no forecast. Costs: the desk's 0.2% round trip, plus the same
statistics before costs and at 0.05% / 0.10%, to tell "no edge" apart from "an edge the costs eat".
"""
import glob, json, math, os, sys
import datetime as dt
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
COST = 0.002
COSTS = (0.0, 0.0005, 0.001, 0.002)
TOD = [(570, "09:30-09:35"), (575, "09:35-09:45"), (585, "09:45-10:00"), (600, "10:00-10:30"), (630, "10:30-11:30"),
       (690, "11:30-13:00"), (780, "13:00-15:00"), (900, "15:00-16:00"), (960, None)]


def tstat(x):
    x = pd.Series(x, dtype=float).dropna()
    sd = x.std()
    return float(x.mean() / sd * math.sqrt(len(x))) if len(x) > 1 and sd and sd > 0 else 0.0


def gross_returns(d):
    """Return per trade before costs: a long earns exit/entry - 1, a short 1 - exit/entry (as score_trades)."""
    short = d["short"].astype(str).str.lower().eq("true")
    move = d["exit_price"] / d["entry_price"] - 1
    return move.where(~short, -move), short


def tod_label(minute):
    for (lo, lab), (hi, _) in zip(TOD, TOD[1:]):
        if lo <= minute < hi:
            return lab
    return "outside 09:30-16:00"


def load(root=ROOT):
    """(per-idea frame, pooled trades) from every practice trade list of an idea the manager knows."""
    with open(os.path.join(root, "reports", "manager_state.json")) as fh:
        state = json.load(fh).get("ideas", {})
    per, pooled = [], []
    for f in sorted(glob.glob(os.path.join(root, "backtests", "engine_trades", "*_practice.csv"))):
        name = os.path.basename(f)[: -len("_practice.csv")]
        if name not in state:
            continue
        d = pd.read_csv(f)
        if d.empty:
            continue
        g, short = gross_returns(d)
        e = pd.to_datetime(d["entry_ts"], utc=True).dt.tz_convert("America/New_York")
        x = pd.to_datetime(d["exit_ts"], utc=True).dt.tz_convert("America/New_York")
        hold = (x - e).dt.total_seconds() / 60
        why = d["exit_reason"].fillna("").astype(str).str.split(r"[(:;]").str[0].str.strip()   # "broker stop", "max hold"
        uni = state[name].get("universe", "?")
        row = {"idea": name, "universe": uni, "stage": state[name].get("stage", "?"), "trades": len(d),
               "short_share": float(short.mean()), "gross_pct": g.mean() * 100, "net_pct": (g - COST).mean() * 100,
               "win": float((g > 0).mean()), "avg_win_pct": g[g > 0].mean() * 100 if (g > 0).any() else 0.0,
               "avg_loss_pct": g[g <= 0].mean() * 100 if (g <= 0).any() else 0.0, "hold_median_min": float(hold.median()),
               "t_day_gross": tstat(g.groupby(e.dt.date).mean()),
               "top_exit": f"{why.value_counts().index[0]} {why.value_counts(normalize=True).iloc[0]:.0%}"}
        for c in COSTS:
            row[f"t@{c * 100:.2f}%"] = tstat(g - c)
        per.append(row)
        pooled.append(pd.DataFrame({"idea": name, "universe": uni, "g": g.values, "short": short.values,
                                    "tod": [tod_label(m) for m in (e.dt.hour * 60 + e.dt.minute)],
                                    "year": e.dt.year.values, "exit": why.values, "hold": hold.values,
                                    "date": e.dt.date.values, "symbol": d["symbol"].values}))
    R = pd.DataFrame(per)
    P = pd.concat(pooled, ignore_index=True) if pooled else pd.DataFrame(columns=["idea", "universe", "g"])
    return R, P


def summarize(R, P):
    """The study's numbers as a dict (pure: frames in, numbers out). Tested."""
    if R.empty:
        return {"ideas": 0}
    agg = lambda df, by: (df.groupby(by).agg(trades=("g", "size"), gross_pct=("g", lambda s: s.mean() * 100),
                                             t_gross=("g", tstat), win=("g", lambda s: (s > 0).mean()))
                          .reset_index())
    out = {"ideas": int(len(R)), "trades": int(len(P)),
           "pass_at_cost": {f"{c * 100:.2f}%": int((R[f"t@{c * 100:.2f}%"] > 3).sum()) for c in COSTS},
           "gross_positive": int((R["gross_pct"] > 0).sum()), "gross_beats_cost": int((R["gross_pct"] > COST * 100).sum()),
           "median_gross_pct": float(R["gross_pct"].median()), "median_hold_min": float(R["hold_median_min"].median()),
           "by_universe": agg(P, "universe").to_dict("records"), "by_side": agg(P, "short").to_dict("records"),
           "by_tod": agg(P, ["universe", "tod"]).to_dict("records"), "by_year": agg(P, ["universe", "year"]).to_dict("records"),
           "exits": (P.groupby("exit").agg(trades=("g", "size"), gross_pct=("g", lambda s: s.mean() * 100),
                                           hold_median_min=("hold", "median")).reset_index()
                     .sort_values("trades", ascending=False).head(10).to_dict("records")),
           "closest": R.sort_values("t@0.00%", ascending=False).head(5).to_dict("records")}
    for uni in sorted(P["universe"].unique()):
        u = P[P["universe"] == uni]
        days = u.groupby(["symbol", "date"]).ngroups
        out.setdefault("overlap", {})[uni] = {"ideas": int(u["idea"].nunique()), "trades": int(len(u)), "symbol_days": int(days),
                                              "ideas_per_symbol_day_median": float(u.groupby(["symbol", "date"])["idea"].nunique().median())}
    return out


def findings(s):
    """Plain sentences from the numbers (no forecast): what the next ideas have to get past."""
    if not s.get("ideas"):
        return ["No practice trade lists yet."]
    f = []
    p0, p20 = s["pass_at_cost"]["0.00%"], s["pass_at_cost"]["0.20%"]
    f.append(f"{p0} of {s['ideas']} ideas clear t > 3 even with NO costs ({p20} at the desk's 0.20%): "
             + ("the ideas have no edge before costs; cheaper costs would not rescue them." if p0 == 0 else
                "some edge exists before costs; check whether costs are what kills it."))
    f.append(f"{s['gross_positive']} of {s['ideas']} make money before costs; {s['gross_beats_cost']} make more than the "
             f"0.20% round trip. Median idea: {s['median_gross_pct']:+.3f}% per trade before costs, median hold "
             f"{s['median_hold_min']:.0f} min.")
    for uni, o in sorted(s.get("overlap", {}).items()):
        if o["ideas"] > 1 and o["ideas_per_symbol_day_median"] >= 2:
            f.append(f"{uni}: {o['ideas']} ideas traded only {o['symbol_days']} distinct symbol-days (median "
                     f"{o['ideas_per_symbol_day_median']:.0f} ideas on the same one): they are one sample tested many ways, "
                     "so another idea on the same events adds little.")
    stops = [e for e in s["exits"] if "stop" in str(e["exit"])]
    if stops:
        st = max(stops, key=lambda e: e["trades"])
        share = st["trades"] / max(1, s["trades"])
        quick = st["hold_median_min"] <= 15
        f.append(f"Exit '{st['exit']}' ends {st['trades']} trades ({share:.0%}) at {st['gross_pct']:+.2f}% after a median "
                 f"{st['hold_median_min']:.0f} min" + (": stops that fire within minutes sit inside the normal noise of what "
                                                        "is traded." if quick else "."))
    sides = {bool(r["short"]): r for r in s["by_side"]}
    if True in sides and False in sides:
        f.append(f"Longs {sides[False]['gross_pct']:+.3f}% (t {sides[False]['t_gross']:.1f}), shorts "
                 f"{sides[True]['gross_pct']:+.3f}% (t {sides[True]['t_gross']:.1f}) per trade before costs.")
    best = max(s["by_tod"], key=lambda r: r["t_gross"]) if s["by_tod"] else None
    if best:
        f.append(f"Best entry window: {best['universe']} {best['tod']} at {best['gross_pct']:+.3f}% (t {best['t_gross']:.1f}, "
                 f"{best['trades']} trades)" + (" — still noise-level." if best["t_gross"] < 3 else "."))
    c = s["closest"][0]
    f.append(f"Closest: {c['idea']} ({c['universe']}) {c['gross_pct']:+.3f}% before costs, t {c['t@0.00%']:.2f} with no costs, "
             f"{c['t@0.20%']:.2f} after them, {c['trades']} trades.")
    return f


def table(rows, cols, fmt=None):
    fmt = fmt or {}
    head = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    body = ""
    for r in rows:
        cells = []
        for c in cols:
            v = r.get(c, "")
            cells.append(fmt[c].format(v) if c in fmt and isinstance(v, (int, float)) else str(v))
        body += "| " + " | ".join(cells) + " |\n"
    return head + body


def report(R, s, now):
    lines = [f"# Why the ideas fail: rejection study", "",
             f"Generated {now.astimezone(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')):%Y-%m-%d %H:%M PT} by scripts/rejection_study.py from {s.get('ideas', 0)} ideas' practice "
             f"trade lists ({s.get('trades', 0)} trades). Practice period only; no exam data. Measured, not forecast.", "",
             "## Findings", ""] + [f"- {x}" for x in findings(s)]
    if s.get("ideas"):
        pct = "{:+.3f}"
        lines += ["", "## Ideas passing t > 3 at each round-trip cost", "",
                  table([{"cost": k, "ideas passing": v} for k, v in s["pass_at_cost"].items()], ["cost", "ideas passing"]),
                  "## By universe (pooled trades, before costs)", "",
                  table(s["by_universe"], ["universe", "trades", "gross_pct", "t_gross", "win"],
                        {"gross_pct": pct, "t_gross": "{:.2f}", "win": "{:.0%}"}),
                  "## Exit reasons (pooled)", "",
                  table(s["exits"], ["exit", "trades", "gross_pct", "hold_median_min"], {"gross_pct": "{:+.2f}", "hold_median_min": "{:.0f}"}),
                  "## Entry time of day (pooled, before costs)", "",
                  table(s["by_tod"], ["universe", "tod", "trades", "gross_pct", "t_gross"], {"gross_pct": pct, "t_gross": "{:.2f}"}),
                  "## By year (pooled, before costs)", "",
                  table(s["by_year"], ["universe", "year", "trades", "gross_pct", "t_gross"], {"gross_pct": pct, "t_gross": "{:.2f}"}),
                  "## Every idea (sorted by t with no costs)", "",
                  table(R.sort_values("t@0.00%", ascending=False).to_dict("records"),
                        ["idea", "universe", "trades", "gross_pct", "net_pct", "t@0.00%", "t@0.05%", "t@0.20%", "t_day_gross",
                         "win", "avg_win_pct", "avg_loss_pct", "hold_median_min", "top_exit"],
                        {"gross_pct": pct, "net_pct": pct, "t@0.00%": "{:.2f}", "t@0.05%": "{:.2f}", "t@0.20%": "{:.2f}",
                         "t_day_gross": "{:.2f}", "win": "{:.0%}", "avg_win_pct": "{:+.2f}", "avg_loss_pct": "{:+.2f}",
                         "hold_median_min": "{:.0f}"})]
    lines += ["## For the next ideas", "",
              "- Answer a finding above with a REASON (who is forced to trade, and why that leaves money on the table).",
              "- Not a parameter tweak of a rejected idea: those re-test the same events and only raise the luck bar.",
              "- Every new idea is a trial: it must pass on its own, then the Skeptic, then the one exam run."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    root = ROOT
    R, P = load(root)
    s = summarize(R, P)
    now = dt.datetime.now(dt.timezone.utc)
    out = os.path.join(root, "reports", "rejection_study.md")
    with open(out + ".tmp", "w") as f:
        f.write(report(R, s, now))
    os.replace(out + ".tmp", out)
    with open(os.path.join(root, "reports", "rejection_study.json"), "w") as f:
        json.dump({"generated": now.isoformat(timespec="seconds"), **s}, f, indent=1, default=str)
    print(f"wrote {out}: {s.get('ideas', 0)} ideas, {s.get('trades', 0)} trades")
    return s


if __name__ == "__main__":
    main(sys.argv[1:])
