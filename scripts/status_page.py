"""scripts/status_page.py: one static, read-only HTML page with the desk's status. No server, no buttons.

    python scripts/status_page.py                  # writes reports/status.html
    python -m http.server 8765 --bind 127.0.0.1 -d reports    # optional: view at http://127.0.0.1:8765/status.html

Reads only local files and two localhost health endpoints. Every piece of text that came from a file or an
agent is HTML-escaped (journal entries and lessons are model output). The desk manager regenerates it every 10 minutes (desk_schedule.py) and its Running now section every minute.
"""
import argparse, ast, csv, io, urllib.parse, datetime as dt, glob, html, json, os, re, sys, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
UTC = dt.timezone.utc
from zoneinfo import ZoneInfo  # noqa: E402
PT = ZoneInfo("America/Los_Angeles")   # every time on the page is shown in Pacific time; files keep UTC


def pt(t):
    """A datetime (aware, or naive = UTC) in Pacific time."""
    return (t if t.tzinfo else t.replace(tzinfo=UTC)).astimezone(PT)


def pt_text(s, fmt="%Y-%m-%d %H:%M"):
    """A stored UTC time string ('2026-12-26T18:46:42Z', '...+00:00', '2026-12-26 18:46') shown in Pacific time,
    or the string itself when it is not a time."""
    try:
        return f"{pt(dt.datetime.fromisoformat(str(s).strip().replace('Z', '').replace(' ', 'T'))):{fmt}} PT"
    except ValueError:
        return str(s)

# The desk's timed jobs, in UTC, from scripts/desk_schedule.py (the desk manager runs them; no cron).
# "since": when the job's schedule went in (UTC); a slot before it was never due, so a job that has not run yet
# shows WAITING instead of NEVER RAN.
import desk_schedule  # noqa: E402  (same folder)
WEEKDAYS = range(5)
SINCE = {"nightly_coach": "2026-12-25T19:20", "nightly_refresh": "2026-12-25T21:30", "minute_cache": "2026-12-26T00:00",
         "weekly_rescore": "2026-12-25T21:30", "scout_weekly": "2026-12-25T21:30"}
SCHEDULES = {j["name"]: {"log": j["log"], "slots": j["slots"], "days": j["days"],
                         **({"since": SINCE[k]} if k in SINCE else {})}
             for k, j in desk_schedule.JOBS.items() if k != "status_page"}
GRACE = dt.timedelta(minutes=10)
# The local model servers the agents use. (Loyal on :8080 was dropped 2026-12-25 after losing to Qwen.)
SERVERS = [("vLLM (Qwen) :8000", "http://127.0.0.1:8000/v1/models")]
DESK_EXPORT = os.environ.get("DESK_EXPORT", "/home/greg/git/rustish-desk-export/trading-platform/target/release/desk_export")
RUN_HEADER = re.compile(r"^== (\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?)(?:Z| UTC)")   # also the re-score's old '== 2026-12-26 13:00 UTC'


# ---- pure helpers (tested) ----------------------------------------------------------------------
def last_expected(now, slots, days=WEEKDAYS):
    """Most recent scheduled slot (on `days`) at or before now - GRACE, or None if none in the last 8 days."""
    t = now - GRACE
    for back in range(0, 8 * 24 * 60):
        c = (t - dt.timedelta(minutes=back)).replace(second=0, microsecond=0)
        if c.weekday() in days and any(c.minute == m and c.hour in hrs for m, hrs in slots):
            return c
    return None


def log_runs(text):
    """Split a job log into runs: [(start datetime UTC, [lines])], oldest first."""
    runs = []
    for line in text.splitlines():
        m = RUN_HEADER.match(line)
        if m:
            runs.append((dt.datetime.fromisoformat(m.group(1)).replace(tzinfo=UTC), [line]))
        elif runs:
            runs[-1][1].append(line)
    return runs


def job_health(now, slots, runs, days=WEEKDAYS, since=None):
    """('OK'|'LATE'|'NEVER RAN'|'WAITING', last run time, expected time). WAITING: no run yet and no slot due
    since the job was installed (`since`, an aware datetime)."""
    exp = last_expected(now, slots, days)
    last = runs[-1][0] if runs else None
    if last is None:
        if since is not None and (exp is None or exp < since):
            return "WAITING", None, exp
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


def rule_catalog(src):
    """Rules registered in backtests/run.py's RULES dict, read with ast (the file is never executed):
    [{name, doc, code}] in RULES order."""
    tree = ast.parse(src)
    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    out = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "RULES" for t in node.targets) \
                and isinstance(node.value, ast.Dict):
            for k, v in zip(node.value.keys, node.value.values):
                fn = funcs.get(getattr(v, "id", ""))
                if isinstance(k, ast.Constant) and fn:
                    out.append({"name": k.value, "doc": ast.get_docstring(fn) or "",
                                "code": ast.get_source_segment(src, fn) or ""})
    return out


def engine_catalog(root):
    """Frozen rustish lab specs (backtests/engine_specs/*.json) as rules: [{name, doc, code}]. They are 'coded':
    rustish's simulator runs them as-is (desk_export), no Python rule exists for them."""
    out = []
    for path in sorted(glob.glob(os.path.join(root, "backtests", "engine_specs", "*.json"))):
        try:
            with open(path, encoding="utf-8") as f:
                spec = json.load(f)
        except (OSError, ValueError):
            continue
        out.append({"name": os.path.splitext(os.path.basename(path))[0],
                    "doc": f"rustish {spec.get('strategy', '?')} spec: {spec.get('description') or 'no description'}",
                    "code": json.dumps(spec, indent=1)})
    return out


def engine_rows(ideas):
    """Intraday (engine) ideas from the manager's state as table cells, most advanced first. Pure (tested)."""
    order = ["CANDIDATE", "accepted", "practice_pass", "coded", "exam_reject", "skeptic_rejected", "practice_reject",
             "exam_unclean", "score_failed", "skeptic_failed", "changed_after_review", "exam_done", "parked"]
    rank = lambda st: order.index(st) if st in order else len(order)
    out = []
    for name, i in sorted(((n, i) for n, i in ideas.items() if i.get("data") == "engine"),
                          key=lambda x: (rank(x[1]["stage"]), x[0])):
        cell = []
        for part in ("practice", "exam"):
            r = i.get(part) or {}
            if "trades" in r:
                cell.append(f"{r['trades']} trades, t {r['t']:+.2f}, daily t {r.get('t_daily', float('nan')):+.2f}, "
                            f"{r.get('mean_net', 0) * 100:+.3f}%/trade net, {r.get('missing_months', '?')} months missing, "
                            f"{r.get('overnight', '?')} overnight, {r.get('after_hours', '?')} after-hours")
            elif r.get("error"):
                cell.append("error: " + str(r["error"])[:80])
            else:
                cell.append("not measured")
        out.append([name, i.get("universe", "?"), i["stage"], cell[0], cell[1]])
    return out


AGENT_PROC = re.compile(r"^\S*bash \S*scripts/local_agent\.sh \w+")   # the script itself, not a command that names it


STEP_LIMIT_MIN = {"quant": 60, "skeptic": 60, "scout": 60, "repair": 60, "ideas agent": 60, "director": 60, "practice": 240, "exam": 240}   # the manager's own timeouts


def manager_health(now, beat, unit_state, current, running=()):
    """(status, warning or None) for the desk manager. Pure (tested).
    beat: last heartbeat (datetime) or None; unit_state: systemd ActiveState; current: the step in progress or None;
    running: the agent jobs in parallel slots (each checked against its time limit too)."""
    if unit_state == "deactivating":
        return "STOPPING", None   # a restart or stop was asked for: it finishes its current step first
    if beat is None or now - beat >= dt.timedelta(minutes=30):
        return "DOWN", f"Desk manager: no heartbeat since {fmt(beat)} (systemd: {unit_state or 'unknown'})"
    for job in ([current] if current else []) + list(running or []):
        mins = (now - dt.datetime.fromisoformat(job["since"])).total_seconds() / 60
        limit = STEP_LIMIT_MIN.get(job["action"])
        if limit and mins > limit + 10:
            return "STUCK", (f"Desk manager: step {job['action']} · {job['name']} has run {mins:.0f} min, "
                             f"over its {limit}-minute limit")
    return "OK", None


