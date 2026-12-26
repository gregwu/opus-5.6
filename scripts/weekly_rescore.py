"""scripts/weekly_rescore.py: re-score every coded rule on the data the nightly refresh grew. No model, no orders.

    python scripts/weekly_rescore.py [--exam 2026-11-01] [--dry-run]

Each week the exam period (after 2026-11-01) is a week longer, so each rule is scored again:
  - one trial row per rule in reports/trials.csv, notes 'RE-SCORE weekly ... practice trades= t=; exam trades= t= bar='
    (a re-score is a trial: the luck bar counts it), verdict PASS only when BOTH periods pass, else REJECT
  - the champion/challenger gate trend50_funding vs trend50, one more trial row
  - reports/weekly.md with the table; a rule that passes both is marked CANDIDATE for the Skeptic
It never edits playbook.md: promotion is the Skeptic's review and then yours.
Rules with no dataset assigned below are listed as 'unassigned' and not scored (not a trial).
--dry-run prints the report and logs nothing.
Run by the desk manager (scripts/desk_schedule.py), Saturday 13:00 UTC:
  0 13 * * 6 cd /home/greg/git/opus-5.6 && .venv/bin/python scripts/weekly_rescore.py >> logs/weekly_rescore.log 2>&1
"""
import argparse, ast, datetime, glob, os, sys
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from backtests.run import RULES, split_backtest, tstat, luck_bar  # noqa: E402
from backtests import fast_drop as FD  # noqa: E402
from backtests import trials as T  # noqa: E402
from coach.promote import gate  # noqa: E402

# rule -> (kind, data). kind "series": backtests/run.py position rule; "trades": backtests/fast_drop.py
JOBS = {
    "trend50": ("series", "data/ETHUSDT_1h.csv"),
    "snapback": ("series", "data/ETHUSDT_1h.csv"),
    "trend50_funding": ("series", "data/ETHUSDT_1h_funding.csv"),
    "soxx200": ("series", "data/SOXL_SOXX_1d.csv"),
    "fast_drop": ("trades", "data/minute"),
}
GATES = [("trend50", "trend50_funding", "data/ETHUSDT_1h_funding.csv")]
MIN_TRADES = 100


def coded_rules(root=ROOT):
    """Every RULES key in backtests/*.py, read with ast (never executed)."""
    names = set()
    for path in glob.glob(os.path.join(root, "backtests", "*.py")):
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "RULES" for t in node.targets) \
                    and isinstance(node.value, ast.Dict):
                names |= {k.value for k in node.value.keys if isinstance(k, ast.Constant)}
    return sorted(names)


def judge(trades, t, bar):
    return "PASS" if t > bar and trades >= MIN_TRADES else "REJECT"


def score_series(df, fn, exam, trials):
    """{'practice': (trades, t), 'exam': (trades, t), 'bar': bar, 'verdict': PASS/REJECT}."""
    parts = split_backtest(df, fn, exam)
    bar = max(3.0, luck_bar(trials))
    out = {"bar": bar}
    for k in ("practice", "exam"):
        pnl, pos = parts[k]
        out[k] = (int(pos.attrs.get("changes", 0)), float(tstat(pnl)))
    out["verdict"] = "PASS" if all(judge(*out[k], bar) == "PASS" for k in ("practice", "exam")) else "REJECT"
    return out


def score_trades(folder, exam, trials):
    _, res = FD.run(folder, trials, exam)
    bar = max(3.0, luck_bar(trials))
    out = {"bar": bar, "practice": res["PRACTICE (before cutoff)"][:2], "exam": res["EXAM (after cutoff)"][:2]}
    out["verdict"] = "PASS" if all(judge(*out[k], bar) == "PASS" for k in ("practice", "exam")) else "REJECT"
    return out


