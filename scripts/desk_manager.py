"""scripts/desk_manager.py: the agent of agents. Plain code, no AI of its own: it decides, the agents only do.

    python scripts/desk_manager.py            # run forever (systemd user service: scripts/desk-manager.service)
    python scripts/desk_manager.py --once     # one pass, then exit
    python scripts/desk_manager.py --status   # print the pipeline

It moves every idea card through the desk loop, one step at a time:

  new ──Quant agent──▶ coded ──score (sandbox)──▶ practice PASS ──Skeptic agent──▶ accepted ──score (sandbox)──▶ exam
   │                     │                           │                               │
   ▼                     ▼                           ▼                               ▼
  blocked (no data)    quant_failed (2 tries)     practice_reject               skeptic_rejected      CANDIDATE / exam_reject

Why plain code: like the Risk desk, a manager that a web page or a model can talk into spending the exam
again is a liability. The rules it enforces, whatever any agent says:
  - agents (local Qwen via scripts/local_agent.sh) never see data on or after the exam date (LOCAL_AGENT_DATA_BEFORE)
  - the Quant only writes backtests/agent_rules/<name>.py; it never scores or logs trials (it can't grade itself)
  - agent-written code runs only in the offline sandbox container (--network=none, repo read-only)
  - practice scoring includes an automatic no-peek check; every scoring is a trial in reports/trials.csv
  - ONE exam run per rule, and only for the exact file the Skeptic reviewed (sha256 must match)
  - a passing exam is marked CANDIDATE: promotion to playbook.md stays with you
  - at most MAX_AGENT_RUNS agent runs per UTC day; nothing runs while logs/MANAGER_PAUSE exists
BLOCKERS: anything only a person can fix (a card with no data, an agent that failed twice, the model or Firecrawl
down, a CANDIDATE waiting for your decision...) is listed with what to do at the top of reports/manager.md,
in reports/manager_state.json["blockers"], and as a warning on the status page.
State: reports/manager_state.json. Report: reports/manager.md. Heartbeat: logs/manager_heartbeat.
Timed jobs (paper step, Coach, refresh, minute-cache top-up, re-score, Scout, status page): scripts/desk_schedule.py, run from a thread here
(no cron), each as its own systemd user unit desk-job-<key>.

ENGINE ideas (intraday, imported from rustish strategies/lab): no Quant step. The frozen spec in
backtests/engine_specs/<name>.json is run by rustish's own simulator (desk_export, built on the rustish desk-export
branch) on minute bars, in a docker container: read-only, no .env, no broker keys, only DATABASE_URL (read-only
use), the bar cache and the desk's own simulator config (backtests/engine_config/autobot.json: regular-hours
entries, rustish's pre-exam guard defaults), all read-only; it writes only the trade list. The desk scores the trade list itself (scripts/score_trades.py):
0.1% per side, t-stat per trade above the luck bar, daily-average t > 2, >= 100 trades, rustish's causality check clean.
Practice = 2024-04-01..2026-10-31, exam = 2026-11-01 onward, once, for the spec whose sha the Skeptic saw.
"""
import argparse, datetime as dt, glob, hashlib, json, os, re, signal, subprocess, sys, tempfile, time, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
EXAM = "2026-11-01"
TICK = 600                      # seconds between passes when there is nothing to do
BUSY_PAUSE = 5                  # seconds between passes while there is work (keep the desk busy)
MAX_AGENT_RUNS = 24             # local model runs per UTC day (Quant + Skeptic + idle Scout); the Coach and the
                                # weekly Scout queue behind the same lock (local_agent.sh waits up to an hour)
AGENT_BACKLOG = 2               # import more only while fewer ideas than this wait for an agent (Quant / Skeptic)
IDLE_SCOUTS_PER_DAY = 1         # a Scout run when nothing is left to import or score
MAX_QUANT_TRIES = 2
AGENT_TIMEOUT = 3600
SCORE_TIMEOUT = 900
IMAGE = os.environ.get("DESK_SANDBOX_IMAGE", "desk-sandbox:py312")
ENGINE = "engine"
DESK_EXPORT = os.environ.get("DESK_EXPORT", "/home/greg/git/rustish-desk-export/trading-platform/target/release/desk_export")
BAR_CACHE = os.environ.get("DESK_BAR_CACHE", "/home/greg/git/rustish/trading-platform/data/alpaca_1m")
# the desk's own frozen simulator config (autobot.json: caps, size, regular-hours entry window), mounted where
# desk_export looks for rustish's strategies folder; rustish's live autobot.json is never used
ENGINE_CONFIG = os.path.join(ROOT, "backtests", "engine_config")
ENGINE_MODE = 3   # 1: rustish's live autobot.json (24/5 entries); 2: desk config + --session-day;
                  # 3: also --flat-at-close (every position out at 16:00 ET, whatever the strategy's own exits)
PRACTICE_FROM = "2024-04-01"    # first month of the minute-bar cache
ENGINE_TIMEOUT = 4 * 3600
FILL_LOCK = os.path.join(ROOT, "logs", "minute_cache_fill.lock")   # scripts/fill_minute_cache.sh is filling the cache
VLLM = os.environ.get("VLLM_URL", "http://127.0.0.1:8000/v1")
STATE = os.path.join(ROOT, "reports", "manager_state.json")
REPORT = os.path.join(ROOT, "reports", "manager.md")
HEARTBEAT = os.path.join(ROOT, "logs", "manager_heartbeat")
PAUSE = os.path.join(ROOT, "logs", "MANAGER_PAUSE")
NAME = re.compile(r"^[a-z][a-z0-9_]{1,40}$")

