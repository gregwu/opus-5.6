"""The desk's timed jobs, run by the desk manager (scripts/desk_manager.py) instead of cron. Paper / research only.

Times are UTC. Each job runs as its own transient systemd user unit (desk-job-<key>), so:
  - it survives a manager restart (it is not in the manager's cgroup),
  - it never overlaps itself (systemd refuses to start a unit that is still active),
  - its output goes to the same log file the cron line used, so the status page reads it as before.
A slot missed while the manager was down is run once when it comes back, if it is under CATCH_UP old.

    python scripts/desk_schedule.py            # list the jobs and their next slot
"""
import datetime as dt, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = "/home/greg/.local/bin:/usr/local/bin:/usr/bin:/bin"
STATE = os.path.join(ROOT, "logs", "schedule_state.json")
CATCH_UP = dt.timedelta(hours=6)
WEEKDAYS = tuple(range(5))   # Mon=0

# key: name (status page), log, slots [(minute, hours)], days (Mon=0), cmd (run from the repo root)
JOBS = {
    "soxl_paper": {"name": "SOXL paper step", "log": "logs/soxl_paper.log",
                   "slots": [(35, tuple(range(14, 21))), (5, (20, 21))], "days": WEEKDAYS,
                   "cmd": "scripts/soxl_hourly.sh"},
    "nightly_coach": {"name": "Nightly Coach", "log": "logs/nightly_coach.log",
                      "slots": [(30, (21,))], "days": WEEKDAYS, "cmd": "scripts/nightly_coach.sh"},
    "nightly_refresh": {"name": "Nightly data refresh", "log": "logs/nightly_refresh.log",
                        "slots": [(15, (22,))], "days": WEEKDAYS, "cmd": "scripts/nightly_refresh.sh"},
    # top up rustish's minute cache for the exam window (2026-11-01 .. yesterday) after each session, so an exam run
    # (offline) reads the newest days too; skips itself while another fill runs
    "minute_cache": {"name": "Nightly minute-cache top-up", "log": "logs/fill_minute_cache.log",
                     "slots": [(30, (1,))], "days": (1, 2, 3, 4, 5), "cmd": "scripts/fill_minute_cache.sh"},
    "weekly_rescore": {"name": "Weekly re-score", "log": "logs/weekly_rescore.log",
                       "slots": [(0, (13,))], "days": (5,), "cmd": ".venv/bin/python scripts/weekly_rescore.py"},
    "scout_weekly": {"name": "Weekly Scout", "log": "logs/scout_weekly.log",
                     "slots": [(0, (14,))], "days": (6,), "cmd": "scripts/scout_weekly.sh"},
    # the full status page; the manager's heartbeat also refreshes its Running now section every minute
    "status_page": {"name": "Status page", "log": "logs/status_page.log", "append": False,
                    "slots": [(m, tuple(range(24))) for m in range(0, 60, 10)], "days": tuple(range(7)),
                    "cmd": ".venv/bin/python scripts/status_page.py"},
}


def matches(job, t):
    """True when minute t (UTC, seconds ignored) is one of the job's slots."""
    return t.weekday() in job["days"] and any(t.minute == m and t.hour in hs for m, hs in job["slots"])


def due(last, now, jobs=JOBS, catch_up=CATCH_UP):
    """Keys of the jobs with a slot in (last, now], each once; slots older than catch_up are skipped.
    Pure: last and now are UTC datetimes."""
    start = max(last, now - catch_up).replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    out, t = [], start
    while t <= now:
        for k, j in jobs.items():
            if k not in out and matches(j, t):
                out.append(k)
        t += dt.timedelta(minutes=1)
    return out


def next_slot(job, now):
    t = now.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    for _ in range(8 * 24 * 60):
        if matches(job, t):
            return t
        t += dt.timedelta(minutes=1)
    return None


def unit(key):
    return f"desk-job-{key}"


def launch_cmd(key, job):
    redirect = ">>" if job.get("append", True) else ">"
    return ["systemd-run", "--user", "--quiet", "--collect", f"--unit={unit(key)}", "--nice=10",
            f"--working-directory={ROOT}", f"--setenv=PATH={PATH}",
            "/bin/bash", "-c", f"{job['cmd']} {redirect} {job['log']} 2>&1"]


def launch(key, job=None):
    """Start one job as its own unit. Returns (ok, message). A job still running from its last slot is skipped."""
    job = job or JOBS[key]
    r = subprocess.run(launch_cmd(key, job), capture_output=True, text=True, timeout=30)
    if r.returncode == 0:
        return True, "started"
    err = (r.stderr or r.stdout).strip()
    if "already loaded" in err or "already exists" in err:
        return False, "still running from its last slot: skipped"
    return False, err[:300]


def load_last(now):
    try:
        with open(STATE) as f:
            return dt.datetime.fromisoformat(json.load(f)["checked"])
    except (OSError, ValueError, KeyError):
        return now   # first start: nothing is owed


def save_last(t):
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"checked": t.isoformat(timespec="seconds")}, f)
    os.replace(tmp, STATE)


def run_due(log=print, now=None):
    """Launch every job whose slot came up since the last check. Called every minute by the manager."""
    now = now or dt.datetime.now(dt.timezone.utc)
    for k in due(load_last(now), now):
        ok, msg = launch(k)
        if k != "status_page" or not ok:   # the page runs every 10 min: log it only when it fails
            log(f"schedule: {JOBS[k]['name']} ({k}): {msg}")
    save_last(now)


if __name__ == "__main__":
    now = dt.datetime.now(dt.timezone.utc)
    for k, j in JOBS.items():
        print(f"{k:16} next {next_slot(j, now).astimezone(__import__('zoneinfo').ZoneInfo('America/Los_Angeles')):%a %Y-%m-%d %H:%M} PT  {j['cmd']} -> {j['log']}")
    sys.exit(0)