def fill_progress(log_text):
    """(done, total, current spec) of the LAST run in a fill_minute_cache.sh log (the nightly log appends). Pure."""
    log_text = (log_text or "")
    k = log_text.rfind("\nfilling ")
    log_text = log_text[k + 1:] if k >= 0 else log_text
    m = re.search(r"for (\d+) specs", log_text)
    lines = [l for l in (log_text or "").splitlines() if l.startswith("-- ")]
    done = sum(1 for l in lines if "{" in l or "FAILED" in l)
    current = lines[-1].split()[1] if lines and "{" not in lines[-1] and "FAILED" not in lines[-1] else ""
    return done, int(m.group(1)) if m else 0, current


def typical_secs(agent_runs_csv, last=20):
    """{role: median seconds} of each role's last `last` successful local-agent runs (logs/agent_runs.csv)."""
    by = {}
    for r in csv.DictReader(io.StringIO(agent_runs_csv or "")):
        try:
            if r["exit"] == "0":
                by.setdefault(r["role"], []).append(int(r["seconds"]))
        except (KeyError, ValueError):
            continue
    out = {}
    for role, xs in by.items():
        xs = sorted(xs[-last:])
        out[role] = xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) // 2
    return out


def eta(now, started, typical):
    """Estimated finish from a start time and a typical length (seconds); None = not measured."""
    if typical is None:
        return "not measured"
    end = started + dt.timedelta(seconds=typical)
    tip = f"typical {hm(typical / 60)}"
    if end <= now:
        return f"overdue ({tip})"
    return f"~{left_min(now, end)} left ({tip})"


def hm(minutes):
    """2 h 25 min · 40 min · 3 h · 25 s (under a minute)"""
    if minutes < 1:
        return f"{max(0, int(minutes * 60))} s"
    h, m = divmod(round(minutes), 60)
    return f"{h} h {m} min" if h and m else f"{h} h" if h else f"{m} min"


def left_min(now, end):
    return hm((end - now).total_seconds() / 60)


def running_now(now, state, procs, fill_lock_pid_alive, fill_log, typical=None, fill_started=None):
    """Rows [what, detail, running for, estimated finish] for work in progress. Pure: process list and files
    are passed in. procs: [(pid, elapsed_seconds, args)]. typical: {agent role: median seconds}.
    fill_started: when the minute-cache fill began (its lock file's time)."""
    typical = typical or {}
    rows = []
    cur = state.get("current")
    pace = state.get("pace")
    if not cur and not state.get("running") and pace:   # between passes: say whether the manager is busy or idle, and when it looks again
        nxt = dt.datetime.fromisoformat(pace["next"])
        left = (nxt - now).total_seconds()
        when = "any moment" if left <= 5 else f"in ~{hm(left / 60)}" if left >= 60 else f"in ~{int(left)} s"
        rows.append(["Desk manager", "busy: between steps" if pace.get("busy") else "idle: nothing to do right now",
                     "", f"next pass {when}"])
    if cur:
        since = dt.datetime.fromisoformat(cur["since"])
        rows.append(["Desk manager step", f"{cur['action']} · {cur['name']}",
                     f"{pt(since):%H:%M:%S} PT ({hm((now - since).total_seconds() / 60)})",
                     eta(now, since, typical.get(cur["action"]))])   # quant / skeptic: the agent's typical run
    jobs = {}
    for j in state.get("running") or []:   # agent jobs in parallel slots (one row per job; copies share a row)
        jobs.setdefault((j["action"], j["name"], j["since"]), []).append(j["slot"])
    for (action, name, since_s), slots in jobs.items():
        since = dt.datetime.fromisoformat(since_s)
        who = {"quant": "code", "ideas agent": "ideas agent"}.get(action, action)
        rows.append([f"Agent slot{'s' if len(slots) > 1 else ''} {', '.join(map(str, slots))}",
                     f"{who} · {name}" + (f" · {len(slots)} copies in parallel" if len(slots) > 1 else ""),
                     f"{pt(since):%H:%M:%S} PT ({hm((now - since).total_seconds() / 60)})",
                     eta(now, since, typical.get(name if action == "ideas agent" else action))])
    for pid, secs, args in procs:
        started = now - dt.timedelta(seconds=secs)
        if AGENT_PROC.match(args):
            parts = args.split("local_agent.sh", 1)[1].split()
            role = os.path.basename(parts[0])[:-3] if parts and parts[0].endswith(".md") else (parts[0] if parts else "?")
            idea = re.search(r"ideas/([a-z0-9_]+)\.md|reviews/([a-z0-9_]+)\.md", args)
            rows.append([f"Local agent ({role})", (idea.group(1) or idea.group(2)) if idea else "", hm(secs / 60),
                         eta(now, started, typical.get(role))])
        elif args.split()[0].endswith("/desk_export"):
            spec = re.search(r"--spec \S*?([A-Za-z0-9_.-]+)\.json", args)
            uni = re.search(r"--universe (\S+)", args)
            fill = "--prefetch-only" in args
            name = spec.group(1) if spec else "?"
            if name == "spec" and cur:   # the manager's container always mounts the spec as /desk/spec.json
                name = cur["name"]
            rows.append([f"rustish engine ({'cache fill' if fill else 'engine run'})",
                         f"{name} · {uni.group(1) if uni else '?'}", hm(secs / 60),
                         "one spec of the fill below" if fill else "not measured"])
    ev = (state.get("events") or [])[-1:]
    if ev and (cur or pace or state.get("running")):   # the manager's latest finished step or event, e.g. a score and its verdict
        m = re.match(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}(?::\d{2})?)Z (.*)", ev[0])
        if m:
            t = dt.datetime.fromisoformat(m.group(1)).replace(tzinfo=dt.timezone.utc)
            text = m.group(2)
            rows.append(["Last done", text if len(text) <= 160 else text[:157] + "…",
                         f"{hm(max(0.0, (now - t).total_seconds()) / 60)} ago", ""])
    if fill_lock_pid_alive:
        done, total, current = fill_progress(fill_log)
        if fill_started and done >= 3 and total:
            el = (now - fill_started).total_seconds()
            end = fill_started + dt.timedelta(seconds=el * total / done)
            est = f"~{left_min(now, end)} left (rough: {done} of {total} specs at the pace so far; specs differ a lot in size)"
        else:
            est = f"not measured yet (needs 3 specs done, {done} so far)"
        rows.append(["Minute-cache fill", f"{done} of {total} specs done" + (f", now {current}" if current else "")
                     + " · intraday scoring waits for it",
                     hm((now - fill_started).total_seconds() / 60) if fill_started else "", est])
    return rows


RUN_START, RUN_END = "<!--running-->", "<!--/running-->"
# Re-fetches this same page every 15 s and swaps in the sections that change between full reloads (the meta refresh
# is 5 minutes): the warnings (blockers appear and clear as the manager reports), Health, Machine and Running now.
LIVE_IDS = ("gen", "attention", "health", "machine", "running")
LIVE_JS = ("<script>setInterval(async()=>{try{const r=await fetch(location.href.split('#')[0],{cache:'no-store'});"
           "if(!r.ok)return;const d=new DOMParser().parseFromString(await r.text(),'text/html');"
           "for(const id of " + json.dumps(list(LIVE_IDS)) + "){const n=d.getElementById(id),o=document.getElementById(id);"
           "if(n&&o)o.replaceWith(n)}}catch(e){}},15000)</script>")


