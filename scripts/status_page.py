"""scripts/status_page.py: one static, read-only HTML page with the desk's status. No server, no buttons.

    python scripts/status_page.py                  # writes reports/status.html
    python -m http.server 8765 --bind 127.0.0.1 -d reports    # optional: view at http://127.0.0.1:8765/status.html

Reads only local files and two localhost health endpoints. Every piece of text that came from a file or an
agent is HTML-escaped (journal entries and lessons are model output). Cron regenerates it every 10 minutes.
"""
import argparse, csv, datetime as dt, glob, html, json, os, re, sys, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
UTC = dt.timezone.utc

# Cron schedules in UTC (this box's vixie-cron ignores CRON_TZ). Weekdays only. (minute, hours)
SCHEDULES = {
    "SOXL paper step": {"log": "logs/soxl_paper.log", "slots": [(35, range(14, 21)), (5, (20, 21))]},
    "Nightly Coach": {"log": "logs/nightly_coach.log", "slots": [(30, (21,))]},
}
GRACE = dt.timedelta(minutes=10)
SERVERS = [("vLLM (Qwen) :8000", "http://127.0.0.1:8000/v1/models"),
           ("llama.cpp (Loyal) :8080", "http://127.0.0.1:8080/health")]
RUN_HEADER = re.compile(r"^== (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z")


# ---- pure helpers (tested) ----------------------------------------------------------------------
def last_expected(now, slots):
    """Most recent scheduled weekday slot at or before now - GRACE, or None if none in the last 8 days."""
    t = now - GRACE
    for back in range(0, 8 * 24 * 60):
        c = (t - dt.timedelta(minutes=back)).replace(second=0, microsecond=0)
        if c.weekday() < 5 and any(c.minute == m and c.hour in hrs for m, hrs in slots):
            return c
    return None


def log_runs(text):
    """Split a cron log into runs: [(start datetime UTC, [lines])], oldest first."""
    runs = []
    for line in text.splitlines():
        m = RUN_HEADER.match(line)
        if m:
            runs.append((dt.datetime.fromisoformat(m.group(1)).replace(tzinfo=UTC), [line]))
        elif runs:
            runs[-1][1].append(line)
    return runs


def job_health(now, slots, runs):
    """('OK'|'LATE'|'NEVER RAN', last run time, expected time)."""
    exp = last_expected(now, slots)
    last = runs[-1][0] if runs else None
    if last is None:
        return "NEVER RAN", None, exp
    if exp is not None and last < exp - dt.timedelta(minutes=1):
        return "LATE", last, exp
    return "OK", last, exp


# ---- readers --------------------------------------------------------------------------------------
def read(rel):
    p = os.path.join(ROOT, rel)
    return open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""


def rows(rel):
    p = os.path.join(ROOT, rel)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def probe(url):
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            body = json.loads(r.read() or b"{}")
        if "data" in body:
            return "UP", ", ".join(m.get("id", "?") for m in body["data"])
        return "UP", body.get("status", "")
    except Exception as e:  # down, loading, or refused: all mean "not serving"
        return "DOWN", type(e).__name__