# card text -> data file (the agents get the same file cut before the exam)
DATASETS = {
    "sp500": "data/sp500_daily.csv",
    "funding": "data/ETHUSDT_1h_funding.csv",
    "eth": "data/ETHUSDT_1h.csv",
    "soxl_rth": "data/SOXL_1h_rth.csv",
    "soxl_30m": "data/SOXL_30m_rth.csv",
    "soxl_daily": "data/SOXL_SOXX_1d.csv",
}
PANEL = "data/sp500_daily.csv"
COLUMNS = {
    PANEL: "S&P 500 daily panel (rule gets wide frames, see below)",
    "data/ETHUSDT_1h_funding.csv": "time (index), open, high, low, close, volume, funding (hourly bars, ETHUSDT)",
    "data/ETHUSDT_1h.csv": "time (index), open, high, low, close, volume (hourly bars, ETHUSDT)",
    "data/SOXL_1h_rth.csv": "time (index), open, high, low, close, volume (hourly bars, SOXL regular hours)",
    "data/SOXL_30m_rth.csv": "time (index, UTC bar START), open, high, low, close, volume (30-minute bars, SOXL regular"
                             " hours 09:30-16:00 ET, 13 a day, from 2022-03; resample them for 1h/2h/4h, a day's last"
                             " close is its daily close)",
    "data/SOXL_SOXX_1d.csv": "date (index), close, open, soxx (daily SOXL bars; soxx = SOXX close; NO volume)",
}
_stop = False


def log(msg):
    print(f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ} {msg}", flush=True)


# --- pure helpers (tested) ----------------------------------------------------------
def pick_data(text):
    """The dataset a card's 'Data that tests it' names, or None when it needs data the desk lacks."""
    t = (text or "").lower()
    if engine_spec(text):
        return ENGINE
    if re.search(r"s&p ?500|sp500", t):
        return DATASETS["sp500"]
    if "needs new data" in t and not re.search(r"ethusdt|soxl", t):
        return None
    if re.search(r"\beth", t):
        return DATASETS["funding"] if "funding" in t else DATASETS["eth"]
    if re.search(r"\bsox[lx]", t):
        hits = [(t.find(k), DATASETS[v]) for k, v in (("30m", "soxl_30m"), ("30-minute", "soxl_30m"),
                                                      ("1h_rth", "soxl_rth"), ("rth", "soxl_rth"), ("hourly", "soxl_rth"),
                                                      ("_1d", "soxl_daily"), ("daily", "soxl_daily"))]
        hits = [h for h in hits if h[0] >= 0]
        return min(hits)[1] if hits else DATASETS["soxl_rth"]
    return None


def engine_spec(text):
    """(spec path, universe) from 'rustish engine: backtests/engine_specs/X.json, universe U', else None."""
    m = re.search(r"rustish engine:\s*(backtests/engine_specs/[a-z0-9_]+\.json),\s*universe\s+([A-Za-z0-9_,-]+)", text or "")
    return (m.group(1), m.group(2)) if m else None


def engine_window(mode, today):
    """(from, to) dates: practice ends the day before the exam; the exam runs from the exam date to yesterday."""
    if mode == "exam":
        return EXAM, (dt.date.fromisoformat(today) - dt.timedelta(days=1)).isoformat()
    return PRACTICE_FROM, (dt.date.fromisoformat(EXAM) - dt.timedelta(days=1)).isoformat()


def engine_cmd(spec, universe, frm, to, out, env_file, binary=DESK_EXPORT, cache=BAR_CACHE, strategies=ENGINE_CONFIG,
               image=IMAGE):
    """docker: read-only root, only the binary, the spec, the bar caches and the desk's simulator config mounted
    read-only, the output folder the only writable path; no .env, a clean environment (no broker keys). Host network
    only because the database listens on localhost. (bwrap would be lighter, but Ubuntu blocks its user namespaces.)"""
    outdir = os.path.dirname(out)
    # desk_export reads strategies/*.json next to where it was compiled (CARGO_MANIFEST_DIR/../../strategies)
    # (binary = <trading-platform>/target/release/desk_export, manifest = <trading-platform>/apps/server)
    compiled_strategies = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(binary))), "strategies")
    ro = [(binary, "/desk/desk_export"), (spec, "/desk/spec.json"), (cache, cache), (cache + "_iex", cache + "_iex"),
          (strategies, compiled_strategies)]
    cmd = ["docker", "run", "--rm", "--read-only", "--network=host", "--memory=24g", "--cpus=8", "--cap-drop=ALL",
           "--security-opt=no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}", "--tmpfs", "/tmp"]
    for src, dst in ro:
        if os.path.exists(src):
            cmd += ["-v", f"{src}:{dst}:ro"]
    cmd += ["-v", f"{outdir}:/out", "--env-file", env_file, "-e", f"BAR_CACHE_DIR={cache}", "-e", "BAR_CACHE_OFFLINE=1", image,
            "/desk/desk_export", "--spec", "/desk/spec.json", "--universe", universe, "--from", frm, "--to", to,
            "--out", "/out/" + os.path.basename(out), "--session-day", "--flat-at-close"]
    return cmd


def filling():
    """True while scripts/fill_minute_cache.sh runs (its lock holds a live pid): engine scoring waits for it."""
    try:
        os.kill(int(open(FILL_LOCK).read().strip()), 0)
        return True
    except (OSError, ValueError):
        return False


def next_action(ideas, agent_ok, engine_ok=True):
    """(action, name) for the next step, deterministic steps first; None when there is nothing to do.
    engine_ok=False (the minute cache is being filled) holds back practice and exam runs of engine ideas."""
    order = sorted(ideas)
    for stage, action in (("accepted", "exam"), ("coded", "practice")):
        for n in order:
            if ideas[n]["stage"] == stage and (engine_ok or ideas[n].get("data") != ENGINE):
                return action, n
    if agent_ok:
        for stage, action in (("practice_pass", "skeptic"), ("new", "quant")):
            for n in order:
                if ideas[n]["stage"] == stage:
                    return action, n
    return None


def review_verdict(text):
    """ACCEPTED / REJECTED from the LAST verdict tag in a review, or None."""
    tags = re.findall(r"\[(ACCEPTED|REJECTED)\]", text or "")
    return tags[-1] if tags else None