# what the desk is doing -> boxes of opus/system-flow.html (its NODES ids), so the chart can light them up
LIVE_NODES = {"quant": ["quant", "coder", "slots"], "repair": ["coder", "slots"], "skeptic": ["skeptic", "slots"],
              "early review": ["skeptic", "services", "slots"], "director": ["director", "slots"],
              "ensemble turn": ["ens", "analyst", "slots", "board"], "ideas agent": ["analyst", "slots"],
              "scout": ["scout", "slots"], "practice": ["score", "trials"], "exam": ["examrun", "trials"]}
AGENT_BOXES = ["sandbox", "hermes", "vllm", "allow"]   # every agent run goes through these


def live_nodes(now, state, procs, filling):
    """{node id: [lines]} for the flow chart: which boxes are working right now and on what. Pure."""
    out = {}
    add = lambda ids, line: [out.setdefault(i, []).append(line) for i in ids]   # noqa: E731
    cur, pace = state.get("current"), state.get("pace")
    if cur:
        since = dt.datetime.fromisoformat(cur["since"])
        what = f"{cur['action']} · {cur['name']} (since {pt(since):%H:%M} PT, {hm((now - since).total_seconds() / 60)})"
        add(["manager"], "step: " + what)
        add(LIVE_NODES.get(cur["action"], []), what)
    elif pace:
        add(["manager"], "busy: between steps" if pace.get("busy") else "idle: nothing to do right now")
    for j in state.get("running") or []:
        since = dt.datetime.fromisoformat(j["since"])
        what = f"{j['action']} · {j['name']} on slot {j['slot']} (since {pt(since):%H:%M} PT, {hm((now - since).total_seconds() / 60)})"
        add(LIVE_NODES.get(j["action"], ["slots"]) + AGENT_BOXES, what)
    for pid, secs, args in procs:
        if args.split()[0].endswith("/desk_export"):
            spec = re.search(r"--spec \S*?([A-Za-z0-9_.-]+)\.json", args)
            add(["dexport"], f"{'cache fill' if '--prefetch-only' in args else 'engine run'}"
                             f" {spec.group(1) if spec else '?'} ({hm(secs / 60)})")
    if filling:
        add(["dexport"], "minute-cache fill running")
    return out


def live_json(now, state, procs, filling):
    """The chart's feed, inside the Running now markers: refreshed with them every minute."""
    nodes = live_nodes(now, state, procs, filling)
    agents = len(state.get("running") or [])
    data = {"updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "agents": agents, "nodes": nodes,
            "summary": (f"{agents} agent run{'s' if agents != 1 else ''}" + (f", step: {state['current']['action']}"
                        f" · {state['current']['name']}" if state.get("current") else "")) if nodes else "nothing running"}
    return f'<script type="application/json" id="live-json">{json.dumps(data).replace("</", "<\\/")}</script>'


def running_section(now):
    """The Running now section, between markers so splice_running() can swap it in place."""
    import subprocess
    try:
        ps = subprocess.run(["ps", "-eo", "pid=,etimes=,args="], capture_output=True, text=True, timeout=10).stdout
        procs = [(int(a), int(b), c) for a, b, c in (l.strip().split(None, 2) for l in ps.splitlines() if l.strip().count(" ") >= 2)]
    except Exception:
        procs = []
    procs = [p for p in procs if AGENT_PROC.match(p[2]) or p[2].split()[0].endswith("/desk_export")]
    try:
        os.kill(int(read("logs/minute_cache_fill.lock").strip()), 0)
        filling = True
    except (OSError, ValueError):
        filling = False
    logs = [p for p in ("logs/fill_minute_cache_practice.log", "logs/fill_minute_cache.log") if os.path.exists(os.path.join(ROOT, p))]
    fill_log = read(max(logs, key=lambda p: os.path.getmtime(os.path.join(ROOT, p)))) if logs else ""   # the fill running now
    lock = os.path.join(ROOT, "logs", "minute_cache_fill.lock")
    started = dt.datetime.fromtimestamp(os.path.getmtime(lock), UTC) if filling and os.path.exists(lock) else None
    state = json.loads(read("reports/manager_state.json") or "{}")
    rn = running_now(now, state, procs, filling, fill_log, typical_secs(read("logs/agent_runs.csv")), started)
    body = (table(["What", "Detail", "Running for", "Estimated finish"], [[E(c) for c in r] for r in rn])
            if rn else "<p class=m>Nothing running.</p>")
    return (f"{RUN_START}<section id=running><h2>Running now</h2>"
            f"<p class=m>Updated {pt(now):%H:%M:%S} PT · refreshes itself at every manager step and every minute</p>{body}"
            f"{live_json(now, state, procs, filling)}</section>{RUN_END}")


def splice_running(page, section):
    """Replace the marked Running now section of a built page; None if the page has no markers."""
    i, j = page.find(RUN_START), page.find(RUN_END)
    if i < 0 or j < i:
        return None
    return page[:i] + section + page[j + len(RUN_END):]


MACH_START, MACH_END = "<!--machine-->", "<!--/machine-->"
MACH_STALE = 120   # seconds: the resource watch samples every 10 s (2 s when memory is low); older means it stopped


def sample_temp(s):
    """The hottest of the GPU and the thermal zones in one resource sample, or None."""
    t = [v for v in ((s.get("gpu") or {}).get("temp"), s.get("thermal_max")) if isinstance(v, (int, float))]
    return max(t) if t else None


TEMP_CRIT = 104   # degrees C: the thermal zones' critical trip point, the right end of the temperature meter


def meter(frac, level="ok", ticks=(), peak=None, title=""):
    """A thin progress bar: fill to frac (0..1), status level ok/warn/bad, ticks [(frac, label, colour)] for limits,
    peak = today's worst as a faint marker. Plain HTML so the page needs no script."""
    pc = lambda f: f"{max(0.0, min(1.0, f)) * 100:.1f}%"
    fill = {"ok": "#58a6ff", "warn": "#d29922", "bad": "#f85149"}[level]
    marks = "".join(f'<i class=mk style="left:{pc(f)};background:{c}" title="{E(t)}"></i>' for f, t, c in ticks)
    if peak is not None:
        marks += f'<i class=pk style="left:{pc(peak)}" title="today\'s worst"></i>'
    return (f'<div class=mt title="{E(title)}"><div class=mf style="width:{pc(frac)};background:{fill}"></div>'
            f"{marks}</div>")