def md_table_rows(text):
    """Data rows of the last markdown table in text (skips header, separator and the shipped placeholder)."""
    out = []
    for line in text.splitlines():
        if line.startswith("|") and not re.match(r"^\|[\s:|-]+\|$", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            out.append(cells)
    return [r for r in out[1:] if r and r[0] not in ("–", "-", "#", "Date")]


# ---- page -----------------------------------------------------------------------------------------
E = html.escape


def badge(s):
    color = {"OK": "#1a7f37", "UP": "#1a7f37", "PASS": "#1a7f37", "PROMOTED": "#1a7f37",
             "LATE": "#b35900", "PAPER": "#555"}.get(s, "#b42318")
    return f'<span class="b" style="background:{color}">{E(s)}</span>'


def table(head, body):
    h = "".join(f"<th>{E(c)}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body)
    return f"<table><tr>{h}</tr>{b or '<tr><td colspan=99>none</td></tr>'}</table>"


def fmt(t):
    return t.strftime("%a %Y-%m-%d %H:%M UTC") if t else "–"


def build(now):
    from backtests.run import luck_bar  # imported late so the pure helpers test without scipy
    out, warnings = [], []

    # health
    hrows = []
    for name, cfg in SCHEDULES.items():
        runs = log_runs(read(cfg["log"]))
        state, last, exp = job_health(now, cfg["slots"], runs)
        if state != "OK":
            warnings.append(f"{name}: {state} (last run {fmt(last)}, expected by {fmt(exp)})")
        outcome = E(runs[-1][1][-1]) if runs and len(runs[-1][1]) > 1 else "–"
        hrows.append([E(name), badge(state), fmt(last), fmt(exp), f"<code>{outcome}</code>"])
    for name, url in SERVERS:
        state, info = probe(url)
        hrows.append([E(name), badge(state), "", "", f"<code>{E(info)}</code>"])
    out.append("<h2>Health</h2>" + table(["Part", "Status", "Last run", "Expected by", "Last outcome"], hrows))

    # paper account
    st = json.loads(read("reports/paper_state_SOXL.json") or "{}")
    trades = rows("reports/paper_trades_SOXL.csv")
    if st:
        px = rows("data/SOXL_1h_rth.csv")
        newest = px[-1]["time"] if px else None
        mark = float(px[-1]["close"]) if px else (st.get("entry") or 0)
        eq = st["cash"] + st["units"] * mark
        dd = eq / st["peak"] - 1 if st.get("peak") else 0
        pos = (f"{st['units']:.4f} SOXL @ ${st['entry']:.2f}, stop ${st['stop']:.2f}, opened {E(str(st.get('opened_at')))}"
               f" · last close ${mark:.2f}" if st.get("units") else "flat")
        last_bar = st.get("last_heartbeat")
        if newest and last_bar and newest > last_bar:
            warnings.append(f"Paper loop is behind: last bar handled {last_bar}, newest bar in data {newest}")
        out.append("<h2>SOXL paper account</h2>" + table(["Equity (at last close)", "Peak", "Drawdown", "Position",
                   "Last bar handled", "Newest bar in data"],
                   [[f"${eq:,.2f}", f"${st['peak']:,.2f}", f"{dd:.2%}", pos, E(str(last_bar)), E(str(newest))]]))
    tb = [[E(t["closed_at"]), f"${float(t['expected_fill']):.2f}", f"${float(t['actual_fill']):.2f}",
           f"${float(t['pnl_usd']):+.2f}", f"{float(t['pnl_r']):+.3f}"] for t in trades[-10:][::-1]]
    out.append("<h3>Last closed trades</h3>" + table(["Closed (bar, UTC)", "Entry", "Exit", "P&L", "R"], tb)
               + f"<p class=m>{len(trades)} closed in total · total P&amp;L "
               f"${sum(float(t['pnl_usd']) for t in trades):+.2f}</p>")

    # research loop
    tr = rows("reports/trials.csv")
    n = len(tr)
    rb = [[E(t["trial"]), E(t["timestamp_utc"][:10]), E(t["idea"]), E(t["by"]), badge(t["verdict"])] for t in tr[-10:][::-1]]
    plays = md_table_rows(read("playbook.md"))
    out.append(f"<h2>Research loop</h2><p>{n} trials logged · pass bar t &gt; {max(3.0, luck_bar(n + 1)):.2f} for the "
               f"next idea · playbook rules: {len(plays)}</p>" + table(["#", "Date", "Idea", "By", "Verdict"], rb))

    # coach
    journals = sorted(glob.glob(os.path.join(ROOT, "journal", "????-??-??.md")))
    if journals:
        out.append(f"<h2>Coach</h2><h3>Latest journal: {E(os.path.basename(journals[-1]))}</h3>"
                   f"<pre>{E(open(journals[-1], encoding='utf-8').read())}</pre>")
    else:
        out.append("<h2>Coach</h2><p>No journal entries yet.</p>")
    lessons = md_table_rows(read("lessons.md"))
    out.append("<h3>Lessons</h3>" + table(["Date", "Lesson", "Evidence", "Tested", "Won"],
                                           [[E(c) for c in r[:5]] for r in lessons[::-1]]))
    for _, lines in log_runs(read("logs/nightly_coach.log"))[-5:]:
        for l in lines:
            if l.startswith("rejected:") or "failed" in l:
                warnings.append(f"Nightly Coach: {l}")

    # agent runs
    ar = rows("logs/agent_runs.csv")
    ab = [[E(r["started_utc"]), E(r["role"]), E(r["model"]), badge("OK" if r["exit"] == "0" else f"exit {r['exit']}"),
           f"{int(r['seconds']) // 60}m{int(r['seconds']) % 60:02d}s", E(r["files_changed"]),
           f"<code>{E(r['transcript'])}</code>"] for r in ar[-10:][::-1]]
    out.append("<h2>Local agent runs</h2>" + table(["Started", "Role", "Model", "Result", "Took", "Files changed",
                                                    "Transcript"], ab))

    warn = ("<div class=w><b>Needs attention</b><ul>" + "".join(f"<li>{E(w)}</li>" for w in warnings) + "</ul></div>"
            if warnings else "<div class=ok>All scheduled parts ran on time.</div>")
    css = ("body{font:14px/1.45 system-ui,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1f2328}"
           "table{border-collapse:collapse;width:100%;margin:6px 0 14px}th,td{border-bottom:1px solid #d0d7de;"
           "padding:5px 8px;text-align:left;vertical-align:top}th{background:#f6f8fa}code,pre{font-size:12px}"
           "pre{background:#f6f8fa;padding:10px;white-space:pre-wrap}.b{color:#fff;border-radius:4px;padding:1px 6px;"
           "font-size:12px}.w{background:#fff4e5;border:1px solid #b35900;padding:8px 12px}.ok{background:#e6f4ea;"
           "border:1px solid #1a7f37;padding:8px 12px}.m{color:#57606a}")
    return (f"<!doctype html><html><head><meta charset=utf-8><meta http-equiv=refresh content=300>"
            f"<title>Desk status</title><style>{css}</style></head><body><h1>Desk status</h1>"
            f"<p class=m>Generated {fmt(now)} · paper trading only · read-only page · <a href=flow>system flow diagram</a></p>{warn}{''.join(out)}</body></html>")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "status.html"))
    a = ap.parse_args(argv)
    page = build(dt.datetime.now(UTC))
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(page)
    os.replace(tmp, a.out)  # never serve a half-written page
    print("wrote", a.out)


if __name__ == "__main__":
    main()