FIX = {
    "blocked": "its card's data ({data_text!r}) is not a desk dataset. Add that data, or edit 'Data that tests it' in {card}",
    "quant_failed": "the Quant agent failed {tries} times ({last}). Code it by hand in backtests/agent_rules/{name}.py, "
                    "or make the rule in {card} simpler",
    "score_failed": "scoring crashed ({last}). Check the rule file and docker image {image}",
    "skeptic_failed": "the Skeptic agent gave no verdict twice. Review it yourself (or with the Claude Skeptic)",
    "changed_after_review": "backtests/agent_rules/{name}.py changed after it was scored: save the change under a new "
                            "rule name (new card), it can't take the exam",
    "CANDIDATE": "PASSED the exam. Your decision: Skeptic review, then promote it in playbook.md or not",
    "exam_unclean": "passed practice and the Skeptic, but its card says it may be tuned on exam data (Exam-clean: no). "
                    "Your call: stop the manager, set \"exam_ok_by_human\": true and stage \"accepted\" for it in "
                    "reports/manager_state.json, start it again; or leave it",
}


def blockers(ideas, paused=False, model_up=True, firecrawl_up=True, image_ok=True, free_gb=99.0, budget_left=True):
    """[(name, what to do)] for everything only a person can unblock. Pure: the probes are passed in."""
    out = []
    if paused:
        out.append(("manager", "paused by logs/MANAGER_PAUSE: remove the file to resume"))
    waiting = [n for n, i in ideas.items() if i["stage"] in ("new", "practice_pass")]
    if waiting and not model_up:
        out.append(("vLLM", f"the local model is not answering at {VLLM}, {len(waiting)} idea(s) wait for an agent: "
                            "start it (opus/local-llm.md)"))
    if waiting and model_up and not budget_left:
        out.append(("budget", f"{MAX_AGENT_RUNS} agent runs used today, {len(waiting)} idea(s) wait: resumes at 00:00 UTC "
                              "(raise MAX_AGENT_RUNS to go faster)"))
    if not firecrawl_up:
        out.append(("Firecrawl", "not answering at 127.0.0.1:3002: the Sunday Scout will fail without web search"))
    if not image_ok:
        out.append(("docker", f"sandbox image {IMAGE} missing: agent code can't be scored (it is rebuilt by "
                              "scripts/local_agent.sh on the next agent run)"))
    engine_wait = [n for n, i in ideas.items() if i.get("data") == ENGINE and i["stage"] in ("coded", "accepted")]
    if engine_wait and not os.path.exists(DESK_EXPORT):
        out.append(("desk_export", f"{len(engine_wait)} intraday idea(s) wait, but {DESK_EXPORT} is missing: build it on "
                                   "the rustish desk-export branch (CUDAARCHS=121 cargo build --release -p server --bin desk_export)"))
    if free_gb < 10:
        out.append(("disk", f"only {free_gb:.0f} GB free"))
    for n, i in sorted(ideas.items()):
        if i["stage"] in FIX:
            out.append((n, FIX[i["stage"]].format(name=n, image=IMAGE, data_text=i.get("data_text", ""),
                                                   card=i.get("card", ""), tries=i.get("tries", 0),
                                                   last=(i.get("last") or "no message")[:160])))
    return out


def probes():
    import shutil
    def up(url):
        try:
            with urllib.request.urlopen(url, timeout=5):
                return True
        except urllib.error.HTTPError:
            return True   # it answered
        except Exception:
            return False
    image = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True).returncode == 0
    return {"paused": os.path.exists(PAUSE), "model_up": up(VLLM + "/models"), "firecrawl_up": up("http://127.0.0.1:3002/"),
            "image_ok": image, "free_gb": shutil.disk_usage(ROOT).free / 1e9}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# --- state ----------------------------------------------------------------------------
def load_state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"ideas": {}, "day": "", "agent_runs": 0, "events": []}


def save_state(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, indent=1, sort_keys=True)
    os.replace(tmp, STATE)