def machine_summary(samples, hold, now, events=(), swap_total_gb=None, disk_total_gb=None):
    """The resource watch's report from its samples for one UTC day (oldest first), the hold file's text (None: no
    hold) and its board events [(at, body)], newest last. -> (state, headline, rows, events); each row is
    [measure, now, today, limit, meter_html or ""]. Pure: tests feed it (the totals come from the caller)."""
    import resource_watch as RW
    if not samples:
        return "STOPPED", "no resource samples: is the resource-watch service running?", [], list(events)
    last, first = samples[-1], samples[0]
    at = dt.datetime.fromisoformat(last["at"])
    age = (now - at).total_seconds()
    # oom_kill is the kernel's count since boot; older samples lack it, so count from the first sample that has it.
    base = next((x for x in samples if isinstance(x.get("oom_kill"), int)), None)
    kills = last["oom_kill"] - base["oom_kill"] if base and isinstance(last.get("oom_kill"), int) else None
    first = base or first
    avail = [x["avail_gb"] for x in samples if isinstance(x.get("avail_gb"), (int, float))]
    temps = [t for t in map(sample_temp, samples) if t is not None]
    swap = [x["swap_used_gb"] for x in samples if isinstance(x.get("swap_used_gb"), (int, float))]
    since = f"{pt(dt.datetime.fromisoformat(first['at'])):%b %-d %-I:%M %p} PT"
    gb = lambda v: "–" if v is None else f"{v:.1f} GB"
    now_t = sample_temp(last)
    low_at = next((x for x in samples if x.get("avail_gb") == min(avail)), None) if avail else None
    hot_at = next((x for x in samples if sample_temp(x) == max(temps)), None) if temps else None
    when = lambda x: f" at {pt(dt.datetime.fromisoformat(x['at'])):%-I:%M %p} PT" if x else ""
    rows = [
        ["Free memory", f"{gb(last.get('avail_gb'))} of {gb(last.get('total_gb'))}",
         f"lowest {gb(min(avail)) if avail else '–'}{when(low_at)}", f"hold under {RW.HOLD_GB} GB, kill under {RW.KILL_GB} GB"],
        ["Swap in use", gb(last.get("swap_used_gb")) + (f" of {swap_total_gb:.0f} GB" if swap_total_gb else ""),
         f"most {gb(max(swap)) if swap else '–'}", ""],
        ["Hottest (GPU or zone)", "–" if now_t is None else f"{now_t:.0f} °C",
         f"hottest {max(temps):.0f} °C{when(hot_at)}" if temps else "–", f"hold at {RW.TEMP_HOLD} °C"],
        ["Free disk", "–" if last.get("disk_free_gb") is None else f"{last['disk_free_gb']:,.0f} GB"
         + (f" of {disk_total_gb:,.0f} GB" if disk_total_gb else ""), "",
         f"hold under {RW.DISK_HOLD_GB} GB"],
        ["OOM kills (kernel)", "–" if kills is None else str(kills), f"since {since}", "earlyoom and the kernel"],
        ["Desk agents running", str(last.get("agents", "–")), "", ""],
    ]
    bars = {}
    tot, av = last.get("total_gb"), last.get("avail_gb")
    if tot and av is not None:
        used = lambda free: (tot - free) / tot
        bars["Free memory"] = meter(
            used(av), "bad" if av < RW.HOLD_GB else "warn" if av < RW.FAST_GB else "ok",
            [(used(RW.HOLD_GB), f"hold: {RW.HOLD_GB} GB free", "#8b949e"), (used(RW.KILL_GB), f"kill: {RW.KILL_GB} GB free", "#f85149")],
            used(min(avail)) if avail else None, f"{tot - av:.1f} GB in use of {tot:.1f} GB")
    if now_t is not None:
        bars["Hottest (GPU or zone)"] = meter(
            now_t / TEMP_CRIT, "bad" if now_t >= RW.TEMP_HOLD else "warn" if now_t >= RW.TEMP_CLEAR else "ok",
            [(RW.TEMP_CLEAR / TEMP_CRIT, f"a hold clears under {RW.TEMP_CLEAR} °C", "#8b949e"),
             (RW.TEMP_HOLD / TEMP_CRIT, f"hold at {RW.TEMP_HOLD} °C", "#f85149")],
            max(temps) / TEMP_CRIT if temps else None, f"scale 0 to {TEMP_CRIT} °C (critical trip point)")
    sw = last.get("swap_used_gb")
    if swap_total_gb and sw is not None:
        bars["Swap in use"] = meter(sw / swap_total_gb, "warn" if sw > 0 else "ok", (),
                                    max(swap) / swap_total_gb if swap else None, f"{sw:.1f} of {swap_total_gb:.0f} GB swap")
    df = last.get("disk_free_gb")
    if disk_total_gb and df is not None:
        bars["Free disk"] = meter(
            (disk_total_gb - df) / disk_total_gb, "bad" if df < RW.DISK_HOLD_GB else "warn" if df < 2 * RW.DISK_HOLD_GB else "ok",
            [((disk_total_gb - RW.DISK_HOLD_GB) / disk_total_gb, f"hold: {RW.DISK_HOLD_GB} GB free", "#f85149")], None,
            f"{disk_total_gb - df:.0f} GB used of {disk_total_gb:.0f} GB")
    for r in rows:
        r.append(bars.get(r[0], ""))
    if age > MACH_STALE:
        state = "STOPPED"
        head = f"last sample {int(age // 60)} min ago: the resource watch has stopped"
    elif hold is not None:
        state = "HELD"
        head = "the desk is held: " + (hold.strip().splitlines() or ["(no reason given)"])[0][:200]
    elif kills or (last.get("avail_gb") is not None and last["avail_gb"] < RW.HOLD_GB):
        state, head = "WARN", (f"{kills} OOM kill(s) since {since}" if kills else "free memory under the hold line")
    else:
        state, head = "OK", "healthy"
    return state, head, rows, list(events)


def read_abs(path):
    try:
        return open(path, encoding="utf-8").read()
    except OSError:
        return ""


def machine_section(now):
    """The Machine section (the resource watch's report), between markers so splice_section() can swap it in place."""
    files = sorted(glob.glob(os.path.join(ROOT, "logs", "resources", "*.jsonl")))
    samples = []
    if files:
        for line in open(files[-1], encoding="utf-8"):
            try:
                samples.append(json.loads(line))
            except ValueError:
                pass
    hold = read("logs/RESOURCE_HOLD") if os.path.exists(os.path.join(ROOT, "logs", "RESOURCE_HOLD")) else None
    events = []
    for line in read("board/messages.jsonl").splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if "logs/resources/" in (m.get("refs") or []):
            events.append((m.get("at", ""), m.get("body", "")))
    import shutil
    m = re.search(r"^SwapTotal:\s+(\d+) kB", read_abs("/proc/meminfo"), re.M)
    try:
        disk = shutil.disk_usage("/").total / 1e9
    except OSError:
        disk = None
    state, head, rows, events = machine_summary(samples, hold, now, events[-5:],
                                                int(m.group(1)) / 1024 ** 2 if m else None, disk)
    rows = [[E(a), f"{E(b)}{bar}", E(c), E(d)] for a, b, c, d, bar in rows]
    ev = ("<h3>Latest resource events</h3><ul>" + "".join(
        f"<li>{E(pt_text(a))}: {E(b[:300])}</li>" for a, b in reversed(events)) + "</ul>") if events else ""
    return (f"{MACH_START}<section id=machine><h2>Machine</h2>"
            f"<p>{badge(state)} {E(head)} <span class=m>· resource watch, updated {pt(now):%H:%M:%S} PT, every minute</span></p>"
            f"{table(['Measure', 'Now', 'Today (UTC day)', 'Limit'], rows)}"
            "<p class=m>Bars: the fill is now (blue fine, amber near a limit, red past it); grey and red ticks are the "
            "hold and kill lines; the white mark is today's worst.</p>"
            f"{ev}</section>{MACH_END}")


def splice_section(page, start, end, section):
    """Replace a marked section of a built page; None if the page lacks the markers."""
    i, j = page.find(start), page.find(end)
    if i < 0 or j < i:
        return None
    return page[:i] + section + page[j + len(end):]


def desk_flags(root=None):
    """The hold and pause state the whole page depends on (Needs attention, Health): when it changes, the minute
    refresh rebuilds the page instead of splicing two sections, so a cleared hold doesn't show HELD for 10 minutes."""
    root = root or ROOT
    held = int(os.path.exists(os.path.join(root, "logs", "RESOURCE_HOLD")))
    paused = int(os.path.exists(os.path.join(root, "logs", "MANAGER_PAUSE")))
    return f"<!--desk-flags held={held} paused={paused}-->"