def note(s, span=""):
    (pn, pt), (en, et) = s["practice"], s["exam"]
    return (f"RE-SCORE weekly{(' ' + span) if span else ''}: practice trades={pn} t={pt:.2f}; "
            f"exam trades={en} t={et:.2f} bar={s['bar']:.2f}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--exam", default="2026-11-01")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    os.chdir(ROOT)
    exam = pd.Timestamp(a.exam)
    t = datetime.datetime.now(datetime.timezone.utc)
    now = t.astimezone(__import__("zoneinfo").ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d %H:%M PT")
    # the log header is the desk's standard (== <ISO UTC>Z): the status page finds runs by it
    print(f"== {t:%Y-%m-%dT%H:%M:%S}Z weekly re-score (exam from {exam.date()}){' DRY RUN' if a.dry_run else ''}")
    n = T.count()
    rows, candidates = [], []
    for rule, (kind, data) in JOBS.items():
        if not os.path.exists(data):
            rows.append((rule, data, None, f"not scored: {data} missing"))
            continue
        n += 1
        try:
            if kind == "series":
                df = pd.read_csv(data, index_col=0, parse_dates=True)
                s = score_series(df, RULES[rule], exam, n)
                span = f"{data} to {df.index[-1]:%Y-%m-%d}"
            else:
                s = score_trades(data, exam, n)
                span = f"{data} ({len(glob.glob(os.path.join(data, '*_1m.csv')))} symbols)"
        except Exception as e:  # a broken rule or file is reported, not silently skipped
            n -= 1
            rows.append((rule, data, None, f"not scored: {type(e).__name__}: {e}"))
            continue
        msg = note(s, span)
        if not a.dry_run:
            T.add(f"RE-SCORE weekly {rule} on {os.path.basename(data)}", by="coach", verdict=s["verdict"], notes=msg)
        if s["verdict"] == "PASS":
            candidates.append(rule)
        rows.append((rule, data, s, msg))
        print(f"{rule}: {s['verdict']} | {msg}")
    gates = []
    for champ, chall, data in GATES:
        if not os.path.exists(data):
            continue
        n += 1
        df = pd.read_csv(data, index_col=0, parse_dates=True)
        c, _ = split_backtest(df, RULES[champ], exam)["exam"]
        h, _ = split_backtest(df, RULES[chall], exam)["exam"]
        g = gate(c, h, n)
        msg = (f"RE-SCORE weekly gate: t={g['t_challenger']:.2f} vs bar {g['luck_bar']:.2f} "
               f"{'PASS' if g['checks'][0] else 'FAIL'}; gain t={g['t_gain_vs_champion']:.2f} "
               f"{'PASS' if g['checks'][1] else 'FAIL'}; DD {g['dd_challenger']*100:.1f}% vs {g['dd_champion']*100:.1f}% "
               f"{'PASS' if g['checks'][2] else 'FAIL'}")
        verdict = "PROMOTED" if g["promoted"] else "REJECTED"
        if not a.dry_run:
            T.add(f"RE-SCORE weekly challenger {chall} vs {champ}", area="entries", by="coach", verdict=verdict, notes=msg)
        gates.append((champ, chall, verdict, msg))
        print(f"gate {chall} vs {champ}: {verdict} | {msg}")
    unassigned = [r for r in coded_rules() if r not in JOBS]

    md = ["# Weekly re-score", "", f"Run: {now} · exam from {exam.date()} · trials logged after this run: "
          f"{n if not a.dry_run else str(T.count()) + ' (dry run, nothing logged)'}", "",
          "| Rule | Data | Practice trades / t | Exam trades / t | Bar | Verdict |", "|---|---|---|---|---|---|"]
    for rule, data, s, msg in rows:
        if s is None:
            md.append(f"| {rule} | `{data}` | - | - | - | {msg} |")
        else:
            v = "**CANDIDATE** (Skeptic review)" if s["verdict"] == "PASS" else "REJECT"
            md.append(f"| {rule} | `{data}` | {s['practice'][0]} / {s['practice'][1]:.2f} | "
                      f"{s['exam'][0]} / {s['exam'][1]:.2f} | {s['bar']:.2f} | {v} |")
    md += ["", "## Gate", ""] + [f"- {chall} vs {champ}: **{v}** · {m}" for champ, chall, v, m in gates]
    md += ["", "## Unassigned", "", ("Coded rules with no dataset in scripts/weekly_rescore.py JOBS: "
                                      + ", ".join(f"`{r}`" for r in unassigned)) if unassigned else "None."]
    md += ["", "## Next", "", (f"CANDIDATE: {', '.join(candidates)}. Run the Skeptic on it; only then may the Coach "
                                "write `Champion: <rule>` in playbook.md (the paper loop and Coach follow that line).")
           if candidates else "No rule passed both periods. The paper loop keeps the demo rule."]
    text = "\n".join(md) + "\n"
    if a.dry_run:
        print(text)
    else:
        with open(os.path.join(ROOT, "reports", "weekly.md"), "w", encoding="utf-8") as f:
            f.write(text)
        print("wrote reports/weekly.md")
    return rows, gates, candidates


if __name__ == "__main__":
    main()