def event(st, name, msg):
    if name in st.get("ideas", {}):
        st["ideas"][name]["last"] = msg
    st["events"] = (st.get("events", []) + [f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M:%SZ} {name}: {msg}"])[-60:]
    log(f"{name}: {msg}")


def sync_cards(st):
    """Add every idea card whose rule is not coded yet; cards already in the pipeline keep their stage."""
    import status_page as SP
    coded = {r["name"] for p in glob.glob(os.path.join(ROOT, "backtests", "*.py"))
             for r in SP.rule_catalog(open(p, encoding="utf-8").read())}
    for path in sorted(glob.glob(os.path.join(ROOT, "ideas", "*.md"))):
        fields = SP.parse_card(open(path, encoding="utf-8").read())
        name = SP.card_rule(fields, os.path.basename(path)[:-3])
        if name in st["ideas"] and st["ideas"][name]["stage"] == "blocked":
            text = fields.get("Data that tests it", "")
            spec = engine_spec(text)
            if pick_data(text) and (not spec or os.path.exists(os.path.join(ROOT, spec[0]))):
                old = st["ideas"].pop(name)   # card edited, or the desk gained its data: start it again
                event(st, name, f"its data is on the desk now (was blocked on {old.get('data_text', '')[:60]!r}): re-added")
        if name in st["ideas"]:
            st["ideas"][name].setdefault("data_text", fields.get("Data that tests it", "")[:160])
        if name in coded or name in st["ideas"] or not NAME.match(name):
            continue
        data = pick_data(fields.get("Data that tests it", ""))
        if data == ENGINE:
            spec, universe = engine_spec(fields["Data that tests it"])
            if not os.path.exists(os.path.join(ROOT, spec)):
                data = None
        st["ideas"][name] = {"stage": "new" if data else "blocked", "data": data, "tries": 0,
                             "exam_clean": not fields.get("Exam-clean", "yes").lower().startswith("no"),
                             "data_text": fields.get("Data that tests it", "")[:160],
                             "card": os.path.relpath(path, ROOT), "rule": fields.get("Rule (ONE sentence)", "")}
        if data == ENGINE:   # nothing to code: rustish's simulator runs the frozen spec as-is
            st["ideas"][name].update(stage="coded", spec=spec, universe=universe)
        event(st, name, f"added from {os.path.basename(path)}" + ("" if data else ": BLOCKED, no matching data file"))
        if os.path.exists(os.path.join(ROOT, "backtests", "agent_rules", f"{name}.py")):
            st["ideas"][name]["stage"] = "coded"


# --- steps ---------------------------------------------------------------------------
def vllm_up():
    try:
        with urllib.request.urlopen(VLLM + "/models", timeout=5):
            return True
    except Exception:
        return False


def run_agent(role, task, name, extra_env):
    """local_agent.sh in its sandbox, then the allowlist copy-back for this role and name. Returns (ok, report)."""
    from apply_allowlist import main as apply
    fd, sbfile = tempfile.mkstemp()
    os.close(fd)
    env = dict(os.environ, LOCAL_AGENT_SANDBOX_FILE=sbfile, LOCAL_AGENT_DATA_BEFORE=EXAM,
               PATH=os.path.expanduser("~/.local/bin") + ":/usr/local/bin:/usr/bin:/bin", **extra_env)
    env.pop("DATABASE_URL", None)
    try:
        r = subprocess.run([os.path.join(ROOT, "scripts", "local_agent.sh"), role, task], cwd=ROOT, env=env,
                           capture_output=True, text=True, timeout=AGENT_TIMEOUT)
        sandbox = open(sbfile).read().strip()
    except subprocess.TimeoutExpired:
        return False, "agent timed out"
    finally:
        os.remove(sbfile)
    errs = [l for l in (r.stderr or "").splitlines() if l.strip() and "Warning" not in l and not l.startswith("<stdin>")]
    tail = (r.stdout.strip().splitlines()[-1:] if r.stdout else []) + errs[-2:]
    if r.returncode != 0 or not sandbox:
        return False, f"agent exit {r.returncode} {tail}"
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        applied, rejected = apply([sandbox, "--repo", ROOT, "--role", role, "--name", name])
    import shutil
    shutil.rmtree(sandbox, ignore_errors=True)   # the transcript (<sandbox>.log) stays; the 300 MB copy goes
    return bool(applied), f"applied {applied or 'nothing'}" + (f"; rejected {rejected}" if rejected else "")


def score(name, data, mode):
    from backtests import trials as T
    trials = T.count() + 1
    cmd = ["docker", "run", "--rm", "--network=none", "--memory=4g", "--cpus=2", "--user", f"{os.getuid()}:{os.getgid()}",
           # only what scoring needs: never the repo root (it holds .env), never the network
           "-v", f"{ROOT}/backtests:/desk/backtests:ro", "-v", f"{ROOT}/scripts/score_rule.py:/desk/scripts/score_rule.py:ro",
           "-v", f"{os.path.join(ROOT, data)}:/desk/{data}:ro", "-w", "/desk",
           *(["-v", f"{ROOT}/data/sp500_members.csv:/desk/data/sp500_members.csv:ro"] if data == PANEL else []), "-e", "PYTHONDONTWRITEBYTECODE=1", IMAGE,
           "python", "scripts/score_rule.py", f"backtests/agent_rules/{name}.py", name, data, mode, str(trials), "--exam", EXAM]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=SCORE_TIMEOUT)
        res = json.loads(r.stdout.strip().splitlines()[-1])
        res["trials"] = trials
    except Exception as e:
        return None, f"scoring failed: {type(e).__name__}: {e}"
    if res.get("error"):
        note = f"MANAGER {mode} on {data}: error {res['error']}"
    elif res.get("peeks"):
        note = f"MANAGER {mode} on {data}: REJECT, the signal changes when future rows are removed (peeks)"
    else:
        note = f"MANAGER {mode} on {data}: {mode} trades={res['trades']} t={res['t']:.2f} bar={res['bar']:.2f}"
        if "t_excess" in res:
            note += f" excess t={res['t_excess']:.2f} vs equal-weight S&P 500 (survivor-biased universe; trades = entries)"
    verdict = "PASS" if res.get("pass") else "REJECT"
    T.add(f"{name} ({'exam' if mode == 'exam' else 'practice'}, desk manager)", by="manager", verdict=verdict, notes=note)
    return res, note


DESK_ENV = os.path.expanduser(os.environ.get("DESK_ENV", "~/.config/opus-desk/desk.env"))


def desk_secret(name):
    """One value from the desk's private env file (~/.config/opus-desk/desk.env, mode 600, outside every repo and
    every agent sandbox: DATABASE_URL and paper Alpaca keys only), else the same line of the repo's .env."""
    for path in (DESK_ENV, os.path.join(ROOT, ".env")):
        try:
            with open(path) as f:
                for line in f:
                    line = line.removeprefix("export ")
                    if line.startswith(name + "="):
                        return line.split("=", 1)[1].strip().strip('"').strip("'")
        except FileNotFoundError:
            continue
    raise RuntimeError(f"no {name} in {DESK_ENV} or .env")


def db_url():
    return desk_secret("DATABASE_URL")