def write_page(out, make):
    """make(old_page_or_None) -> new page. Locked so the minute splice and the 10-minute rebuild never
    overwrite each other with a stale copy; atomic so the page is never half-written."""
    import fcntl
    with open(out + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            old = open(out, encoding="utf-8").read()
        except OSError:
            old = None
        page = make(old)
        tmp = out + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(page)
        os.replace(tmp, out)


def trials_for(name, trials):
    """(tests, gates): trials that tested rule `name` (whole-word match, so trend50 != trend50_funding),
    and champion/challenger gate trials where it was the challenger."""
    word = re.compile(rf"(?<![\w]){re.escape(name)}(?![\w])")
    tests = [t for t in trials if word.search(t["idea"]) and "challenger" not in t["idea"].lower()]
    gates = [t for t in trials if re.search(rf"challenger {re.escape(name)} vs", t["idea"])]
    return tests, gates


def note_t(notes, part):
    """The t-stat the Quant wrote for `part` ('practice' or 'exam') in a trial's notes, or None."""
    m = re.search(rf"{part}[^;]*?\bt=(-?\d+(?:\.\d+)?)", notes or "", re.I)
    return float(m.group(1)) if m else None


CARD_FIELD = re.compile(r"^- \*\*(.+?):\*\*\s*(.*)$")


def parse_card(text):
    """Fields of an idea card (templates/idea-card.md): {'Rule (ONE sentence)': ..., 'Rule name': ...}."""
    return {m.group(1).strip(): m.group(2).strip() for m in map(CARD_FIELD.match, text.splitlines()) if m}


def card_rule(fields, fallback):
    """The RULES key a card belongs to: its 'Rule name' field (backticks stripped) or the file name."""
    name = fields.get("Rule name", "").strip().strip("`").strip()
    return name if re.fullmatch(r"[A-Za-z_]\w*", name) else fallback


def inline_md(text):
    """Escape, then render only `code` and *italic* (the card text is untrusted)."""
    t = E(text)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return re.sub(r"\*([^*]+)\*", r"<i>\1</i>", t)


def rule_link(name, has_card):
    """The rule's name; with an idea card, a link that opens the Desk's New idea form pre-filled from it
    (the page is served at /rustish/desk/status, so ../desk is the Desk page; _top leaves the iframe)."""
    if not has_card:
        return f"<code>{E(name)}</code>"
    href = "../desk?idea=" + urllib.parse.quote(name) + "#idea"
    return (f'<a href="{E(href)}" target=_top title="Load this idea into the New idea form as an example">'
            f"<code>{E(name)}</code></a>")


def badge(s):
    color = {"OK": "#1a7f37", "UP": "#1a7f37", "PASS": "#1a7f37", "PROMOTED": "#1a7f37",
             "LATE": "#b35900", "PAPER": "#555", "WAITING": "#6e7781", "CANDIDATE": "#1a7f37",
             "practice_pass": "#9a6700", "accepted": "#1f6feb", "STOPPING": "#6e7781",
             "WARN": "#b35900"}.get(s, "#b42318")
    return f'<span class="b" style="background:{color}">{E(s)}</span>'


# Tooltips for column headers that need explaining. Plain text: shown by the browser on hover (title attribute).
TIPS = {
    "practice t": (
        "Practice t: how sure we can be that the rule's average trade beats zero after costs, measured on PRACTICE data "
        "(before 2026-11-01, the only data rules are designed on). t = average net return per trade / its spread x "
        "square root of the number of trades; 0.1% is charged per side. About 2 can be luck; the desk needs t above the "
        "pass bar = max(3, the luck bar, which rises with every idea tried), plus a daily t above 2 and at least 100 "
        "trades. Passing practice only earns a Skeptic review and ONE exam run."),
    "exam t": (
        "Exam t: the same t, measured ONLY on exam data (after 2026-11-01), which no agent or rule ever saw while it "
        "was being designed. Each rule gets exactly one exam run, by the desk manager, after the Skeptic accepts it; "
        "the rule file's sha256 must match the reviewed one. A rule that passes practice but fails the exam was most "
        "likely fitted to noise."),
}
TIPS["best practice t"] = TIPS["practice t"]
TIPS["practice"] = TIPS["practice t"]
TIPS["exam"] = TIPS["exam t"]


def table(head, body):
    def th(c):
        tip = TIPS.get(c.lower())
        return f'<th><span class=tip title="{E(tip)}">{E(c)}</span></th>' if tip else f"<th>{E(c)}</th>"
    h = "".join(th(c) for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in body)
    return f"<table><tr>{h}</tr>{b or '<tr><td colspan=99>none</td></tr>'}</table>"


def variant_label(label):
    """A variant key's label in words: '5m_5_34_5_either' -> '5m · MACD 5/34/5 · either divergence'."""
    m = re.fullmatch(r"(?:(\d+m)_)?(\d+)_(\d+)_(\d+)_(either|rsi|macd)(?:_only)?", label)
    if not m:
        return label.replace("_", " ")
    tf, a, b, c, div = m.groups()
    return " · ".join(x for x in (tf, f"MACD {a}/{b}/{c}",
                                  {"either": "either divergence", "rsi": "RSI divergence only",
                                   "macd": "MACD divergence only"}[div]) if x)


def fmt(t):
    return pt(t).strftime("%a %Y-%m-%d %H:%M PT") if t else "–"


def ensembles_section(root, ideas):
    """One row per ensemble (scripts/ensembles.py): status, lead, turns, cards, best practice t, rejects in a row."""
    import ensembles as EN
    ens = EN.all_ensembles(root)
    if not ens:
        return ""
    rows = []
    for n, e in ens.items():
        s, m = e["state"], e["meta"]
        mine = [i for i in ideas.values() if i.get("by") == n]
        ts = [i["practice"]["t"] for i in mine if "t" in (i.get("practice") or {})]
        status = e["status"] + (f" ({s['paused_by']})" if s.get("paused_by") else "") + (f" ({e['error']})" if e["error"] else "")
        rows.append([f"<b>{E(n)}</b>", badge("OK" if e["status"] == "open" else e["status"]) + f" {E(status)}",
                     E(m.get("lead", "?")), f"{len(s.get('turns', []))}/{'no cap' if m.get('total_runs', '?') is None else m.get('total_runs', '?')} ({'no cap' if m.get('runs_per_day', '?') is None else m.get('runs_per_day', '?')}/day)",
                     str(len(mine)), f"{max(ts):.2f}" if ts else "-", str(s.get("rejects_in_row", 0)),
                     E(pt_text((s.get("turns") or ["never"])[-1]))])
    return ("<h2>Ensembles</h2><p class=m>Standing teams, one question each (ensembles/&lt;name&gt;/brief.md is yours). "
            "Control: <code>python scripts/ensembles.py list|open|pause|close|reset-day &lt;name&gt;</code> · "
            "<a href=\"ensembles.html\">who talks to whom (chart)</a></p>"
            + table(["Ensemble", "Status", "Lead", "Turns", "Cards", "Best practice t", "Rejects in a row", "Last turn (PT)"], rows))


CHAT_PORT = 8766   # scripts/board_chat.py (the board-chat service)
CHAT_KEY_FILE = os.path.expanduser("~/.config/opus-desk/board-chat.key")   # its network access key (board_chat.py)
CHAT_HOST = "10.0.1.34"   # the desk machine on the home network: the chat link works the same from here or the Mac


def chat_key(path=None):
    """The chat's access key, or '' (read only: the chat service makes it). The key goes into the links, so the page
    opens the chat from another machine in one click; reports/status.html is kept out of agent sandboxes for that."""
    try:
        with open(path or CHAT_KEY_FILE) as f:
            k = f.read().strip()
        return k if re.fullmatch(r"[A-Za-z0-9_\-]{8,200}", k) else ""
    except OSError:
        return ""


def chat_frame(key=None):
    """The Chat tab: the board chat itself, loaded only when the tab is first opened (data-src)."""
    key = chat_key() if key is None else key
    if not key:
        return (f"<p>The board chat's access key is missing ({E(CHAT_KEY_FILE)}): start the board-chat service, "
                f"then this tab shows the chat.</p>")
    src = f"http://{CHAT_HOST}:{CHAT_PORT}/?key={key}&amp;embed=1#open"
    return (f'<iframe class=chatf title="Board chat" data-src="{src}" referrerpolicy=no-referrer></iframe>'
            f"<p class=m>{chat_link('Open the chat in its own tab', 'open', key)}</p>")


def desk_control(key=None):
    """Pause / Resume for the desk manager, in the live-refreshed line under the title. It posts to the board chat's
    /api/desk with the access key (the chat service writes or removes logs/MANAGER_PAUSE)."""
    key = chat_key() if key is None else key
    pause = os.path.join(ROOT, "logs", "MANAGER_PAUSE")
    if os.path.exists(pause):
        since = dt.datetime.fromtimestamp(os.path.getmtime(pause), UTC)
        state, btn = f"<b class=pz>Desk paused</b> since {pt(since):%H:%M} PT", ("Resume desk", "0", " resume")
    else:
        state, btn = "Desk running", ("Pause desk", "1", "")
    if not key:
        return f" · {state}"
    return f' · {state} <button class="deskbtn{btn[2]}" data-pause={btn[1]}>{btn[0]}</button>'


def chat_link(text, view="", key=None):
    key = chat_key() if key is None else key
    q = f"?key={key}" if key else ""
    return f'<a class=chat rel=noreferrer href="http://{CHAT_HOST}:{CHAT_PORT}/{q}{"#" + view if view else ""}">{text}</a>'


def board_section(root, n=15):
    """Open questions to you first, then the last n board messages (scripts/board.py). Desk facts vs agent claims."""
    import board
    msgs = board.read_all(root)
    q = board.open_questions(root, msgs=msgs)
    def row(m):
        who = ("<b>desk</b> (fact)" if m["from"] == board.DESK else
               f"<b>{E(m['from'])}</b>" if m["from"] == board.HUMAN else f"{E(m['from'])} <span class=m>(agent claim)</span>")
        body = " ".join(m["body"].split())
        refs = " ".join(f"<code>{E(r)}</code>" for r in m.get("refs") or [])
        return [f"#{m['id']}", E(pt_text(m["at"])), who, E(", ".join(m["to"])),
                E(m["topic"]) + (f" re #{m['re']}" if m.get("re") else ""),
                E(body if len(body) <= 300 else body[:299] + "…") + (f"<br>{refs}" if refs else "")]
    html_ = f"<h2>Board</h2><p class=m>{chat_link('Open the board chat')} to read conversations and answer.</p>"
    if q:
        html_ += (f"<div class=w><b>{len(q)} question(s) for you</b>: answer in the {chat_link('board chat', 'open')}, or with "
                  f"<code>python scripts/board.py reply &lt;id&gt; \"...\"</code></div>"
                  + table(["#", "At (PT)", "From", "To", "Topic", "Message"], [row(m) for m in q]))
    html_ += (table(["#", "At (PT)", "From", "To", "Topic", "Message"], [row(m) for m in msgs[::-1][:n]])
              if msgs else "<p>No messages yet. Post with <code>python scripts/board.py post --to all \"...\"</code></p>")
    return html_


# The page's tabs: each section (an <h2>) goes to one tab; Needs attention stays above them, always in view.
TABS = (("overview", "Status", ("Health", "Machine", "Running now")),
        ("chat", "Chat", ()),
        ("research", "Research", ("Research loop", "Ensembles")),
        ("board", "Board", ("Board",)),
        ("paper", "Paper &amp; Coach", ("SOXL paper account", "Coach")),
        ("runs", "Agent runs", ("Local agent runs",)))
DESK_JS = ("<script>document.addEventListener('click',async e=>{const b=e.target.closest&&e.target.closest('.deskbtn');"
           "if(!b)return;const on=b.dataset.pause==='1';"
           "if(on&&!confirm('Pause the desk? It starts nothing new; jobs already running finish first.'))return;"
           "b.disabled=true;b.textContent=on?'Pausing…':'Resuming…';"
           f"try{{const r=await fetch('http://{CHAT_HOST}:{CHAT_PORT}/api/desk',{{method:'POST',"
           "body:new URLSearchParams({key:DESK_KEY,pause:on?'1':'0'})});const j=await r.json();"
           "if(!r.ok)throw new Error(j.error||r.status);"
           "b.textContent=j.paused?'Resume desk':'Pause desk';b.dataset.pause=j.paused?'0':'1';b.classList.toggle('resume',j.paused)}"
           "catch(err){alert('Not changed: '+err.message+'. Is the board-chat service running?');b.textContent=on?'Pause desk':'Resume desk'}"
           "finally{b.disabled=false}})</script>")


TAB_JS = ("<script>(()=>{const ids=" + json.dumps([t[0] for t in TABS]) + ";"
          # a hash that is not a tab (#machine, #ideas): open the tab that holds it, then scroll to it
          "const tabOf=id=>{if(ids.includes(id))return id;const e=id&&document.getElementById(id),p=e&&e.closest('.panel');"
          "if(p){setTimeout(()=>e.scrollIntoView(),0);return p.id.slice(4)}return null};"
          "addEventListener('hashchange',()=>{const t=tabOf(location.hash.slice(1));if(t)show(t)});"
          "const show=id=>{if(!ids.includes(id))id=ids[0];window.deskTab=id;"
          "for(const f of document.querySelectorAll('#tab-'+id+' iframe[data-src]'))if(!f.src)f.src=f.dataset.src;"
          "for(const t of ids){"
          "document.getElementById('tab-'+t).hidden=t!==id;document.getElementById('tb-'+t).classList.toggle('on',t===id)}"
          "try{localStorage.setItem('desk-tab',id)}catch(e){}};"
          "for(const t of ids)document.getElementById('tb-'+t).onclick=e=>{e.preventDefault();"
          "history.replaceState(null,'','#'+t);show(t)};"
          "show(tabOf(location.hash.slice(1))||(()=>{try{return localStorage.getItem('desk-tab')}catch(e){return null}})());"
          "setInterval(()=>{if(window.deskTab!=='chat')location.reload()},300000)})()</script>")


def tabify(chunks, badges=None):
    """The page body's sections grouped into TABS. A chunk with an <h2> starts its section; chunks without one (its
    <h3> parts) stay with it. A section no tab names goes to the last tab, so nothing is ever lost. Pure."""
    badges = badges or {}
    where = {h: i for i, (_, _, hs) in enumerate(TABS) for h in hs}
    groups, cur = [[] for _ in TABS], len(TABS) - 1
    for c in chunks:
        m = re.search(r"<h2[^>]*>(.*?)</h2>", c)
        if m:
            cur = where.get(re.sub("<[^>]+>", "", m.group(1)).strip(), len(TABS) - 1)
        groups[cur].append(c)
    groups[[k for k, _, _ in TABS].index("chat")].append(chat_frame())
    nav = "".join(f'<a class=tab id=tb-{k} href="#{k}">{label}{badges.get(k, "")}</a>' for k, label, _ in TABS)
    panels = "".join(f"<div class=panel id=tab-{k}>{''.join(g)}</div>" for (k, _, _), g in zip(TABS, groups))
    return f"<nav class=tabs>{nav}</nav>{panels}{TAB_JS}"


def build(now):
    from backtests.run import luck_bar  # imported late so the pure helpers test without scipy
    out, warnings = [], []

    # health
    hrows = []
    for name, cfg in SCHEDULES.items():
        runs = log_runs(read(cfg["log"]))
        since = dt.datetime.fromisoformat(cfg["since"]).replace(tzinfo=UTC) if cfg.get("since") else None
        state, last, exp = job_health(now, cfg["slots"], runs, cfg.get("days", WEEKDAYS), since)
        if state not in ("OK", "WAITING"):
            warnings.append(f"{name}: {state} (last run {fmt(last)}, expected by {fmt(exp)})")
        outcome = E(runs[-1][1][-1]) if runs and len(runs[-1][1]) > 1 else "–"
        hrows.append([E(name), badge(state), fmt(last), fmt(exp), f"<code>{outcome}</code>"])
    for name, url in SERVERS:
        state, info = probe(url)
        hrows.append([E(name), badge(state), "", "", f"<code>{E(info)}</code>"])
    if os.path.exists(DESK_EXPORT):
        built = dt.datetime.fromtimestamp(os.path.getmtime(DESK_EXPORT), UTC)
        hrows.append(["rustish engine (desk_export)", badge("OK"), fmt(built), "", "<code>binary built (that time)</code>"])
    else:
        hrows.append(["rustish engine (desk_export)", badge("MISSING"), "", "", f"<code>{E(DESK_EXPORT)}</code>"])
    beat = read("logs/manager_heartbeat").strip()
    if beat:  # the desk manager's heartbeat thread writes this every minute; 30 min of silence means it is down
        last = dt.datetime.fromisoformat(beat)
        st_m = json.loads(read("reports/manager_state.json") or "{}")
        try:
            import subprocess
            unit = subprocess.run(["systemctl", "--user", "show", "desk-manager", "-p", "ActiveState", "--value"],
                                  capture_output=True, text=True, timeout=10).stdout.strip()
        except Exception:
            unit = ""
        state, warn = manager_health(now, last, unit, st_m.get("current"), st_m.get("running"))
        if warn:
            warnings.append(warn)
        paused = " · PAUSED" if os.path.exists(os.path.join(ROOT, "logs", "MANAGER_PAUSE")) else ""
        if state == "STOPPING":
            paused += " · restart queued, finishing its current step"
        stages = {}
        for i in st_m.get("ideas", {}).values():
            stages[i["stage"]] = stages.get(i["stage"], 0) + 1
        info = ", ".join(f"{k} {v}" for k, v in sorted(stages.items())) or "no ideas"
        for blk in st_m.get("blockers", []):
            warnings.append(f"Blocker ({blk['what']}): {blk['fix']}")
        hrows.append(["Desk manager (agent of agents)", badge(state), fmt(last), "busy: every 5 s · idle: 10 min",
                      f"<code>{E(info + paused)}</code>"])
    mach = machine_section(now)
    m_state = re.search(r'<span class="b"[^>]*>([^<]+)</span>', mach)
    m_state = m_state.group(1) if m_state else "STOPPED"
    if m_state != "OK":
        warnings.append(f"Resource watch: {m_state} (see Machine)")
    hrows.append(["Resource watch (memory, heat, disk)", badge(m_state), "", "every 10 s (2 s when memory is low)",
                  '<code><a href="#machine">Machine section</a></code>'])
    out.append("<section id=health><h2>Health</h2>" + table(["Part", "Status", "Last run", "Expected by", "Last outcome"], hrows) + "</section>")
    out.append(mach)  # also refreshed every minute with Running now (--running)

    out.append(running_section(now))  # also refreshed every minute by the desk manager (--running)

    # paper account
    st = json.loads(read("reports/paper_state_SOXL.json") or "{}")
    trades = rows("reports/paper_trades_SOXL.csv")
    if st:
        px = rows("data/SOXL_1h_rth.csv")
        newest = px[-1]["time"] if px else None
        mark = float(px[-1]["close"]) if px else (st.get("entry") or 0)
        eq = st["cash"] + st["units"] * mark
        dd = eq / st["peak"] - 1 if st.get("peak") else 0
        pos = (f"{st['units']:.4f} SOXL @ ${st['entry']:.2f}, stop ${st['stop']:.2f}, opened {E(pt_text(st.get('opened_at')))}"
               f" · last close ${mark:.2f}" if st.get("units") else "flat")
        last_bar = st.get("last_heartbeat")
        if newest and last_bar and newest > last_bar:
            warnings.append(f"Paper loop is behind: last bar handled {last_bar}, newest bar in data {newest}")
        out.append("<h2>SOXL paper account</h2>" + table(["Equity (at last close)", "Peak", "Drawdown", "Position",
                   "Last bar handled", "Newest bar in data"],
                   [[f"${eq:,.2f}", f"${st['peak']:,.2f}", f"{dd:.2%}", pos, E(pt_text(last_bar)), E(pt_text(newest))]]))
    tb = [[E(pt_text(t["closed_at"])), f"${float(t['expected_fill']):.2f}", f"${float(t['actual_fill']):.2f}",
           f"${float(t['pnl_usd']):+.2f}", f"{float(t['pnl_r']):+.3f}"] for t in trades[-10:][::-1]]
    out.append("<h3>Last closed trades</h3>" + table(["Closed (bar, PT)", "Entry", "Exit", "P&L", "R"], tb)
               + f"<p class=m>{len(trades)} closed in total · total P&amp;L "
               f"${sum(float(t['pnl_usd']) for t in trades):+.2f}</p>")

    # research loop
    tr = rows("reports/trials.csv")
    n = len(tr)
    rb = [[E(t["trial"]), E(t["timestamp_utc"][:10]), E(t["idea"]), E(t["by"]), badge(t["verdict"])] for t in tr[-10:][::-1]]
    plays = md_table_rows(read("playbook.md"))
    out.append(f"<h2>Research loop</h2><p>{n} trials logged · pass bar t &gt; {max(3.0, luck_bar(n + 1)):.2f} for the "
               f"next idea · playbook rules: {len(plays)}</p>")

    # ideas and rules under test: the idea behind each rule, its latest score, and every trial that touched it
    cards = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "ideas", "*.md"))):
        f = parse_card(open(path, encoding="utf-8", errors="replace").read())
        cards[card_rule(f, os.path.splitext(os.path.basename(path))[0])] = f
    catalog = [r for path in sorted(glob.glob(os.path.join(ROOT, "backtests", "*.py"))
                                    + glob.glob(os.path.join(ROOT, "backtests", "agent_rules", "*.py")))
               for r in rule_catalog(open(path, encoding="utf-8").read())]  # every module's RULES dict
    catalog += engine_catalog(ROOT)
    coded = {r["name"] for r in catalog}

    def idea_cell(card, doc, name=""):
        base, _, label = name.partition("__")
        if not card and label and base in cards:   # a variant of a card's sweep (RULES key base__label)
            return (f'<span class=m>variant of</span> <code>{E(base)}</code>: '
                    f'<b>{E(variant_label(label))}</b><br><span class=m>same idea as the card; the sweep is in its '
                    f'Variants field: {inline_md(cards[base].get("Variants", "not recorded"))}</span>')
        if not card:
            return E(doc.split("\n\n")[0].replace("\n", " ")) + '<br><span class=m>no idea card in ideas/</span>'
        return (f"<b>{inline_md(card.get('Rule (ONE sentence)', ''))}</b><br><span class=m>{inline_md(card.get('Shape', ''))}"
                f"</span> · <i>Why:</i> {inline_md(card.get('Who is forced to trade', 'not recorded'))}")

    def card_details(card):
        keys = ["Data that tests it", "Sources", "Caveats", "Skeptic verdict"]
        return "".join(f"<p><b>{E(k)}:</b> {inline_md(card[k])}</p>" for k in keys if card and card.get(k))

    rr = []
    for r in catalog:
        card = cards.get(r["name"])
        tests, gates = trials_for(r["name"], tr)
        scored = [t for t in tests if t["verdict"] != "PAPER"]  # paper runs carry no t-stats
        last = (scored or tests or [None])[-1]
        pt, et = (note_t(last["notes"], "practice"), note_t(last["notes"], "exam")) if last else (None, None)
        tnum = lambda v: E(f"{v:+.2f}") if v is not None else '<span class=m>not measured</span>'
        hist = table(["#", "Date", "Verdict", "What was tested", "Notes"],
                     [[E(t["trial"]), E(t["timestamp_utc"][:10]), badge(t["verdict"]), E(t["idea"]),
                       E(t["notes"]) or '<span class=m>–</span>'] for t in (tests + gates)[::-1]])
        rr.append([rule_link(r["name"], bool(card)), idea_cell(card, r["doc"], r["name"]),
                   E(f"#{last['trial']}") if last else "–", tnum(pt), tnum(et),
                   badge(last["verdict"]) if last else '<span class=m>untested</span>',
                   f"<details><summary>{len(tests)} test{'s' * (len(tests) != 1)}, "
                   f"{len(gates)} gate{'s' * (len(gates) != 1)}</summary>{card_details(card)}{hist}"
                   f"<pre>{E(r['code'])}</pre></details>"])
    for name, card in cards.items():  # ideas written down but not coded as a rule yet
        if name not in coded:
            rr.append([rule_link(name, True), idea_cell(card, ""), "–", '<span class=m>–</span>',
                       '<span class=m>–</span>', '<span class=b style="background:#6e7781">NOT CODED</span>',
                       f"<details><summary>card</summary>{card_details(card)}</details>"])
    out.append("<h3 id=ideas>Ideas &amp; rules under test</h3><p class=m>Each idea (from <code>ideas/</code>), the rule that "
               "tests it (<code>backtests/</code>) and its latest result (<code>reports/trials.csv</code>). "
               "Costs 0.1% per side; exam = data after 2026-11-01. Open a row for the idea's data, sources and "
               "Skeptic verdict, every trial, and the rule's code. Click a rule's name to load its idea into the "
               "New idea form as an example.</p>"
               + table(["Rule", "Idea", "Latest", "Practice t", "Exam t", "Verdict", "History & code"], rr)
               .replace("<table>", "<table class=rules>", 1))

    out.append("<h3>Latest trials</h3>" + table(["#", "Date", "Idea", "By", "Verdict"], rb))

    # intraday engine: rustish lab specs run by rustish's own simulator, scored by the desk
    ideas_m = json.loads(read("reports/manager_state.json") or "{}").get("ideas", {})
    er = engine_rows(ideas_m)
    specs = len(glob.glob(os.path.join(ROOT, "backtests", "engine_specs", "*.json")))
    out.append("<h3 id=engine>Intraday engine (rustish lab specs)</h3><p class=m>"
               f"{specs} specs frozen in <code>backtests/engine_specs/</code>, {len(er)} in the manager's pipeline. "
               "Each runs as-is in rustish's simulator (<code>desk_export</code>, read-only Docker, no broker keys): "
               "IEX signals, SIP fills, practice 2024-04-01..2026-10-31, one exam run from 2026-11-01. The desk charges "
               "0.1% per side and needs t above the luck bar, daily t above 2, 100+ trades and a clean causality check. "
               "'Months missing' counts symbol-months not in rustish's minute cache, skipped (only rustish can fill "
               "it); IEX for Nov–Dec 2026 is only partly there, so exam runs may be thin.</p>"
               + table(["Idea", "Universe", "Stage", "Practice", "Exam"],
                       [[rule_link(n, n in cards), E(u), badge(st) if st in ("CANDIDATE", "practice_pass", "accepted")
                         else E(st), E(p), E(x)] for n, u, st, p, x in er]))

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

    out.append(ensembles_section(ROOT, json.loads(read("reports/manager_state.json") or "{}").get("ideas", {})))
    out.append(board_section(ROOT))

    # agent runs
    ar = rows("logs/agent_runs.csv")
    ab = [[E(r["started_utc"]), E(r["role"]), E(r["model"]), badge("OK" if r["exit"] == "0" else f"exit {r['exit']}"),
           f"{int(r['seconds']) // 60}m{int(r['seconds']) % 60:02d}s", E(r["files_changed"]),
           f"<code>{E(r['transcript'])}</code>"] for r in ar[-10:][::-1]]
    out.append("<h2>Local agent runs</h2>" + table(["Started", "Role", "Model", "Result", "Took", "Files changed",
                                                    "Transcript"], ab))

    import board as B
    nq = len(B.open_questions(ROOT))
    badges = {"board": f" <span class=qn>{nq}</span>"} if nq else {}
    warn = ("<div id=attention class=w><b>Needs attention</b><ul>" + "".join(f"<li>{E(w)}</li>" for w in warnings) + "</ul></div>"
            if warnings else "<div id=attention class=ok>All scheduled parts ran on time.</div>")
    # black theme, to sit inside the rustish dashboard (#0d0d0d page, like its own background)
    css = ("html{color-scheme:dark;background:#0d0d0d}"
           "body{font:14px/1.45 system-ui,sans-serif;margin:24px 0;padding:0 24px;"
           "color:#e6edf3;background:#0d0d0d}a{color:#58a6ff}h1,h2,h3{color:#f0f6fc}"
           "table{border-collapse:collapse;width:100%;margin:6px 0 14px}th,td{border-bottom:1px solid #30363d;"
           "padding:5px 8px;text-align:left;vertical-align:top}th{background:#161b22;color:#c9d1d9}"
           ".tip{border-bottom:1px dotted #8b949e;cursor:help}"
           "code,pre{font-size:12px;color:#d2a8ff}pre{background:#161b22;color:#e6edf3;padding:10px;"
           "white-space:pre-wrap;border:1px solid #30363d;border-radius:6px}"
           ".rules>tbody>tr>td:nth-child(2){min-width:380px}.rules>tbody>tr>td:nth-child(7){width:34%}"
           "details summary{cursor:pointer;color:#58a6ff;white-space:nowrap}details[open]{margin-top:4px}"
           ".b{color:#fff;border-radius:4px;padding:1px 6px;font-size:12px}"
           ".w{background:#2b1d0a;border:1px solid #b35900;padding:8px 12px;border-radius:6px}"
           ".ok{background:#0f2417;border:1px solid #1a7f37;padding:8px 12px;border-radius:6px}.m{color:#8b949e}"
           # Machine meters: a thin track, a rounded fill, 2px ticks for limits, a faint marker for today's worst
           ".mt{position:relative;height:8px;width:260px;max-width:100%;margin-top:6px;background:#21262d;border-radius:4px}"
           ".mf{height:100%;border-radius:4px}.mt i{position:absolute;top:-3px;width:2px;height:14px;margin-left:-1px}"
           ".mt i.pk{background:#e6edf3;opacity:.55;height:8px;top:0}"
           # tabs: a row of links under Needs attention; the open one underlined in the link blue
           ".tabs{display:flex;gap:4px;flex-wrap:wrap;border-bottom:1px solid #30363d;margin:18px 0 4px;position:sticky;top:0;"
           "background:#0d0d0d;z-index:2}.tab{padding:8px 14px;color:#8b949e;text-decoration:none;border-bottom:2px solid transparent;"
           "margin-bottom:-1px;font-weight:600}.tab:hover{color:#e6edf3}.tab.on{color:#f0f6fc;border-bottom-color:#58a6ff}"
           ".qn{background:#b35900;color:#fff;border-radius:9px;padding:0 7px;font-size:12px;margin-left:4px}"
           ".chatf{width:100%;height:78vh;border:1px solid #30363d;border-radius:8px;background:#18181a}"
           ".pz{color:#f0883e}.deskbtn{margin-left:6px;font:inherit;font-size:13px;font-weight:600;border-radius:6px;"
           "padding:3px 12px;cursor:pointer;border:1px solid #f0883e;background:none;color:#f0883e}"
           ".deskbtn.resume{background:#1f6feb;border-color:#1f6feb;color:#fff}.deskbtn:disabled{opacity:.6}")
    return (f"<!doctype html><html><head>{desk_flags()}<meta charset=utf-8>"
            f"<title>Desk status</title><style>{css}</style></head><body><h1>Desk status</h1>"
            f"<p id=gen class=m>Generated {fmt(now)} · paper trading only · read-only page · <a href=flow>system flow diagram</a> · {chat_link('board chat')}{desk_control()}</p>{warn}{tabify(out, badges)}"
            f"<script>const DESK_KEY={json.dumps(chat_key())}</script>{DESK_JS}{LIVE_JS}</body></html>")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "status.html"))
    ap.add_argument("--running", action="store_true", help="only refresh the Running now and Machine sections (cheap; run every minute)")
    a = ap.parse_args(argv)
    now = dt.datetime.now(UTC)
    if a.running:
        sec, mach = running_section(now), machine_section(now)
        def splice(old):
            if old and desk_flags() not in old:   # the hold or the pause changed since the last full build
                return None
            page = old and splice_running(old, sec)
            return page and splice_section(page, MACH_START, MACH_END, mach)
        write_page(a.out, lambda old: splice(old) or build(now))
    else:
        write_page(a.out, lambda old: build(now))
    print("wrote", a.out)

if __name__ == "__main__":
    main()