def score_engine(name, i, mode):
    """Run the frozen spec through desk_export (sandboxed), then score its trades. Returns (result or None, note)."""
    from backtests import trials as T
    import pandas as pd, score_trades
    trials = T.count() + 1
    frm, to = engine_window(mode, dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"))
    outdir = os.path.join(ROOT, "backtests", "engine_trades")
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, f"{name}_{mode}.csv")
    label = (f"MANAGER {mode} via rustish engine ({i['universe']}, {frm}..{to}, desk sim config v{ENGINE_MODE}:"
             f" entries 09:30 to 16:00 minus max hold, flat at the 16:00 close)")
    fd, env_file = tempfile.mkstemp(prefix="desk-engine-env.")   # 0600; keeps the URL out of the process list
    r = None
    try:
        with os.fdopen(fd, "w") as f:
            f.write(f"DATABASE_URL={db_url()}\n")
        if os.path.exists(out):
            os.remove(out)
        r = subprocess.run(engine_cmd(os.path.join(ROOT, i["spec"]), i["universe"], frm, to, out, env_file),
                           capture_output=True, text=True, timeout=ENGINE_TIMEOUT)
        summary = json.loads(r.stdout.strip().splitlines()[-1])
        trades = pd.read_csv(out)
    except Exception as e:
        tail = r.stderr.strip().splitlines()[-1:] if r is not None and r.stderr else []
        return None, f"engine run failed: {type(e).__name__}: {e} {tail}"
    finally:
        os.remove(env_file)
    res = score_trades.verdict(trades, trials, summary)
    res.update(trials=trials, window=[frm, to], symbols=summary.get("symbols_with_bars"), open_at_end=summary.get("open_at_end"),
               missing_months=summary.get("missing_symbol_months"), causality=summary.get("causality", {}),
               engine_mode=ENGINE_MODE, sim=summary.get("sim"))
    c = summary.get("causality", {})
    note = (f"{label}: trades={res['trades']} t={res['t']:.2f} daily t={res['t_daily']:.2f} ({res['days']} days) bar={res['bar']:.2f} mean net={res['mean_net']*100:.3f}%"
            f" win={res['win']*100:.0f}% causality batch_only={c.get('batch_only')} live_only={c.get('live_only')}"
            f" symbols={res['symbols']} symbol-months missing from the bar cache (skipped)={res['missing_months']}"
            f" held overnight={res['overnight']} entered outside 09:30-16:00 ET={res['after_hours']}")
    if res.get("entry_before_signal"):
        note += f" REJECT: {res['entry_before_signal']} entries before their signal"
    T.add(f"{name} ({'exam' if mode == 'exam' else 'practice'}, desk manager, rustish engine)", by="manager",
          verdict="PASS" if res["pass"] else "REJECT", notes=note)
    return res, note


def rescore_engine(st):
    """Re-score engine results made by an older score_trades VERSION from their saved trade lists (no new engine
    run), log each as a trial, and move a practice pass that no longer passes to practice_reject."""
    from backtests import trials as T
    import pandas as pd, score_trades
    for name, i in sorted(st["ideas"].items()):
        if i.get("data") != ENGINE:
            continue
        for mode in ("practice", "exam"):
            old = i.get(mode) or {}
            path = os.path.join(ROOT, "backtests", "engine_trades", f"{name}_{mode}.csv")
            if "trades" not in old or old.get("scorer") == score_trades.VERSION or not os.path.exists(path):
                continue
            trials = T.count() + 1
            caus = old.get("causality") or {"batch_only": 0 if old.get("causality_ok") else 1, "live_only": 0}
            res = score_trades.verdict(pd.read_csv(path), trials, {"causality": caus})
            keep = {k: old[k] for k in ("window", "symbols", "open_at_end", "missing_months") if k in old}
            res.update(keep, trials=trials, causality=caus)
            i[mode] = res
            note = (f"RE-SCORE {mode} from the saved trade list, scorer v{score_trades.VERSION} (shorts now earn"
                    f" 1 - exit/entry): trades={res['trades']} t={res['t']:.2f} daily t={res['t_daily']:.2f}"
                    f" bar={res['bar']:.2f} mean net={res['mean_net']*100:.3f}% held overnight={res['overnight']}"
                    f" entered outside 09:30-16:00 ET={res['after_hours']} (was t={old['t']:.2f},"
                    f" mean net={old['mean_net']*100:.3f}%)")
            T.add(f"{name} ({mode} re-score, desk manager, rustish engine)", by="manager",
                  verdict="PASS" if res["pass"] else "REJECT", notes=note)
            if mode == "practice" and i["stage"] == "practice_pass" and not res["pass"]:
                i["stage"] = "practice_reject"
            if mode == "exam" and i["stage"] == "CANDIDATE" and not res["pass"]:
                i["stage"] = "exam_reject"
            event(st, name, f"{note} -> {i['stage']}")


# NYSE 13:00 early closes, as rustish's calendar.rs has them (desk-export branch): the flat time those days
EARLY_CLOSES = {"2024-07-03", "2024-11-29", "2024-12-24", "2025-07-03", "2025-11-28", "2025-12-24", "2026-11-27",
                "2026-12-24", "2027-11-26", "2027-12-23"}


def open_at_close(trades_csv):
    """True when any trade in an engine trade list was still open at the close (16:00 ET, 13:00 on an early close:
    it exits after that on its entry day, or on a later day), or the list can't be read: the 16:00 flat of config v3 would change that run."""
    try:
        import pandas as pd
        d = pd.read_csv(trades_csv, parse_dates=["entry_ts", "exit_ts"])
    except Exception:
        return True
    e = d["entry_ts"].dt.tz_convert("America/New_York")
    x = d["exit_ts"].dt.tz_convert("America/New_York")
    early = e.dt.strftime("%Y-%m-%d").isin(EARLY_CLOSES)
    close = e.dt.normalize() + pd.to_timedelta(early.map({True: 13, False: 16}), unit="h")
    return bool((x > close).any())


def requeue_engine(st):
    """Engine ideas whose practice ran under an older ENGINE_MODE (simulator config) get one fresh practice run
    under the current one: the old result is kept as practice_v<mode>, an old review is moved aside so the
    Skeptic can write a new one. Only ideas that never reached the exam."""
    for name, i in sorted(st["ideas"].items()):
        old = i.get("practice") or {}
        if i.get("data") != ENGINE or "trades" not in old or old.get("engine_mode", 1) == ENGINE_MODE:
            continue
        if i["stage"] not in ("practice_reject", "practice_pass", "skeptic_rejected", "skeptic_failed", "accepted"):
            continue
        v = old.get("engine_mode", 1)
        if v == 2 and ENGINE_MODE == 3 and not open_at_close(os.path.join(ROOT, "backtests", "engine_trades", f"{name}_practice.csv")):
            old["engine_mode"] = 3   # v3 only adds the 16:00 flat: with nothing open then, the v2 run is the v3 run
            event(st, name, "simulator config v2 -> v3 (flat at the 16:00 close): no trade was open at 16:00, so the"
                            " result stands unchanged (no re-run, no new trial)")
            continue
        i[f"practice_v{v}"] = i.pop("practice")
        review = os.path.join(ROOT, "reviews", f"{name}.md")
        if os.path.exists(review):
            os.replace(review, os.path.join(ROOT, "reviews", f"{name}.engine{v}.md"))
        i.pop("skeptic_tries", None)
        i["stage"] = "coded"
        event(st, name, f"simulator config changed (v{v} -> v{ENGINE_MODE}: regular hours, flat at the 16:00 close): practice "
                        f"runs again, old result kept as practice_v{v}")


def step(st, action, name):
    i = st["ideas"][name]
    rule_file = os.path.join(ROOT, "backtests", "agent_rules", f"{name}.py")
    if i.get("data") == ENGINE:
        rule_file = os.path.join(ROOT, i["spec"])
    if action == "quant":
        st["agent_runs"] += 1
        i["tries"] += 1
        if i["data"] == PANEL:
            task = (f"Implement the idea card {i['card']} as ONE new file backtests/agent_rules/{name}.py.\n"
                    f"Rule: {i['rule']}\nRead the card's Caveats: they define every indicator name.\n"
                    f"Data: {PANEL} (long format: date, ticker, open, high, low, close, volume; it stops before {EXAM} here)."
                    f" Your function does NOT read it: the desk builds the panel and calls\n"
                    f"  def rule_{name}(p):   with p a dict of DataFrames indexed by date, one column per ticker:"
                    f" p['open'], p['high'], p['low'], p['close'], p['volume'], and p['admitted'] (True when the stock is"
                    f" in the S&P 500 on that date and has a bar).\n"
                    f"Return a DataFrame shaped like p['close'] with 1 = hold that stock, 0 = not, decided at each daily CLOSE"
                    f" using only rows up to that date (the desk holds it from that close to the next, equal weight, 0.1% per"
                    f" side). End the file with  RULES = {{\"{name}\": rule_{name}}}.\n"
                    f"Only import numpy, pandas and math. No file reading, no shift(-k), no centered windows, no statistics"
                    f" over the whole series. A 'hold N days' exit is a holding count per stock.\n"
                    f"Check it runs: python -c \"import sys; sys.path.insert(0,'.'); import pandas as pd, importlib.util as u;"
                    f" from backtests.sweep import panel, members; s=u.spec_from_file_location('r','backtests/agent_rules/{name}.py');"
                    f" m=u.module_from_spec(s); s.loader.exec_module(m); d=pd.read_csv('{PANEL}', parse_dates=['date']);"
                    f" d=d[d.date>='2018-01-01']; p=panel(d, members()); x=m.RULES['{name}'](p); print(x.shape, x.values.sum())\"\n"
                    f"Do NOT score it, do NOT log trials, do NOT edit any other file: the desk manager scores it.")
        else:
          task = (f"Implement the idea card {i['card']} as ONE new file backtests/agent_rules/{name}.py.\n"
                f"Rule: {i['rule']}\n"
                f"Data: {i['data']} with columns {COLUMNS.get(i['data'], '?')}. In this sandbox it stops before {EXAM}.\n"
                f"The file must define  def rule_{name}(d):  returning a pandas Series indexed like d: 1 = long, 0 = flat,"
                f" -1 = short, decided at the CLOSE of each bar using only rows up to that bar (the backtester trades it on"
                f" the next bar and charges 0.1% per side). End the file with  RULES = {{\"{name}\": rule_{name}}}.\n"
                f"Only import numpy, pandas and math. No file reading, no shift(-k), no centered windows, no statistics"
                f" over the whole series (each bar may only use the past). A 'sell N bars later' exit is a holding count.\n"
                f"Check it runs: python -c \"import pandas as pd, importlib.util as u; s=u.spec_from_file_location('r','backtests/agent_rules/{name}.py');"
                f" m=u.module_from_spec(s); s.loader.exec_module(m); d=pd.read_csv('{i['data']}', index_col=0, parse_dates=True);"
                f" x=m.RULES['{name}'](d); print(len(x), x.abs().sum())\"\n"
                f"Do NOT score it, do NOT log trials, do NOT edit any other file: the desk manager scores it.")
        ok, msg = run_agent("quant", task, name, {"MAX_TURNS": "25"})
        if "agent exit -15" in msg or "agent exit -9" in msg:   # stopped by us (restart/shutdown): not the agent's fault
            i["tries"] -= 1
            st["agent_runs"] -= 1
            event(st, name, "quant run interrupted by a stop: not counted")
            return
        if ok and os.path.exists(rule_file):
            i["stage"] = "coded"
        elif i["tries"] >= MAX_QUANT_TRIES:
            i["stage"] = "quant_failed"
        event(st, name, f"quant try {i['tries']}: {msg} -> {i['stage']}")
    elif action == "practice":
        res, note = score_engine(name, i, "practice") if i["data"] == ENGINE else score(name, i["data"], "practice")
        if res is None:
            i["stage"] = "score_failed"
        else:
            i["practice"], i["sha"] = res, sha(rule_file)
            i["stage"] = "practice_pass" if res["pass"] else "practice_reject"
        event(st, name, f"{note} -> {i['stage']}")
    elif action == "skeptic":
        st["agent_runs"] += 1
        p = i["practice"]
        if i["data"] == ENGINE:
            task = (f"Review the intraday idea {name}: card {i['card']}, spec {i['spec']} (rustish's simulator ran it as-is),"
                    f" practice trades in backtests/engine_trades/{name}_practice.csv ({p.get('overnight', '?')} held"
                    f" overnight, {p.get('after_hours', '?')} entered outside regular hours: gap and borrow risk the"
                    f" costs don't model) (columns symbol, signal_ts, entry_ts,"
                    f" entry_price, exit_ts, exit_price, exit_reason, short, session).\n"
                    f"The desk scored it on PRACTICE data ({p['window'][0]}..{p['window'][1]}, universe {i['universe']}):"
                    f" trades={p['trades']} t={p['t']:.2f} bar={p['bar']:.2f} mean net per trade={p['mean_net']*100:.3f}%"
                    f" after 0.1% per side, and rustish's causality check was clean.\n"
                    f"1. Does the spec do what the card says? 2. Is the result an artifact: a few symbols or days doing all the"
                    f" work, one exit_reason carrying it, prices that look unfillable (penny stocks, halts, the first minute"
                    f" of the open), shorts on stocks you could not borrow? Use pandas on the CSV (group by symbol, month,"
                    f" exit_reason, session). Re-score with: python scripts/score_trades.py"
                    f" backtests/engine_trades/{name}_practice.csv {p.get('trials', 1)}\n"
                    f"Write ONE new file reviews/{name}.md with your findings and END it with exactly [ACCEPTED] or"
                    f" [REJECTED] plus the reason. Never 'looks promising'. Edit nothing else.")
        else:
          task = (f"Review backtests/agent_rules/{name}.py against its idea card {i['card']}.\n"
                f"The desk manager scored it on PRACTICE data (before {EXAM}): trades={p['trades']} t={p['t']:.2f} "
                f"bar={p['bar']:.2f}, and its automatic no-peek check passed.\n"
                f"1. Does the code do what the card's rule says? 2. Can any line see the future (shift(-k), centered or"
                f" full-series statistics, index tricks, fills from later rows)? 3. Is the result plausible, or an artifact"
                f" (few bars doing all the work, a column misread)? Re-run it yourself on {i['data']} (it stops before {EXAM}):"
                f" python scripts/score_rule.py backtests/agent_rules/{name}.py {name} {i['data']} practice {p.get('trials', 1)}\n"
                f"Write ONE new file reviews/{name}.md with your findings, citing file and line, and END it with exactly"
                f" [ACCEPTED] or [REJECTED] plus the reason. Never 'looks promising'. Edit nothing else.")
        ok, msg = run_agent("skeptic", task, name, {"MAX_TURNS": "20"})
        path = os.path.join(ROOT, "reviews", f"{name}.md")
        verdict = review_verdict(open(path).read()) if os.path.exists(path) else None
        i["stage"] = {"ACCEPTED": "accepted", "REJECTED": "skeptic_rejected"}.get(verdict, i["stage"])
        if verdict is None:
            i["skeptic_tries"] = i.get("skeptic_tries", 0) + 1
            if i["skeptic_tries"] >= 2:
                i["stage"] = "skeptic_failed"
        event(st, name, f"skeptic: {msg} -> {i['stage']}")
    elif action == "exam":
        if i.get("exam"):
            i["stage"] = "exam_done"
            event(st, name, "exam already run once: never again")
        elif not i.get("exam_clean", True) and not i.get("exam_ok_by_human"):
            i["stage"] = "exam_unclean"
            event(st, name, "card says Exam-clean: no -> waiting for your decision, no exam run")
        elif not os.path.exists(rule_file) or sha(rule_file) != i.get("sha"):
            i["stage"] = "changed_after_review"
            event(st, name, "rule file changed after practice/review: no exam")
        else:
            res, note = score_engine(name, i, "exam") if i["data"] == ENGINE else score(name, i["data"], "exam")
            i["exam"] = res or {"error": note}
            i["stage"] = "CANDIDATE" if res and res["pass"] else "exam_reject"
            event(st, name, f"{note} -> {i['stage']}" + (" (Skeptic review, then YOU decide on the playbook)"
                                                           if i["stage"] == "CANDIDATE" else ""))


def report(st):
    st["blockers"] = [{"what": w, "fix": f} for w, f in blockers(st["ideas"], budget_left=st["agent_runs"] < MAX_AGENT_RUNS,
                                                                  **probes())]
    rows = ["# Desk manager", "", f"Updated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M UTC} · agent runs today "
            f"{st['agent_runs']}/{MAX_AGENT_RUNS} · paused: {'yes' if os.path.exists(PAUSE) else 'no'}", "",
            f"## Blockers: need you ({len(st['blockers'])})", ""]
    rows += [f"- **{b['what']}**: {b['fix']}" for b in st["blockers"]] or ["None. Everything that can move is moving."]
    rows += ["", "## Pipeline", "", "| Idea | Stage | Data | Practice | Exam |", "|---|---|---|---|---|"]
    for n, i in sorted(st["ideas"].items()):
        pr, ex = i.get("practice") or {}, i.get("exam") or {}
        rows.append(f"| {n} | {i['stage']} | `{i.get('data') or '-'}` | "
                    f"{'t=%.2f, %d trades' % (pr['t'], pr['trades']) if 'trades' in pr else '-'}"
                    f"{' (excess t=%.2f)' % pr['t_excess'] if 't_excess' in pr else ''} | "
                    f"{'t=%.2f, %d trades' % (ex['t'], ex['trades']) if 'trades' in ex else '-'} |")
    rows += ["", "## Recent events", ""] + [f"- {e}" for e in st.get("events", [])[-20:][::-1]]
    with open(REPORT, "w") as f:
        f.write("\n".join(rows) + "\n")


def hand_coded(st):
    """A quant_failed idea whose rule file now exists was coded by hand (the blocker's own fix): score it."""
    for name, i in st["ideas"].items():
        if i["stage"] == "quant_failed" and os.path.exists(os.path.join(ROOT, "backtests", "agent_rules", f"{name}.py")):
            i["stage"] = "coded"
            event(st, name, f"backtests/agent_rules/{name}.py appeared after the Quant agent failed: coded by hand, "
                            "practice runs next (the Skeptic still reviews it)")


def tick(st):
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    if st.get("day") != today:
        st["day"], st["agent_runs"] = today, 0
    # import whenever no scoring is queued and the agent backlog is small: intraday (lab) ideas need no agent, and
    # daily ideas wait for the Quant, so at most AGENT_BACKLOG of those pile up
    did = False
    queued = [n for n, i in st["ideas"].items() if i["stage"] in ("coded", "accepted")]
    waiting = [n for n, i in st["ideas"].items() if i["stage"] in ("new", "practice_pass")]
    if not queued and len(waiting) < AGENT_BACKLOG and not st.get("imports_done") and not os.path.exists(PAUSE):
        import import_rustish
        try:
            got = import_rustish.write_next()
        except Exception as e:
            got = None
            log(f"rustish import failed: {type(e).__name__}: {e}")
        if got:
            did = True
            kind = "intraday, runs in rustish's engine" if got.startswith("lab_") else "daily idea, the Quant codes it"
            event(st, got, f"queue empty: imported from rustish ({kind})")
        else:
            st["imports_done"] = today   # nothing left: look again tomorrow (rustish may add ideas)
    if st.get("imports_done") and st["imports_done"] != today:
        st.pop("imports_done")
    sync_cards(st)
    hand_coded(st)
    rescore_engine(st)
    requeue_engine(st)
    while not _stop and not os.path.exists(PAUSE):
        agent_ok = st["agent_runs"] < MAX_AGENT_RUNS and vllm_up()
        act = next_action(st["ideas"], agent_ok, engine_ok=not filling())
        if act is None:
            break
        did = True
        st["current"] = {"action": act[0], "name": act[1],
                         "since": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        save_state(st)   # the status page shows the step in progress
        refresh_running()
        try:
            step(st, *act)
        finally:
            st.pop("current", None)
        save_state(st)
        refresh_running()
        report(st)
        if act[0] in ("quant", "skeptic"):
            break  # one agent run per pass: the next pass comes BUSY_PAUSE later
    if not did and idle_scout_due(st, today) and not os.path.exists(PAUSE):
        did = True
        idle_scout(st, today)
    save_state(st)
    report(st)
    return did


def refresh_running():
    """Rewrite the status page's Running now section now (it is also refreshed every minute by the heartbeat)."""
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "status_page.py"), "--running"], cwd=ROOT,
                       capture_output=True, timeout=50)
    except Exception:
        pass


def idle_scout_due(st, today):
    """Nothing to score, import or hand to an agent: the Scout looks for new ideas (budget and once-a-day permitting)."""
    if st.get("imports_done") != today:
        return False
    if any(i["stage"] in ("new", "coded", "accepted", "practice_pass") for i in st["ideas"].values()):
        return False
    if st.get("idle_scout_day") == today and st.get("idle_scouts", 0) >= IDLE_SCOUTS_PER_DAY:
        return False
    return st["agent_runs"] < MAX_AGENT_RUNS and vllm_up()


def idle_scout(st, today):
    """scripts/scout_weekly.sh (local model, Firecrawl web tools, at most 3 cards copied back) on an idle desk."""
    if st.get("idle_scout_day") != today:
        st["idle_scout_day"], st["idle_scouts"] = today, 0
    st["idle_scouts"] += 1
    st["agent_runs"] += 1
    st["current"] = {"action": "scout", "name": "idle desk",
                     "since": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    save_state(st)
    before = set(glob.glob(os.path.join(ROOT, "ideas", "*.md")))
    try:
        with open(os.path.join(ROOT, "logs", "scout_idle.log"), "a") as f:
            r = subprocess.run([os.path.join(ROOT, "scripts", "scout_weekly.sh")], cwd=ROOT, stdout=f, stderr=subprocess.STDOUT,
                               env=dict(os.environ, PATH=os.path.expanduser("~/.local/bin") + ":/usr/local/bin:/usr/bin:/bin"),
                               timeout=AGENT_TIMEOUT)
        new = sorted(os.path.basename(p)[:-3] for p in set(glob.glob(os.path.join(ROOT, "ideas", "*.md"))) - before)
        log(f"idle scout: exit {r.returncode}, new cards: {', '.join(new) or 'none'} (logs/scout_idle.log)")
    except subprocess.TimeoutExpired:
        log("idle scout: timed out")
    finally:
        st.pop("current", None)


def main(argv=None):
    global _stop
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)
    os.chdir(ROOT)
    st = load_state()
    if a.status:
        print(open(REPORT).read() if os.path.exists(REPORT) else "no report yet")
        return
    def stop(*_):
        global _stop
        _stop = True
        log("stop requested: finishing the current step")
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    log(f"desk manager started (pid {os.getpid()}), tick {TICK}s, max {MAX_AGENT_RUNS} agent runs/day")

    def beat():   # every minute while the process lives, also during a long step (an agent run can take an hour)
        import threading
        while True:
            with open(HEARTBEAT, "w") as f:
                f.write(dt.datetime.now(dt.timezone.utc).isoformat())
            try:  # keep the status page's Running now section current between its 10-minute rebuilds
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "status_page.py"), "--running"],
                               cwd=ROOT, capture_output=True, timeout=50)
            except Exception:
                pass
            threading.Event().wait(60)
    def schedule():   # the desk's timed jobs (no cron): each starts as its own systemd unit, see desk_schedule.py
        import threading
        import desk_schedule
        while True:
            try:
                desk_schedule.run_due(log)
            except Exception as e:
                log(f"schedule: {type(e).__name__}: {e}")
            now = time.time()
            threading.Event().wait(60 - now % 60 + 2)   # just after each minute starts
    import threading
    threading.Thread(target=beat, daemon=True).start()
    threading.Thread(target=schedule, daemon=True).start()
    while not _stop:
        did = False
        try:
            did = tick(st)
        except Exception as e:  # keep running; the error is logged and the step retried next pass
            log(f"tick failed: {type(e).__name__}: {e}")
        if a.once:
            break
        pause = BUSY_PAUSE if did else TICK
        st["pace"] = {"busy": bool(did), "next": (dt.datetime.now(dt.timezone.utc)
                                                  + dt.timedelta(seconds=pause)).isoformat(timespec="seconds")}
        save_state(st)
        refresh_running()
        for _ in range(pause):   # busy: straight on to the next step; idle: wait
            if _stop:
                break
            time.sleep(1)
    log("desk manager stopped")


if __name__ == "__main__":
    main()
