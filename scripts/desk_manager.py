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
  - at most MAX_AGENT_RUNS agent runs per UTC day (None: no cap); nothing runs while logs/MANAGER_PAUSE exists
BLOCKERS: anything only a person can fix (a card with no data, an agent that failed twice, the model or Firecrawl
down, a CANDIDATE waiting for your decision...) is listed with what to do at the top of reports/manager.md,
in reports/manager_state.json["blockers"], and as a warning on the status page.
State: reports/manager_state.json. Report: reports/manager.md. Heartbeat: logs/manager_heartbeat.
Timed jobs (paper step, Coach, refresh, minute-cache top-up, re-score, Scout, status page): scripts/desk_schedule.py, run from a thread here
(no cron), each as its own systemd user unit desk-job-<key>.
GOAL (scripts/desk_agents.GOAL): find an edge, one rule through practice, the Skeptic and its single exam run.
Agents toward it (agents/*.md, scripts/desk_agents.py; each runs in the local_agent.sh sandbox, and its KIND, not its
prompt, decides what the allowlist copies back):
  - ideas agents (the Analyst first): on an idle desk, each up to its runs_per_day, they study why ideas fail
    (data and practice trade lists, cut before the exam; web evidence) and write at most 3 cards + one note
  - code agents (the Coder first): code a new card (try 2 goes to the next code agent, if any), and repair ONCE a rule
    whose scoring crashed (no real result exists, so the file may be replaced; the re-score is a new trial)
  - the Director (agents/director.md, locked): after each new rejection study, at most once a day and while no
    CANDIDATE waits, reads the scoreboard (reports/agents.md) and changes ONE agent: edits, creates or retires it
ENSEMBLES (scripts/ensembles.py, docs/ensembles_step2.md): standing teams with one question each (ensembles/<name>/:
your brief, the ensemble's private append-only memory, notes, plain-code state). A turn = one run of the brief's lead
agent; due when open, under its budgets and something is new for it. Stop rule: rejects in a row or total_runs pause
it and ask you on the board. Free ideas agents (the Analyst) pause while any ensemble is open.
PARALLEL: agent jobs run in threads, each in a slot with its own Hermes profile (slot 0: ~/.hermes-desk, shared with
the scheduled Coach and Scout; slot k: ~/.hermes-desk-slot<k+1>), within agents/manager.json: max_ideas (3) different
ideas worked on at once and max_runs (3) agent runs at once; the Director may change both. Copies of one agent
(parallel: in its frontmatter) work on the SAME idea: code copies race on one card (first valid file wins), ideas
copies take the same brief, each leading with a different study finding. Scoring and exams stay one at a time here.
Learning loop: after every STUDY_EVERY new practice verdicts, scripts/rejection_study.py (plain code) measures why the
ideas fail (reports/rejection_study.md); the ideas agents and the Director read it. When no ideas agent is due, the web
Scout (scripts/scout_weekly.sh) looks further.

ENGINE ideas (intraday, imported from rustish strategies/lab): no Quant step. The frozen spec in
backtests/engine_specs/<name>.json is run by rustish's own simulator (desk_export, built on the rustish desk-export
branch) on minute bars, in a docker container: read-only, no .env, no broker keys, only DATABASE_URL (read-only
use), the bar cache and the desk's own simulator config (backtests/engine_config/autobot.json: regular-hours
entries, rustish's pre-exam guard defaults), all read-only; it writes only the trade list. The desk scores the trade list itself (scripts/score_trades.py):
no cost in testing (greg, 2026-12-28), t-stat per trade above the luck bar, daily-average t > 2, >= 100 trades, rustish's causality check clean.
Practice = 2024-04-01..2026-10-31, exam = 2026-11-01 onward, once, for the spec whose sha the Skeptic saw.
"""
import argparse, contextlib, datetime as dt, glob, hashlib, json, os, re, signal, subprocess, sys, tempfile, threading, time, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
EXAM = "2026-11-01"
TICK = 600                      # seconds between passes when there is nothing to do
BUSY_PAUSE = 5                  # seconds between passes while there is work (keep the desk busy)
MAX_AGENT_RUNS = None           # local model runs per UTC day; None: no cap (the human, 2026-12-27): the slots
                                # (agents/manager.json) and the resource watch's hold (logs/RESOURCE_HOLD) set the pace
AGENT_BACKLOG = 2               # import more only while fewer ideas than this wait for an agent (Quant / Skeptic)
IDLE_SCOUTS_PER_DAY = None      # (None: no cap) Scout runs when nothing is left to import or score: first the improvement Scout
                                # (answers the latest rejection study), then the web Scout (what moved the markets)


def cap_room(n, cap):
    """How many more runs a cap allows (None: no cap)."""
    return float("inf") if cap is None else cap - n


def show_cap(cap):
    return "no cap" if cap is None else cap


STUDY_EVERY = 10                # re-run scripts/rejection_study.py after this many new practice verdicts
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
RESOURCE_HOLD = os.path.join(ROOT, "logs", "RESOURCE_HOLD")   # written and removed by scripts/resource_watch.py
NAME = re.compile(r"^[a-z][a-z0-9_]{1,40}$")

# card text -> data file (the agents get the same file cut before the exam)
DATASETS = {
    "sp500": "data/sp500_daily.csv",
    "funding": "data/ETHUSDT_1h_funding.csv",
    "eth": "data/ETHUSDT_1h.csv",
    "soxl_rth": "data/SOXL_1h_rth.csv",
    "soxl_30m": "data/SOXL_30m_rth.csv",
    "soxl_daily": "data/SOXL_SOXX_1d.csv",
    "minute": "data/minute_sip",
}
# Markets the human does not trade (greg, 2026-12-28: "i don't buy eth, so stop that"): a card on this data is parked,
# not coded or scored, and agents are not offered it. The files stay (old trials and tests read them).
OFF_DATA = {DATASETS["eth"]: "the human does not trade ETH", DATASETS["funding"]: "the human does not trade ETH"}
OFFERED = [f for f in DATASETS.values() if f not in OFF_DATA]   # what agents are told the desk has
PANEL = "data/sp500_daily.csv"
MINUTE = "data/minute_sip"   # a FOLDER of <TICKER>_1m.csv (practice, ends before the exam); exam twin: data/minute
COLUMNS = {
    PANEL: "S&P 500 daily panel (rule gets wide frames, see below)",
    "data/ETHUSDT_1h_funding.csv": "time (index), open, high, low, close, volume, funding (hourly bars, ETHUSDT)",
    "data/ETHUSDT_1h.csv": "time (index), open, high, low, close, volume (hourly bars, ETHUSDT)",
    "data/SOXL_1h_rth.csv": "time (index), open, high, low, close, volume (hourly bars, SOXL regular hours)",
    "data/SOXL_30m_rth.csv": "time (index, UTC bar START), open, high, low, close, volume (30-minute bars, SOXL regular"
                             " hours 09:30-16:00 ET, 13 a day, from 2022-03; resample them for 1h/2h/4h, a day's last"
                             " close is its daily close)",
    "data/SOXL_SOXX_1d.csv": "date (index), close, open, soxx (daily SOXL bars; soxx = SOXX close; NO volume)",
    MINUTE: "1-minute bars of 20 tickers (folder: one <TICKER>_1m.csv each, timestamp (index, UTC bar START), open, high,"
            " low, close, volume; pre-market from 04:00 ET; AAPL AMD AMZN AVGO GOOG GOOGL INTC IWM LITE META MRVL MSFT MU"
            " NVDA QQQ SNDK SOXL SPCX SPY TSLA; mostly 2024-04..2026-10)",
}
_stop = False

# --- parallel agent runs ------------------------------------------------------------
HERMES_BASE = os.path.expanduser(os.environ.get("HERMES_HOME", "~/.hermes-desk"))
LOCK = threading.Lock()   # the manager state: held by whoever changes it, released around long subprocesses
_tl = threading.local()   # .held: this thread holds LOCK; .slot: its agent slot; .slots: its job's slots; .applied
_slots = {}               # slot -> the job in it {"action", "name", "agent", "since"}
_threads = []
_wake = threading.Event() # a job finished (or a stop): the main loop looks again now


@contextlib.contextmanager
def locked():
    LOCK.acquire()
    _tl.held = True
    try:
        yield
    finally:
        _tl.held = False
        LOCK.release()


@contextlib.contextmanager
def released():
    """Let other threads change the state while this one waits on a subprocess (no-op if it doesn't hold the lock)."""
    held = getattr(_tl, "held", False)
    if held:
        _tl.held = False
        LOCK.release()
    try:
        yield
    finally:
        if held:
            LOCK.acquire()
            _tl.held = True


def slot_home(k):
    """Each slot has its own Hermes profile (local_agent.sh rewrites the profile per run and locks it). Slot 0 is the
    default profile, shared with the scheduled Coach and Scout (they queue behind its lock)."""
    return HERMES_BASE if k == 0 else f"{HERMES_BASE}-slot{k + 1}"


def limits():
    """(max_ideas, max_runs) from agents/manager.json (the Director may change them); DESK_PARALLEL overrides max_runs."""
    import desk_agents as DA
    s = DA.settings(ROOT)
    return s["max_ideas"], int(os.environ.get("DESK_PARALLEL", s["max_runs"]))


def free_slots():
    return [k for k in range(limits()[1]) if k not in _slots]


def ideas_in_work():
    """Different ideas being worked on now (copies on one idea count once; the Director is not an idea)."""
    return {v["name"] for v in _slots.values() if v.get("idea")}


def busy_names():
    return {v["name"] for v in _slots.values()}


def run_parallel(ks, fn):
    """fn(idx, slot) in one thread per slot, each holding the state lock except inside its subprocesses.
    Called by a job thread that holds the lock; returns the results in slot order (an exception is returned, not raised)."""
    res = {}
    def member(idx, k):
        with locked():
            _tl.slot = k
            try:
                res[idx] = fn(idx, k)
            except Exception as e:
                log(f"agent slot {k}: {type(e).__name__}: {e}")
                res[idx] = e
    ts = [threading.Thread(target=member, args=(idx, k), name=f"slot-{k}") for idx, k in enumerate(ks)]
    for t in ts:
        t.start()
    with released():
        for t in ts:
            t.join()
    return [res.get(idx) for idx in range(len(ks))]


def log(msg):
    print(f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ} {msg}", flush=True)


# --- pure helpers (tested) ----------------------------------------------------------
def pick_data(text):
    """The dataset a card's 'Data that tests it' names, or None when it needs data the desk lacks."""
    t = (text or "").lower()
    if engine_spec(text):
        return ENGINE
    if minute_panel(text):
        return MINUTE   # 1-/5-minute bars across the 20 tickers (never the daily panel)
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


def minute_panel(text):
    """A card that needs minute bars across many tickers (data/minute_sip, data/minute)."""
    return bool(re.search(r"data/minute|(?<![\d.])[15][- ]?(m|min|minute)\b", (text or "").lower()))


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
    platform = os.path.dirname(os.path.dirname(os.path.dirname(binary)))
    compiled_strategies = os.path.join(platform, "strategies")
    ro = [(binary, "/desk/desk_export"), (spec, "/desk/spec.json"), (cache, cache), (cache + "_iex", cache + "_iex"),
          (strategies, compiled_strategies)]
    cmd = ["docker", "run", "--rm", "--read-only", "--network=host", "--memory=24g", "--cpus=8", "--cap-drop=ALL",
           "--security-opt=no-new-privileges", "--user", f"{os.getuid()}:{os.getgid()}", "--tmpfs", "/tmp"]
    for src, dst in ro:
        if os.path.exists(src):
            cmd += ["-v", f"{src}:{dst}:ro"]
    # it opens them as <manifest>/../../strategies/...: the kernel walks "..", so apps/server must exist in the
    # container too (an empty read-only tmpfs), or the strategies/lab sub-specs of a regime spec are not found
    cmd += ["--tmpfs", f"{os.path.join(platform, 'apps', 'server')}:ro,size=4k"]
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


AGENT_ACTIONS = (("practice_pass", "skeptic"), ("repair", "repair"), ("new", "quant"))


def next_agent_action(ideas, busy=(), order=None):
    """(action, name) of the next idea that needs an agent and none is on it yet; None if none.
    order(names) -> names in queue order (the fair queue, scripts/services.py); default: by name."""
    for stage, action in AGENT_ACTIONS:
        names = [n for n in ideas if n not in busy and ideas[n]["stage"] == stage]
        if names:
            return action, (order(names) if order else sorted(names))[0]
    return None


def next_action(ideas, agent_ok, engine_ok=True, busy=()):
    """(action, name) for the next step, deterministic steps first; None when there is nothing to do.
    engine_ok=False (the minute cache is being filled) holds back practice and exam runs of engine ideas.
    busy: ideas an agent is working on right now (skipped)."""
    order = [n for n in sorted(ideas) if n not in busy]
    for stage, action in (("accepted", "exam"), ("coded", "practice")):
        for n in order:
            if ideas[n]["stage"] == stage and (engine_ok or ideas[n].get("data") != ENGINE):
                return action, n
    return next_agent_action(ideas, busy) if agent_ok else None


def review_verdict(text):
    """ACCEPTED / REJECTED from the LAST verdict tag in a review, or None."""
    tags = re.findall(r"\[(ACCEPTED|REJECTED)\]", text or "")
    return tags[-1] if tags else None


FIX = {
    "quant_failed": "the Quant agent failed {tries} times ({last}). Code it by hand in backtests/agent_rules/{name}.py, "
                    "or make the rule in {card} simpler",
    "score_failed": "scoring crashed ({last}). Check the rule file and docker image {image}",
    "skeptic_failed": "the Skeptic agent gave no usable verdict twice (none written, or written without running the "
                      "re-score: reviews/{name}.unverified-*.md). Review it yourself (or with the Claude Skeptic)",
    "changed_after_review": "backtests/agent_rules/{name}.py changed after it was scored: save the change under a new "
                            "rule name (new card), it can't take the exam",
    "CANDIDATE": "PASSED the exam. Your decision: Skeptic review, then promote it in playbook.md or not",
    "exam_unclean": "passed practice and the Skeptic, but its card says it may be tuned on exam data (Exam-clean: no). "
                    "Your call: stop the manager, set \"exam_ok_by_human\": true and stage \"accepted\" for it in "
                    "reports/manager_state.json, start it again; or leave it",
}


def blockers(ideas, paused=False, model_up=True, firecrawl_up=True, image_ok=True, free_gb=99.0, budget_left=True,
             questions=(), hold=None):
    """[(name, what to do)] for everything only a person can unblock. Pure: the probes are passed in.
    questions: open board questions to you (scripts/board.py open_questions)."""
    out = []
    for q in questions:
        out.append((f"question #{q['id']} from {q['from']}",
                    f"{' '.join(q['body'].split())[:300]} · answer: python scripts/board.py reply {q['id']} \"...\""))
    if paused:
        out.append(("manager", "paused by logs/MANAGER_PAUSE: remove the file to resume"))
    if hold:
        out.append(("resources", f"desk held by scripts/resource_watch.py: {hold[:200]}. It clears by itself when the"
                                 " machine recovers (logs/resources/ has the samples)"))
    waiting = [n for n, i in ideas.items() if i["stage"] in ("new", "practice_pass", "repair")]
    if waiting and not model_up:
        out.append(("vLLM", f"the local model is not answering at {VLLM}, {len(waiting)} idea(s) wait for an agent: "
                            "start it (opus/local-llm.md)"))
    if waiting and model_up and not budget_left:
        out.append(("budget", f"{show_cap(MAX_AGENT_RUNS)} agent runs used today, {len(waiting)} idea(s) wait: resumes at {utc_midnight_pt()} (00:00 UTC) "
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
    try:
        with open(RESOURCE_HOLD) as f:
            hold = f.read().strip() or "held"
    except OSError:
        hold = None
    return {"hold": hold, "paused": os.path.exists(PAUSE), "model_up": up(VLLM + "/models"), "firecrawl_up": up("http://127.0.0.1:3002/"),
            "image_ok": image, "free_gb": shutil.disk_usage(ROOT).free / 1e9}


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# --- Pacific time for display (state, logs and the board keep UTC) ----------------------
from zoneinfo import ZoneInfo  # noqa: E402
PT = ZoneInfo("America/Los_Angeles")


def pt_now():
    return dt.datetime.now(PT)


def pt_event(e):
    """An event line '2026-12-26 18:46:42Z name: msg' with its time shown in Pacific time."""
    m = re.match(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}(?::\d{2})?)Z (.*)", e, re.S)
    if not m:
        return e
    t = dt.datetime.fromisoformat(m.group(1)).replace(tzinfo=dt.timezone.utc).astimezone(PT)
    return f"{t:%Y-%m-%d %H:%M:%S} PT {m.group(2)}"


def utc_midnight_pt():
    """When the UTC day (the agent-run budget's day) next starts, in Pacific time, e.g. '16:00 PT'."""
    n = dt.datetime.now(dt.timezone.utc)
    nxt = (n + dt.timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return f"{nxt.astimezone(PT):%H:%M} PT"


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
    import desk_agents as DA
    coded = {r["name"] for p in glob.glob(os.path.join(ROOT, "backtests", "*.py"))
             for r in SP.rule_catalog(open(p, encoding="utf-8").read())}
    for path in sorted(glob.glob(os.path.join(ROOT, "ideas", "*.md"))):
        fields = SP.parse_card(open(path, encoding="utf-8").read())
        name = SP.card_rule(fields, os.path.basename(path)[:-3])
        if name in st["ideas"] and st["ideas"][name]["stage"] == "blocked":   # the old name of 'parked'
            st["ideas"][name]["stage"] = "parked"
            st["ideas"][name].setdefault("parked_why", "its data is not on the desk")
        if name in st["ideas"] and st["ideas"][name]["stage"] == "parked" and not st["ideas"][name].get("never_fired"):
            text = fields.get("Data that tests it", "")
            spec = engine_spec(text)
            if pick_data(text) and pick_data(text) not in OFF_DATA and (not spec or os.path.exists(os.path.join(ROOT, spec[0]))):
                old = st["ideas"].pop(name)   # card edited, or the desk gained its data: start it again
                event(st, name, f"its data is on the desk now (was parked on {old.get('data_text', '')[:60]!r}): re-added")
        if name in st["ideas"]:
            st["ideas"][name].setdefault("data_text", fields.get("Data that tests it", "")[:160])
            st["ideas"][name].setdefault("by", DA.by_of(st, name))
        if name in coded or name in st["ideas"] or not NAME.match(name):
            continue
        data = pick_data(fields.get("Data that tests it", ""))
        off = OFF_DATA.get(data)
        if off:
            data = None
        if data == ENGINE:
            spec, universe = engine_spec(fields["Data that tests it"])
            if not os.path.exists(os.path.join(ROOT, spec)):
                data = None
        st["ideas"][name] = {"stage": "new" if data else "parked", "data": data, "tries": 0,
                             "exam_clean": not fields.get("Exam-clean", "yes").lower().startswith("no"),
                             "data_text": fields.get("Data that tests it", "")[:160],
                             "card": os.path.relpath(path, ROOT), "rule": fields.get("Rule (ONE sentence)", ""),
                             "variants": fields.get("Variants", "")[:600],
                             "by": DA.by_of(st, name)}
        if data == ENGINE:   # nothing to code: rustish's simulator runs the frozen spec as-is
            st["ideas"][name].update(stage="coded", spec=spec, universe=universe)
        if not data:
            st["ideas"][name]["parked_why"] = off or "its data is not on the desk"
        event(st, name, f"added from {os.path.basename(path)}" + ("" if data else f": PARKED, {off or 'waiting for data the desk does not have'}"))
        import board
        board.safe_post(board.DESK, ["all"], "idea", f"new card {name} by {st['ideas'][name]['by']}"
                        + ("" if data else f": PARKED, {off or 'its data is not on the desk'}"), [os.path.relpath(path, ROOT)], root=ROOT)
        if os.path.exists(os.path.join(ROOT, "backtests", "agent_rules", f"{name}.py")):
            st["ideas"][name]["stage"] = "coded"


# --- steps ---------------------------------------------------------------------------
def vllm_up():
    try:
        with urllib.request.urlopen(VLLM + "/models", timeout=5):
            return True
    except Exception:
        return False


def run_agent(role, task, name, extra_env, allow_role=None, allow_args=(), agent=None):
    """local_agent.sh in its sandbox, then the allowlist copy-back for this role and name. Returns (ok, report).
    role: a .claude/agents name or an agents/*.md path; allow_role: the allowlist role (default: role).
    agent: the agent's board name: its task gets its Board messages, and its board/outbox.jsonl is posted as it."""
    if agent:
        import board
        task = f"{task}\n\n{board.board_block(agent, root=ROOT)}"
        allow_args = (*allow_args, "--agent", agent)
    from apply_allowlist import main as apply
    fd, sbfile = tempfile.mkstemp()
    os.close(fd)
    _tl.applied, _tl.rejected, _tl.log = [], [], None
    _tl.run = (slot_home(getattr(_tl, "slot", 0)), time.time())   # where and when: scripts/transcripts.py finds the session
    env = dict(os.environ, LOCAL_AGENT_SANDBOX_FILE=sbfile, LOCAL_AGENT_DATA_BEFORE=EXAM, HERMES_HOME=slot_home(getattr(_tl, "slot", 0)),
               PATH=os.path.expanduser("~/.local/bin") + ":/usr/local/bin:/usr/bin:/bin", **extra_env)
    env.pop("DATABASE_URL", None)
    try:
        with released():   # the run takes minutes to an hour: other slots and the scorer go on meanwhile
            r = subprocess.run([os.path.join(ROOT, "scripts", "local_agent.sh"), role, task], cwd=ROOT, env=env,
                               capture_output=True, text=True, timeout=AGENT_TIMEOUT)
        sandbox = open(sbfile).read().strip()
        _tl.log = sandbox + ".log" if sandbox else None   # local_agent.sh's transcript: kept after the sandbox goes
    except subprocess.TimeoutExpired:
        return False, "agent timed out"
    finally:
        os.remove(sbfile)
    errs = [l for l in (r.stderr or "").splitlines() if l.strip() and "Warning" not in l and not l.startswith("<stdin>")]
    tail = (r.stdout.strip().splitlines()[-1:] if r.stdout else []) + errs[-2:]
    import contextlib, io, shutil
    if r.returncode != 0 or not sandbox:
        # an ensemble turn that ran out of context may still have saved its note: the allowlist checks every file
        # anyway, so take what passes. Code roles don't: a half-written rule file is not worth scoring.
        salvaged = []
        if sandbox and allow_role == "ensemble" and os.path.isdir(sandbox):
            with contextlib.redirect_stdout(io.StringIO()):
                salvaged, rejected = apply([sandbox, "--repo", ROOT, "--role", allow_role, "--name", name, *allow_args])
            _tl.applied, _tl.rejected = list(salvaged), list(rejected)
        if sandbox:
            shutil.rmtree(sandbox, ignore_errors=True)
        return False, f"agent exit {r.returncode} {tail}" + (f"; salvaged {salvaged}" if salvaged else "")
    with contextlib.redirect_stdout(io.StringIO()):
        applied, rejected = apply([sandbox, "--repo", ROOT, "--role", allow_role or role, "--name", name, *allow_args])
    _tl.applied, _tl.rejected = list(applied), list(rejected)
    shutil.rmtree(sandbox, ignore_errors=True)   # the transcript (<sandbox>.log) stays; the 300 MB copy goes
    return bool(applied), f"applied {applied or 'nothing'}" + (f"; rejected {rejected}" if rejected else "")


def agent_env(meta, firecrawl_up=True):
    """Env for local_agent.sh from an agent's frontmatter: web, data and turns; the exam cut is set by run_agent."""
    web = meta.get("web") == "yes" and firecrawl_up
    data = meta.get("data") == "yes"
    tools = ",".join((["terminal"] if data else []) + ["file"] + (["web"] if web else []))
    env = {"MAX_TURNS": str(meta.get("max_turns", 25)), "LOCAL_AGENT_TOOLS": tools}
    if web:
        env["LOCAL_AGENT_WEB"] = "1"
    if not data:
        env["LOCAL_AGENT_NO_DATA"] = "1"
    return env


def firecrawl_up():
    try:
        with urllib.request.urlopen("http://127.0.0.1:3002/", timeout=5):
            return True
    except urllib.error.HTTPError:
        return True
    except Exception:
        return False


def code_team(tries, n=1):
    """[(display name, local_agent role, env)] for up to n code agents that code the SAME card at once: the roster's
    code agents, each as many copies as its parallel:, starting one further along on each try; the .claude Quant when
    agents/ has none. The first valid file wins (the allowlist never overwrites it)."""
    import desk_agents as DA
    r = DA.roster(ROOT)
    names = DA.code_agents(r)
    if not names:
        return [("quant", "quant", {"MAX_TURNS": "25"})]
    names = names[(tries - 1) % len(names):] + names[:(tries - 1) % len(names)]
    seats = [m for m in names for _ in range(DA.parallel(r[m]["meta"]))]
    return [(m, r[m]["path"], agent_env(r[m]["meta"])) for m in seats[:max(1, n)]]


def coder_for(tries):
    return code_team(tries, 1)[0]


def team_size():
    """How many slots one card's coding may take: the code agents' parallel: added up (1 with no roster)."""
    import desk_agents as DA
    r = DA.roster(ROOT)
    return max(1, sum(DA.parallel(r[m]["meta"]) for m in DA.code_agents(r)))


def score(name, data, mode, key=None):
    """Score backtests/agent_rules/<name>.py in the offline sandbox. Practice scores the card's rule AND its variants
    (RULES keys <name>__<label>, a card's sweep): each one is its own trial; the result is the best by t, which must
    beat the luck bar of the LAST of those trials. The exam scores one key only: the variant practice picked."""
    from backtests import trials as T
    from backtests.run import luck_bar
    trials = T.count() + 1
    cmd = ["docker", "run", "--rm", "--network=none", "--memory=4g", "--cpus=2", "--user", f"{os.getuid()}:{os.getgid()}",
           # only what scoring needs: never the repo root (it holds .env), never the network
           "-v", f"{ROOT}/backtests:/desk/backtests:ro", "-v", f"{ROOT}/scripts/score_rule.py:/desk/scripts/score_rule.py:ro",
           "-v", f"{os.path.join(ROOT, data)}:/desk/{data}:ro", "-w", "/desk",
           *(["-v", f"{ROOT}/data/sp500_members.csv:/desk/data/sp500_members.csv:ro"] if data == PANEL else []),
           *(["-v", f"{ROOT}/data/minute:/desk/data/minute:ro"] if data == MINUTE else []), "-e", "PYTHONDONTWRITEBYTECODE=1", IMAGE,
           "python", "scripts/score_rule.py", f"backtests/agent_rules/{name}.py", key or name, data, mode, str(trials),
           "--exam", EXAM, *(["--variants"] if mode == "practice" else [])]
    try:
        with released():
            r = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=SCORE_TIMEOUT * (3 if data == MINUTE else 1) * (2 if mode == "practice" else 1))
        runs = [json.loads(x) for x in r.stdout.strip().splitlines() if x.startswith("{")]
        if not runs:
            raise ValueError(f"no result (stderr: {r.stderr.strip()[-200:]})")
    except Exception as e:
        return None, f"scoring failed: {type(e).__name__}: {e}"
    notes = []
    for k, res in enumerate(runs):
        res["trials"] = trials + k
        res.setdefault("key", key or name)
        notes.append(score_note(res, data, mode))
    if all(never_fired(res, mode) for res in runs):
        res = runs[0]
        res["trials"] = trials - 1   # nothing was measured, so no trial is logged and the luck bar doesn't move
        return res, notes[0] + ": the rule never fired on this data, not a trial (parked: its trigger needs other data)"
    for res, note in zip(runs, notes):
        label = res["key"] if res["key"] != name else name
        T.add(f"{label} ({'exam' if mode == 'exam' else 'practice'}, desk manager)", by="manager",
              verdict="PASS" if res.get("pass") else "REJECT", notes=note)
    if len(runs) == 1:
        return runs[0], notes[0]
    ok = [x for x in runs if not x.get("error") and not x.get("peeks")]
    best = dict(max(ok, key=lambda x: x.get("t", 0.0)) if ok else runs[0])
    last = trials + len(runs) - 1
    best["bar"] = max(best.get("bar", 0.0), 3.0, luck_bar(last))
    best["pass"] = bool(best.get("pass") and best.get("t", 0.0) > best["bar"])
    best["variants"] = [{"key": x["key"], "trades": x.get("trades", 0), "t": round(x.get("t", 0.0), 2),
                         "pass": bool(x.get("pass")), "error": x.get("error", ""), "peeks": bool(x.get("peeks"))} for x in runs]
    note = (f"MANAGER {mode} on {data}: {len(runs)} variants (trials {trials}-{last}); best {best['key']}:"
            f" trades={best.get('trades', 0)} t={best.get('t', 0.0):.2f} bar={best['bar']:.2f} at the last trial -> "
            f"{'PASS' if best['pass'] else 'REJECT'}; all t: " + ", ".join(f"{v['key'].split('__')[-1]}={v['t']}" for v in best["variants"]))
    return best, note


def score_note(res, data, mode):
    if res.get("error"):
        return f"MANAGER {mode} on {data}: error {res['error']}"
    if res.get("peeks"):
        return f"MANAGER {mode} on {data}: REJECT, the signal changes when future rows are removed (peeks)"
    note = f"MANAGER {mode} on {data}: {mode} trades={res['trades']} t={res['t']:.2f} bar={res['bar']:.2f}"
    if "t_daily" in res:
        note += (f" daily t={res['t_daily']:.2f} win={res.get('win', 0):.0%} mean net={res.get('mean_net', 0):+.3%}"
                 f" days={res.get('days', 0)} symbols={res.get('symbols', 0)} (1m bars, 20 tickers)")
    if "t_excess" in res:
        note += f" excess t={res['t_excess']:.2f} vs equal-weight S&P 500 (survivor-biased universe; trades = entries)"
    return note


MAX_VARIANTS = 12


MINUTE_EXAMPLE = '''import numpy as np
import pandas as pd
from backtests.minute_tools import bars, to_minutes, pt_minutes, pt_date


def rule_NAME(d, tf=5):
    b = bars(d, tf)                          # complete tf-minute bars, each on the 1m bar whose close completes it
    if len(b) < 3:
        return pd.Series(0.0, index=d.index)
    t = pt_minutes(b.index).to_numpy()       # Pacific minutes after midnight at each bar's close (06:30 PT = 390)
    day = pt_date(b.index).to_numpy()
    c = b["close"]
    ema = c.ewm(span=20, adjust=False).mean()                 # EXAMPLE indicator: replace with the card's
    up = ((c > ema) & (c.shift(1) <= ema.shift(1))).to_numpy()   # entry EVENT on bar i, uses bars <= i only
    dn = ((c < ema) & (c.shift(1) >= ema.shift(1))).to_numpy()   # exit EVENT on bar i
    can_enter = (t >= 360) & (t <= 540)                       # entry window 06:00-09:00 PT (bar close times)
    pos = np.zeros(len(b))
    held, traded, last_day = False, False, None
    for i in range(len(b)):                  # a loop over tf bars (not 1m bars) is fast enough
        if day[i] != last_day:
            last_day, traded = day[i], False
        if held and (dn[i] or t[i] >= 780):  # exit event, or the 13:00 PT close: flat from this bar
            held = False
        elif not held and not traded and up[i] and can_enter[i]:
            held, traded = True, True        # one trade per day
        pos[i] = 1.0 if held else 0.0
    # The decision of each tf bar holds on every 1m bar until the next tf bar closes; the desk buys or sells at
    # the NEXT 1m bar's open. Nothing else to shift.
    return to_minutes(pd.Series(pos, index=b.index), d).fillna(0.0)


def make(tf):
    return lambda d: rule_NAME(d, tf)


RULES = {"NAME": rule_NAME}   # a card with Variants adds one key each, e.g. "NAME__1m": make(1)
'''


def minute_example(name):
    """A complete, runnable minute rule for the Quant to adapt (2026-12-26: three coder tries on a minute card spent
    their whole run re-deriving how a 5m signal becomes 1m positions and wrote no file)."""
    return MINUTE_EXAMPLE.replace("NAME", name)


def stopped_by_signal(msg):
    """An agent run ended by a stop (restart, shutdown, the human's kill), not by its own failure: the Popen return code
    -15/-9, or 143/137 when local_agent.sh's own TERM trap exits. Timeouts are reported separately and still count."""
    return bool(re.search(r"\bagent exit (-15|-9|143|137)\b", msg))


def variants_note(name, variants):
    """The Quant's extra instructions for a card with a 'Variants' field (its sweep, fixed before any score)."""
    if not (variants or "").strip():
        return ""
    return (f"\nThe card fixes VARIANTS (a sweep): {variants}\nWrite ONE function per variant in the same file (share code"
            f" through a helper with parameters) and list them all in RULES: the card's base rule under \"{name}\", each"
            f" variant under \"{name}__<short_label>\" (lowercase letters, digits, _), at most {MAX_VARIANTS} keys in all,"
            f" exactly the variants the card lists, no others. The desk scores every key as its own trial.\n"
            f"So END THE FILE WITH  RULES = {{\"{name}\": rule_{name}, \"{name}__<label>\": ..., ...}}  (this replaces the"
            f" one-key RULES above). The name is exactly {name}: copy it from this task, never retype it; a key with"
            f" another spelling is refused. Check the keys before you finish: python -c \"import sys; sys.path.insert(0,'.');"
            f" import importlib.util as u; s=u.spec_from_file_location('r','backtests/agent_rules/{name}.py');"
            f" m=u.module_from_spec(s); s.loader.exec_module(m); bad=[k for k in m.RULES if k!='{name}' and not"
            f" k.startswith('{name}__')]; print(len(m.RULES), 'keys', 'MISSPELLED: ' + str(bad) if bad else 'all named right')\"")


def never_fired(res, mode):
    """The pre-scoring check: a practice run that made no trade at all (no crash, no peeking) measured nothing. Its
    trigger can't be computed from the card's data (a news, ETF-flow or other-asset rule scored on price bars)."""
    return mode == "practice" and not res.get("error") and not res.get("peeks") and res.get("trades") == 0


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
        with released():   # hours: agents in other slots finish and hand back meanwhile
            r = subprocess.run(engine_cmd(os.path.join(ROOT, i["spec"]), i["universe"], frm, to, out, env_file),
                               capture_output=True, text=True, timeout=ENGINE_TIMEOUT)
        if r.returncode != 0 or not r.stdout.strip():
            raise RuntimeError(f"desk_export exit {r.returncode}")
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
        i["tries"] += 1
        if i["data"] == MINUTE:
            task = (f"Implement the idea card {i['card']} as ONE new file backtests/agent_rules/{name}.py.\n"
                    f"Rule: {i['rule']}\nRead the card's Caveats: they define every indicator, window and time.\n"
                    f"Data: {COLUMNS[MINUTE]}. Your function does NOT read files: the desk calls it once per ticker,\n"
                    f"  def rule_{name}(d):   d = ONE ticker's 1-minute bars (index: bar START, UTC, naive; columns open,"
                    f" high, low, close, volume; gaps where nothing traded).\n"
                    f"Return a Series indexed like d: 1 = long, 0 = flat, -1 = short, decided at the CLOSE of each 1m bar"
                    f" using only bars up to it. The desk buys at the NEXT bar's open, sells at the open of the bar after the"
                    f" position goes back to 0, at no cost (since 2026-12-28). An exit 'at 13:00 PT' is position 0 from the bar"
                    f" closing at 13:00 PT.\n"
                    f"Use the desk's helpers (they keep the future out): from backtests.minute_tools import bars, to_minutes,"
                    f" pt_minutes, et_minutes, pt_date, daily.  bars(d, 5) = complete 5-minute bars, each on the 1m bar that closes"
                    f" it; to_minutes(x, d) puts a 5m series back on d's index; pt_minutes(d.index) = Pacific minutes after"
                    f" midnight at each bar's close (06:30 PT = 390); pt_date(d.index) = its Pacific date; bars(d, 60) / bars(d, 240) = 1h / 4h bars; daily(d) = regular-session daily"
                    f" bars, each on the 15:59 ET minute that completes it. Never resample"
                    f" yourself (a 5m bar labelled at its start holds 4 minutes of the future).\n"
                    f"Otherwise only import numpy, pandas and math. No file reading, no shift(-k), no centered windows, no"
                    f" statistics over the whole series. Keep it fast (one ticker is ~450k bars): vectorize, no Python loop over"
                    f" every bar unless it is simple. End the file with  RULES = {{\"{name}\": rule_{name}}}.\n"
                    f"A WORKING EXAMPLE of a minute rule (it runs and passes the desk's checks). Start from it: keep its"
                    f" structure (bars -> events on tf bars -> one loop for windows, one trade a day and exits -> to_minutes),"
                    f" replace the EXAMPLE indicator and the up/dn events with the card's, add the card's variants to RULES."
                    f" The timing is already right; do not re-derive it.\n----- example -----\n{minute_example(name)}"
                    f"----- end of example -----\n"
                    f"Check it runs: python -c \"import sys; sys.path.insert(0,'.'); import pandas as pd, importlib.util as u;"
                    f" s=u.spec_from_file_location('r','backtests/agent_rules/{name}.py'); m=u.module_from_spec(s);"
                    f" s.loader.exec_module(m); d=pd.read_csv('{MINUTE}/SPY_1m.csv', index_col=0, parse_dates=True);"
                    f" x=m.RULES['{name}'](d); print(len(x), (x.diff().abs()>0).sum())\"\n"
                    f"Do NOT score it, do NOT log trials, do NOT edit any other file: the desk manager scores it.")
        elif i["data"] == PANEL:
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
                f" the next bar, no cost). End the file with  RULES = {{\"{name}\": rule_{name}}}.\n"
                f"Only import numpy, pandas and math. No file reading, no shift(-k), no centered windows, no statistics"
                f" over the whole series (each bar may only use the past). A 'sell N bars later' exit is a holding count.\n"
                f"Check it runs: python -c \"import pandas as pd, importlib.util as u; s=u.spec_from_file_location('r','backtests/agent_rules/{name}.py');"
                f" m=u.module_from_spec(s); s.loader.exec_module(m); d=pd.read_csv('{i['data']}', index_col=0, parse_dates=True);"
                f" x=m.RULES['{name}'](d); print(len(x), x.abs().sum())\"\n"
                f"Do NOT score it, do NOT log trials, do NOT edit any other file: the desk manager scores it.")
        task += variants_note(name, i.get("variants", ""))
        import desk_agents as DA
        slots = getattr(_tl, "slots", None) or [getattr(_tl, "slot", 0)]
        team = code_team(i["tries"], len(slots))
        st["agent_runs"] += len(team)
        out = run_parallel(slots[:len(team)], lambda idx, k: run_agent(
            team[idx][1], task, name, team[idx][2], allow_role="code" if team[idx][1] != "quant" else "quant",
            agent=team[idx][0] if team[idx][1] != "quant" else None) + (list(_tl.applied), getattr(_tl, "log", None)))
        notes, winner = [], None
        for (who, _, _), o in zip(team, out):
            ok, msg, applied, _ = o if isinstance(o, tuple) else (False, f"crashed: {o}", [], None)
            applied = [p for p in applied if p.startswith("backtests/")]   # a board message alone is not a rule
            beaten = not applied and "rules are never overwritten" in msg and os.path.exists(rule_file)
            if applied:
                winner = who
            DA.record_run(st, who, "code", bool(applied), name=name, note=msg, beaten=beaten)
            notes.append(f"{who}: {'another copy was first' if beaten else msg}")
        stopped = all(isinstance(o, tuple) and stopped_by_signal(o[1]) for o in out)
        if stopped and not winner:   # stopped by us (restart/shutdown): not the agents' fault
            i["tries"] -= 1
            st["agent_runs"] -= len(team)
            event(st, name, "code run interrupted by a stop: not counted")
            return
        if not winner:
            check_code_try(st, name, i["tries"], team, out)
        i["coder"] = winner or team[0][0]
        i.pop("priority", None)
        if winner and os.path.exists(rule_file):
            i["stage"] = "coded"
        elif i["tries"] >= MAX_QUANT_TRIES:
            i["stage"] = "quant_failed"
        team_txt = f"team of {len(team)} in parallel, " if len(team) > 1 else ""
        event(st, name, f"code try {i['tries']} ({team_txt}{'won by ' + winner if winner else 'no file'}): "
                        f"{' | '.join(notes)} -> {i['stage']}")
        desk_fact(st, name, f"{name}: coded by {winner}, practice scoring next" if winner else
                  f"{name}: code try {i['tries']} produced no valid rule file -> {i['stage']}")
    elif action == "repair":
        import desk_agents as DA
        st["agent_runs"] += 1
        i["repairs"] = i.get("repairs", 0) + 1
        err = (i.get("practice") or {}).get("error", "unknown error")
        task = (f"backtests/agent_rules/{name}.py (idea card {i['card']}) CRASHED when the desk scored it on {i['data']}"
                f" (columns {COLUMNS.get(i['data'], '?')}; in this sandbox it stops before {EXAM}).\n"
                f"The error: {str(err)[:1200]}\n"
                f"Repair the file in place: keep the rule exactly the same, fix only what crashed. It must still define"
                f" rule_{name} and end with RULES = {{\"{name}\": rule_{name}}}; only numpy, pandas and math.\n"
                f"Reproduce the crash first, then check the fix: python scripts/score_rule.py backtests/agent_rules/{name}.py"
                f" {name} {i['data']} practice 1\n"
                f"Do NOT log trials, do NOT edit any other file: the desk manager scores it again.")
        who, role, env = coder_for(1)
        ok, msg = run_agent(role, task, name, env, allow_role="code", allow_args=("--update",),
                            agent=who if role != "quant" else None)
        ok = any(p.startswith("backtests/") for p in _tl.applied)
        DA.record_run(st, who, "repair", ok, name=name, note=msg)
        i["stage"] = "coded" if ok else "practice_reject"   # not repaired: the crash stays its result
        event(st, name, f"{who} repair: {msg} -> {i['stage']}")
    elif action == "practice":
        res, note = score_engine(name, i, "practice") if i["data"] == ENGINE else score(name, i["data"], "practice")
        if res is None:
            i["stage"] = "score_failed"
        else:
            i["practice"], i["sha"] = res, sha(rule_file)
            i["stage"] = "practice_pass" if res["pass"] else "practice_reject"
            if i["data"] != ENGINE and never_fired(res, "practice"):
                i.update(stage="parked", never_fired=True,
                         parked_why=f"the coded rule never fired on {i['data']}: its trigger needs data the desk doesn't have")
            if res.get("error") and i["data"] != ENGINE and i.get("repairs", 0) < 1:
                i["stage"] = "repair"   # the code crashed, the idea was never measured: a code agent repairs it once
        event(st, name, f"{note} -> {i['stage']}")
        desk_fact(st, name, f"{name}: {note} -> {i['stage']}")
        if res is not None and i["stage"] in ("practice_pass", "practice_reject"):
            import board, ensembles as EN
            why = EN.on_verdict(st, name, i["stage"] == "practice_pass",
                                post=lambda *a: board.safe_post(*a, root=ROOT), root=ROOT)
            if why:
                event(st, i.get("by", "?"), f"ensemble paused by its stop rule: {why}")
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
                    f"You MUST run that re-score command in the terminal: the desk reads your tool calls and ignores a"
                    f" verdict from a run that didn't run it and get its output.\n"
                    f"Write ONE new file reviews/{name}.md with your findings and END it with exactly [ACCEPTED] or"
                    f" [REJECTED] plus the reason. Never 'looks promising'. Edit nothing else.")
        else:
          task = (f"Review backtests/agent_rules/{name}.py against its idea card {i['card']}.\n"
                f"The desk manager scored it on PRACTICE data (before {EXAM}): trades={p['trades']} t={p['t']:.2f} "
                f"bar={p['bar']:.2f}, and its automatic no-peek check passed.\n"
                f"1. Does the code do what the card's rule says? 2. Can any line see the future (shift(-k), centered or"
                f" full-series statistics, index tricks, fills from later rows)? 3. Is the result plausible, or an artifact"
                f" (few bars doing all the work, a column misread)? Re-run it yourself on {i['data']} (it stops before {EXAM}):"
                f" python scripts/score_rule.py backtests/agent_rules/{name}.py {p.get('key', name)} {i['data']} practice {p.get('trials', 1)}\n"
                f"You MUST run that re-score command in the terminal: the desk reads your tool calls and ignores a"
                f" verdict from a run that didn't run it and get its output.\n"
                f"Write ONE new file reviews/{name}.md with your findings, citing file and line, and END it with exactly"
                f" [ACCEPTED] or [REJECTED] plus the reason. Never 'looks promising'. Edit nothing else.")
        ok, msg = run_agent("skeptic", task, name, {"MAX_TURNS": "20"})
        path = os.path.join(ROOT, "reviews", f"{name}.md")
        verdict = None
        if os.path.exists(path):
            with open(path) as f:
                verdict = review_verdict(f.read())
        if verdict:   # METR: agents "recorded having reviewed transcripts they hadn't read". Check, don't trust.
            import transcripts
            proven, why = transcripts.ran_scorer(*getattr(_tl, "run", (slot_home(0), time.time())))
            if not proven:
                n = sum(1 for f in glob.glob(os.path.join(ROOT, "reviews", f"{name}.unverified-*.md"))) + 1
                os.replace(path, os.path.join(ROOT, "reviews", f"{name}.unverified-{n}.md"))   # kept, not used
                msg += f"; verdict {verdict} IGNORED: {why}"
                verdict = None
        i["stage"] = {"ACCEPTED": "accepted", "REJECTED": "skeptic_rejected"}.get(verdict, i["stage"])
        if verdict is None:
            i["skeptic_tries"] = i.get("skeptic_tries", 0) + 1
            if i["skeptic_tries"] >= 2:
                i["stage"] = "skeptic_failed"
        event(st, name, f"skeptic: {msg} -> {i['stage']}")
        if verdict:
            desk_fact(st, name, f"{name}: Skeptic verdict {verdict} -> {i['stage']}", extra=[f"reviews/{name}.md"])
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
            res, note = score_engine(name, i, "exam") if i["data"] == ENGINE else score(name, i["data"], "exam", key=(i.get("practice") or {}).get("key"))
            i["exam"] = res or {"error": note}
            i["stage"] = "CANDIDATE" if res and res["pass"] else "exam_reject"
            event(st, name, f"{note} -> {i['stage']}" + (" (Skeptic review, then YOU decide on the playbook)"
                                                           if i["stage"] == "CANDIDATE" else ""))
            desk_fact(st, name, f"{name}: EXAM {note} -> {i['stage']}")


def desk_fact(st, name, text, extra=()):
    """A result on the board from 'desk' (plain code): to everyone, and named to the agent that wrote the card."""
    import board
    i = st["ideas"].get(name, {})
    to = ["all"] + [w for w in (i.get("by"), i.get("coder")) if w and re.fullmatch(r"[a-z][a-z0-9_]*", w)]
    refs = [p for p in [i.get("card"), *extra] if p and os.path.exists(os.path.join(ROOT, p))]
    board.safe_post(board.DESK, list(dict.fromkeys(to)), "result", text, refs, root=ROOT)


def report(st):
    before = st.get("blockers")
    import board
    st["blockers"] = [{"what": w, "fix": f} for w, f in blockers(st["ideas"], budget_left=cap_room(st["agent_runs"], MAX_AGENT_RUNS) > 0,
                                                                  questions=board.open_questions(ROOT), **probes())]
    new = [b for b in st["blockers"] if b not in (before or []) and not b["what"].startswith("question #")]
    for b in new if before is not None else []:
        board.safe_post(board.DESK, ["all"], "result", f"BLOCKER {b['what']}: {b['fix']}"[:1500], root=ROOT)
    if before is not None and before != st["blockers"]:
        save_state(st)
        rebuild_page()   # the page's warnings change now, not at its next 10-minute build
    rows = ["# Desk manager", "", f"Updated {pt_now():%Y-%m-%d %H:%M PT} · agent runs today "
            f"{st['agent_runs']}/{show_cap(MAX_AGENT_RUNS)} · paused: {'yes' if os.path.exists(PAUSE) else 'no'}", "",
            f"Goal: {__import__('desk_agents').GOAL} Reached: "
            f"{'YES, a CANDIDATE waits for you' if any(i['stage'] == 'CANDIDATE' for i in st['ideas'].values()) else 'not yet'}"
            f" (agents and their record: reports/agents.md)", "",
            f"## Blockers: need you ({len(st['blockers'])})", ""]
    rows += [f"- **{b['what']}**: {b['fix']}" for b in st["blockers"]] or ["None. Everything that can move is moving."]
    rows += ["", "## Pipeline", "", "| Idea | Stage | Data | Practice | Exam |", "|---|---|---|---|---|"]
    for n, i in sorted(st["ideas"].items()):
        pr, ex = i.get("practice") or {}, i.get("exam") or {}
        rows.append(f"| {n} | {i['stage']} | `{i.get('data') or '-'}` | "
                    f"{'t=%.2f, %d trades' % (pr['t'], pr['trades']) if 'trades' in pr else '-'}"
                    f"{' (excess t=%.2f)' % pr['t_excess'] if 't_excess' in pr else ''} | "
                    f"{'t=%.2f, %d trades' % (ex['t'], ex['trades']) if 'trades' in ex else '-'} |")
    parked = [(n, i) for n, i in sorted(st["ideas"].items()) if i["stage"] == "parked"]
    if parked:
        rows += ["", f"## Waiting for data ({len(parked)}, parked: not blockers)", ""]
        rows += [f"- **{n}**: {i.get('parked_why', 'its data is not on the desk')} (wants: {i.get('data_text', '?')[:120]})"
                 for n, i in parked]
    rows += ["", "## Recent events", ""] + [f"- {pt_event(e)}" for e in st.get("events", [])[-20:][::-1]]
    with open(REPORT, "w") as f:
        f.write("\n".join(rows) + "\n")
    write_scoreboard(st)
    try:
        import ensembles_chart
        ensembles_chart.write(st, ROOT)
    except Exception as e:
        log(f"ensembles chart: {type(e).__name__}: {e}")


SCORE_RETRIES = 2   # starts of the manager on which a crashed scoring is tried again


def retry_failed_scoring(st):
    """On manager start (a restart usually follows a fix): a score_failed idea runs again, at most SCORE_RETRIES times."""
    for name, i in sorted(st["ideas"].items()):
        if i["stage"] == "score_failed" and i.get("score_retries", 0) < SCORE_RETRIES:
            i["score_retries"] = i.get("score_retries", 0) + 1
            i["stage"] = "coded"
            event(st, name, f"scoring crashed before; manager restarted: trying again ({i['score_retries']} of {SCORE_RETRIES})")


SANDBOX_MAX_AGE = 24 * 3600   # seconds: an agent run lasts at most AGENT_TIMEOUT, far less than this


def sandbox_mounts():
    """Host folders mounted by running desk sandbox containers, or None when docker cannot be asked (then nothing is
    deleted)."""
    try:
        ids = subprocess.run(["docker", "ps", "-q", "--filter", "ancestor=desk-sandbox:py312"], capture_output=True,
                             text=True, timeout=20, check=True).stdout.split()
        if not ids:
            return set()
        out = subprocess.run(["docker", "inspect", "-f", "{{range .Mounts}}{{.Source}}\n{{end}}", *ids],
                             capture_output=True, text=True, timeout=20, check=True).stdout
        return {x.strip().rstrip("/") for x in out.splitlines() if x.strip()}
    except Exception:
        return None


def clean_sandboxes(tmp=None, now=None, mounts=None):
    """Delete agent sandbox folders (TMPDIR/desk-sandbox.XXXXXX/, a copy of the repo each, ~0.5-1 GB) older than
    SANDBOX_MAX_AGE that no running container mounts. scripts/local_agent.sh removes its own on a normal exit; a
    killed run leaves one behind (15 of them, 7 GB, on 2026-12-28). The run's transcript (the .log file) is kept."""
    import shutil
    tmp = tmp or os.environ.get("TMPDIR", "/tmp")
    now = now or time.time()
    mounts = sandbox_mounts() if mounts is None else mounts
    if mounts is None:
        return []
    gone = []
    for d in glob.glob(os.path.join(tmp, "desk-sandbox.*")):
        if not os.path.isdir(d) or os.path.islink(d) or d.rstrip("/") in mounts:
            continue
        try:
            if now - os.path.getmtime(d) < SANDBOX_MAX_AGE:
                continue
            shutil.rmtree(d)
            gone.append(d)
        except OSError:
            continue
    if gone:
        log(f"removed {len(gone)} old agent sandbox folder(s) (over {SANDBOX_MAX_AGE // 3600} h, not in use)")
    return gone


def hand_coded(st):
    """A quant_failed idea whose rule file now exists was coded by hand (the blocker's own fix): score it."""
    for name, i in st["ideas"].items():
        if i["stage"] == "quant_failed" and os.path.exists(os.path.join(ROOT, "backtests", "agent_rules", f"{name}.py")):
            i["stage"] = "coded"
            event(st, name, f"backtests/agent_rules/{name}.py appeared after the Quant agent failed: coded by hand, "
                            "practice runs next (the Skeptic still reviews it)")


def watch_hold(stop=lambda: _stop, every=5.0):
    """Wake the main loop when the resource watch's hold clears or the pause file goes (the board chat's Resume
    button): otherwise an idle desk waits up to TICK before it starts work again and its blockers
    (reports/manager_state.json, the status page) keep showing the hold."""
    held = os.path.exists(RESOURCE_HOLD) or os.path.exists(PAUSE)
    while not stop():
        time.sleep(every)
        now = os.path.exists(RESOURCE_HOLD) or os.path.exists(PAUSE)
        if held and not now:
            _wake.set()
        held = now


def tick(st):
    """One pass: imports and card sync, agent jobs into free slots (threads), then the scoring steps here.
    Returns True when it started or finished work (the next pass comes BUSY_PAUSE later)."""
    with locked():
        return _tick(st)


def _tick(st):
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    if st.get("day") != today:
        st["day"], st["agent_runs"] = today, 0
    # import whenever no scoring is queued and the agent backlog is small: intraday (lab) ideas need no agent, and
    # daily ideas wait for the Quant, so at most AGENT_BACKLOG of those pile up
    did = False
    queued = [n for n, i in st["ideas"].items() if i["stage"] in ("coded", "accepted")]
    waiting = [n for n, i in st["ideas"].items() if i["stage"] in ("new", "practice_pass", "repair")]
    if (not queued and len(waiting) < AGENT_BACKLOG and not st.get("imports_done") and not os.path.exists(PAUSE)
            and not focus()):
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
    clean_sandboxes()
    rescore_engine(st)
    requeue_engine(st)
    run_services(st)
    did = dispatch(st) > 0 or did
    while not _stop and not os.path.exists(PAUSE) and not os.path.exists(RESOURCE_HOLD):   # scoring and exams: here, one at a time, agents go on meanwhile
        act = next_action(st["ideas"], False, engine_ok=not filling(), busy=busy_names())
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
        dispatch(st)     # a practice pass needs the Skeptic, a crash needs a repair
    if study_due(st) and not os.path.exists(PAUSE):
        did = True
        run_study(st)
    did = dispatch(st) > 0 or did
    save_state(st)
    report(st)
    return did


def publish_running(st):
    st["running"] = [dict(v, slot=k) for k, v in sorted(_slots.items())]
    save_state(st)


def start_job(st, action, name, fn, n=1, idea=True, agent=""):
    """Run fn() in a thread on n free slots (the caller checked there are). On its end the slots free up, the state
    is saved, free slots are filled again and the main loop wakes."""
    ks = free_slots()[:max(1, n)]
    since = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    for k in ks:
        _slots[k] = {"action": action, "name": name, "agent": agent or action, "idea": idea, "since": since}
    publish_running(st)
    event(st, name, f"{action} started on slot{'s' if len(ks) > 1 else ''} {', '.join(map(str, ks))}"
                    + (f" ({len(ks)} copies in parallel)" if len(ks) > 1 else ""))

    def run():
        with locked():
            _tl.slot, _tl.slots = ks[0], ks
            try:
                fn()
            except Exception as e:
                log(f"{action} {name}: {type(e).__name__}: {e}")
            finally:
                for k in ks:
                    _slots.pop(k, None)
                publish_running(st)
                try:
                    report(st)
                    if not _stop:
                        dispatch(st)
                except Exception as e:
                    log(f"after {action} {name}: {type(e).__name__}: {e}")
                _wake.set()
    t = threading.Thread(target=run, name=f"{action}-{name}")
    _threads[:] = [x for x in _threads if x.is_alive()] + [t]
    t.start()


def dispatch(st):
    """Fill free agent slots within agents/manager.json (max_ideas different ideas, max_runs runs at once): pipeline
    work first (Skeptic review, repair, a code team on a new card), then the Director, then ideas agents, then the
    web Scout. Only starts threads. Returns how many jobs it started."""
    if _stop or os.path.exists(PAUSE) or os.path.exists(RESOURCE_HOLD):
        return 0
    import desk_agents as DA
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    max_ideas, _ = limits()
    started, up = 0, None
    import services as SV
    served_by = SV.served(st, DA.by_of)
    fair = lambda names: SV.fair_order(names, st["ideas"], served_by, lambda n: DA.by_of(st, n))
    while free_slots() and cap_room(st["agent_runs"], MAX_AGENT_RUNS) > 0:
        up = vllm_up() if up is None else up
        if not up:
            break
        room = len(ideas_in_work()) < max_ideas
        act = next_agent_action(st["ideas"], busy_names(), order=fair)
        if act and room:
            n = min(team_size(), len(free_slots()), cap_room(st["agent_runs"], MAX_AGENT_RUNS)) if act[0] == "quant" else 1
            start_job(st, act[0], act[1], lambda a=act: step(st, *a), n=n)
            started += 1
            continue
        early = next((q for q in st.get("early_reviews", []) if q["card"] not in busy_names()), None)
        if early and room:
            start_job(st, "early review", early["card"], lambda q=early: run_early_review(st, q), agent="skeptic")
            started += 1
            continue
        mon = monitor_due(st, today)
        if mon:   # no room needed: it posts on the board only and starts no idea
            start_job(st, "monitor", mon["name"], lambda q=mon: run_monitor(st, q), idea=False, agent="monitor")
            started += 1
            continue
        if "director" not in busy_names() and director_due(st, today):
            start_job(st, "director", "director", lambda: run_director(st, today), idea=False)
            started += 1
            continue
        if act or not room:   # pipeline work waits for room: no new ideas meanwhile
            break
        ens = ensemble_due(st, today)
        if ens:
            start_job(st, "ensemble turn", ens, lambda e=ens: run_ensemble_turn(st, e, today), agent=ens)
            started += 1
            continue
        agent = ideas_agent_due(st, today)
        if agent:
            a = DA.roster(ROOT)[agent]
            copies = min(DA.parallel(a["meta"]), len(free_slots()), cap_room(st["agent_runs"], MAX_AGENT_RUNS),
                         int(a["meta"]["runs_per_day"]) - DA.runs_today(st, agent, today))
            start_job(st, "ideas agent", agent, lambda g=agent: run_ideas_batch(st, g, today), n=copies, agent=agent)
            started += 1
            continue
        if "weekly scout" not in busy_names() and idle_scout_due(st, today):   # a free slot is enough
            start_job(st, "scout", "weekly scout", lambda: run_weekly_scout(st, today))
            started += 1
            continue
        break
    return started


def rebuild_page():
    """The whole status page, in the background (it takes a few seconds): used when the blockers change."""
    try:
        subprocess.Popen([sys.executable, os.path.join(ROOT, "scripts", "status_page.py")], cwd=ROOT,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except Exception:
        pass


def refresh_running():
    """Rewrite the status page's Running now section now (it is also refreshed every minute by the heartbeat)."""
    try:
        with released():
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "status_page.py"), "--running"], cwd=ROOT,
                           capture_output=True, timeout=50)
    except Exception:
        pass


def run_services(st):
    """Board requests to the Coder and the Skeptic, and the librarian's answers (scripts/services.py). Plain code."""
    import board, services as SV
    try:
        msgs = board.read_all(ROOT)
        post = lambda frm, to, topic, body, refs=(), re_=None: board.safe_post(frm, to, topic, body, refs, re_, root=ROOT)
        SV.handle_requests(st, msgs, post, st.setdefault("early_reviews", []))
        SV.answer_librarian(st, msgs, post, OFFERED, COLUMNS, ROOT, EXAM)
    except Exception as e:
        log(f"services: {type(e).__name__}: {e}")


def run_early_review(st, q):
    """The Skeptic reads a card (and its code, if any) BEFORE scoring and answers the requester on the board.
    It sets no verdict: allowlist role 'review' takes back board messages only."""
    import desk_agents as DA
    st["agent_runs"] += 1
    st["early_reviews"] = [x for x in st.get("early_reviews", []) if x["id"] != q["id"]]
    i = st["ideas"].get(q["card"], {})
    code = f" and its code backtests/agent_rules/{q['card']}.py" if os.path.exists(
        os.path.join(ROOT, "backtests", "agent_rules", f"{q['card']}.py")) else ""
    task = (f"EARLY REVIEW requested on the board (message #{q['id']}) by {q['from']}: read the idea card {i.get('card')}"
            f"{code}. It has NOT been scored. Look for what would make a result meaningless before anyone spends a trial:"
            f" a rule that peeks at the future, the wrong data file for the claim (data: {i.get('data')}), a 'forced"
            f" flow' that doesn't force anyone, too few events to reach 100 trades (the desk tests with no cost since"
            f" 2026-12-28, so a tiny move can pass: say if real costs would eat it), survivor bias, or a repeat of a rejected card in ideas/. Check the data with pandas if useful"
            f" (it stops before {EXAM}). Answer ONLY on the board: write board/outbox.jsonl with ONE message"
            f' {{"to": ["{q["from"]}"], "topic": "note", "re": {q["id"]}, "body": "<your findings, at most 2000'
            f' characters>", "refs": ["{i.get("card")}"]}}. Write no other file. This review sets no verdict.')
    ok, msg = run_agent("skeptic", task, q["card"], {"MAX_TURNS": "15"}, allow_role="review", agent="skeptic")
    DA.record_run(st, "skeptic", "early review", ok, name=q["card"], note=msg)
    event(st, q["card"], f"early review for {q['from']}: {msg}")


MONITOR_PER_DAY = None  # monitor runs a day (None: no cap; an ensemble's next turn waits for its review)
MONITOR_QUEUE = 5      # reviews waiting at most: older work is not worth a late review


def read_text(path, limit=None):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            t = f.read()
    except OSError:
        return ""
    return t[-limit:] if limit else t


def queue_monitor(st, item):
    """Queue a monitor review (kind ensemble|code, name, what, event, desk, notes, printed, log_tail, agent)."""
    q = st.setdefault("monitor_queue", [])
    if any(x["kind"] == item["kind"] and x["name"] == item["name"] and not x.get("retry") for x in q):
        return   # one review per name at a time: the newer work replaces the older
    if len(q) >= MONITOR_QUEUE:
        event(st, item["name"], f"monitor queue full ({MONITOR_QUEUE}): {item['what']} not reviewed")
        return
    st["monitor_seq"] = st.get("monitor_seq", 0) + 1
    q.append(dict(item, id=st["monitor_seq"]))


MONITORS_AT_ONCE = 2   # = vLLM --max-num-seqs; each review has its own slot and Hermes home


def monitor_due(st, today):
    """The oldest queued review whose subject isn't running now or being reviewed, within the monitor's daily runs.
    Up to MONITORS_AT_ONCE reviews run at once, one per subject: a team waits for its own review before its next turn,
    so one review at a time left a slot idle behind another team's review (2026-12-28). None if none."""
    import desk_agents as DA
    if sum(v.get("agent") == "monitor" for v in _slots.values()) >= MONITORS_AT_ONCE:
        return None
    if cap_room(DA.runs_today(st, "monitor", today), MONITOR_PER_DAY) <= 0:
        return None
    return next((q for q in st.get("monitor_queue", []) if q["name"] not in busy_names()), None)


def served_model():
    """The model vLLM serves now (its id), or None when it does not answer."""
    try:
        with urllib.request.urlopen(f"{VLLM}/models", timeout=10) as r:
            return json.loads(r.read().decode())["data"][0]["id"]
    except Exception:
        return None


def run_monitor(st, q):
    """The monitor agent reads one turn or code try and posts corrections on the board (allowlist role 'review')."""
    import board, desk_agents as DA, turn_checks as TC
    st["agent_runs"] += 1
    st["monitor_queue"] = [x for x in st.get("monitor_queue", []) if x["id"] != q["id"]]
    ok, msg = run_agent("monitor", TC.monitor_task(q, board.HUMAN), q["name"],
                        {"MAX_TURNS": str(TC.monitor_turns(served_model())), "LOCAL_AGENT_TOOLS": "terminal,file"},
                        allow_role="review", agent="monitor")
    DA.record_run(st, "monitor", "monitor", ok, name=q["name"], note=msg)
    event(st, q["name"], f"monitor review of {q['what']}: {msg}")
    refused = [r for r in _tl.rejected if r.startswith("board/outbox.jsonl")]
    if not refused and not any(a.startswith("board/outbox.jsonl") for a in _tl.applied):
        refused = ["no board/outbox.jsonl was written (commands shown in the answer as text are not run)"]
    if refused and not q.get("retry") and not stopped_by_signal(msg):
        # its post was thrown away: one more try, told why, ahead of newer reviews of the same name
        st["monitor_seq"] = st.get("monitor_seq", 0) + 1
        st.setdefault("monitor_queue", []).insert(0, dict(q, retry=refused, id=st["monitor_seq"]))
        event(st, q["name"], f"monitor posted nothing, retrying once: {refused[0][:200]}")


def check_ensemble_turn(st, name, turn, old_memory, msg):
    """Plain-code facts about the turn that just ended, on the board at once; then the monitor reads it."""
    import board, ensembles as EN, transcripts, turn_checks as TC
    base = os.path.join(ROOT, "ensembles", name)
    notes = [p for p in _tl.applied if "/notes/" in p]
    note_text = "\n".join(read_text(os.path.join(ROOT, p)) for p in notes)
    try:
        printed = transcripts.printed_numbers(*_tl.run)
    except Exception as e:
        printed = [f"(not read: {type(e).__name__})"]
    try:
        outputs = transcripts.command_outputs(*_tl.run)
    except Exception:
        outputs = None   # not read: the figure check is skipped
    older = {f: read_text(os.path.join(base, "notes", f)) for f in sorted(os.listdir(os.path.join(base, "notes")))
             if f.endswith(".md") and f"ensembles/{name}/notes/{f}" not in notes} \
        if os.path.isdir(os.path.join(base, "notes")) else {}
    s = EN.load_state(name, ROOT)
    body, question, s["checks"] = TC.ensemble_findings(
        name, turn, _tl.applied, _tl.rejected, note_text, old_memory, read_text(os.path.join(base, "memory.md")),
        read_text(os.path.join(base, "brief.md")), printed, s.get("checks"), board.HUMAN, outputs, older)
    EN.save_state(name, s, ROOT)
    if body:
        board.safe_post(board.DESK, [name], "note", body, notes[:5], root=ROOT)
    if question:
        board.safe_post(board.DESK, [board.HUMAN], "question", question, [f"ensembles/{name}/brief.md"], root=ROOT)
    queue_monitor(st, {"kind": "ensemble", "name": name, "what": f"ensemble {name} turn {turn}", "event": msg,
                       "desk": body, "notes": notes, "printed": "\n---\n".join(printed),
                       "log_tail": read_text(_tl.log, TC.TAIL) if getattr(_tl, "log", None) else ""})


def check_code_try(st, name, try_no, team, out):
    """A code try that wrote no rule file: plain-code facts from each copy's transcript, then the monitor reads it."""
    import board, turn_checks as TC
    for (who, _, _), o in zip(team, out):
        if not isinstance(o, tuple) or stopped_by_signal(o[1]):
            continue
        log_text = read_text(o[3]) if o[3] else ""
        body = TC.code_findings(name, try_no, log_text)
        to = [who, board.HUMAN] if who != "quant" else [board.HUMAN]
        board.safe_post(board.DESK, to, "note", body, [f"ideas/{name}.md"], root=ROOT)
        queue_monitor(st, {"kind": "code", "name": name, "what": f"code try {try_no} on {name} by {who}",
                           "event": o[1], "desk": body, "agent": who if who != "quant" else None,
                           "log_tail": log_text[-TC.TAIL:]})
        break   # one review per try: the copies had the same task


def ensemble_due(st, today):
    """The open ensemble (within max_ensembles) whose turn is due and that isn't running now, oldest turn first."""
    import board, ensembles as EN
    msgs = board.read_all(ROOT)
    ens = EN.all_ensembles(ROOT)
    cap = limits_all().get("max_ensembles", 3)
    names = EN.open_names(ROOT, limit=cap) if cap else []
    f = focus()
    if f:
        names = [n for n in names if n in f]
    held = {q["name"] for q in st.get("monitor_queue", []) if q["kind"] == "ensemble"}
    due = [n for n in names if n not in busy_names() and n not in held   # its last turn is read first
           and EN.is_due(n, ens[n], st["ideas"], [m["id"] for m in board.inbox(n, 50, msgs=msgs)], today)]
    return min(due, key=lambda n: ((ens[n]["state"].get("turns") or [""])[-1], n)) if due else None


def limits_all():
    import desk_agents as DA
    return DA.settings(ROOT)


def run_ensemble_turn(st, name, today):
    """One turn of an ensemble: its lead agent, the task from scripts/ensembles.py, the 'ensemble' allowlist."""
    import board, desk_agents as DA, ensembles as EN
    e = EN.all_ensembles(ROOT)[name]
    lead = DA.roster(ROOT)[e["meta"]["lead"]]
    datasets = "; ".join(f"{f} ({COLUMNS[f].split('(')[0].strip() if f != PANEL else 'S&P 500 daily panel'})"
                         for f in OFFERED)
    seen = max([m["id"] for m in board.inbox(name, 50, root=ROOT)] or [0])
    from backtests.run import luck_bar
    with open(os.path.join(ROOT, "reports", "trials.csv")) as f:
        trials = max(0, sum(1 for _ in f) - 1)
    task = EN.task(name, e, st["ideas"], board.board_block(name, root=ROOT), datasets, today, root=ROOT,
                   bar=max(3.0, luck_bar(trials + 1)))
    st["agent_runs"] += 1
    s = e["state"]
    s.setdefault("turns", []).append(dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    s["seen"] = seen
    EN.save_state(name, s, ROOT)
    old_memory = read_text(os.path.join(ROOT, "ensembles", name, "memory.md"))
    # the task already carries the board block: run_agent adds it only when agent= is given, so post via allow_args
    ok, msg = run_agent(lead["path"], task, name, agent_env(lead["meta"], firecrawl_up()), allow_role="ensemble",
                        allow_args=("--agent", name))
    new = sorted(os.path.basename(p)[:-3] for p in _tl.applied if p.startswith("ideas/"))
    st.setdefault("card_by", {}).update({n: name for n in new})
    s = EN.load_state(name, ROOT)   # re-read: plain code may have changed it while the agent ran
    s["last_rejected"] = EN.worth_showing(_tl.rejected)
    EN.save_state(name, s, ROOT)
    DA.record_run(st, name, "ensemble", ok, cards=new, note=msg)
    event(st, f"{name} (ensemble turn {len(s['turns'])})", f"{msg}; new cards: {', '.join(new) or 'none'}")
    if not stopped_by_signal(msg):
        check_ensemble_turn(st, name, len(s["turns"]), old_memory, msg)
    if EN.over(len(s["turns"]), e["meta"]["total_runs"]):
        EN.pause_by_rule(name, f"all {e['meta']['total_runs']} turns used",
                         post=lambda *a: board.safe_post(*a, root=ROOT), root=ROOT)


def ideas_agent_due(st, today):
    """An ideas agent for a free slot: within the day's idle runs, not running now, under its runs_per_day.
    None while any ensemble is open (the free Analyst pauses; the human's decision, 2026-12-26)."""
    import desk_agents as DA, ensembles as EN
    if limits_all().get("max_ensembles", 3) and EN.open_names(ROOT):
        return None
    if st.get("idle_scout_day") == today and cap_room(st.get("idle_scouts", 0), IDLE_SCOUTS_PER_DAY) <= 0:
        return None
    running = {v["agent"] for v in _slots.values() if v["action"] == "ideas agent"}
    return DA.pick_ideas_agent(st, DA.roster(ROOT), today, running)


def idle_scout_due(st, today):
    """Nothing to score, import or hand to an agent: the Scout looks for new ideas (budget and once-a-day permitting)."""
    if focus():
        return False
    if st.get("imports_done") != today:
        return False
    if any(i["stage"] in ("new", "coded", "accepted", "practice_pass", "repair") for i in st["ideas"].values()):
        return False
    if st.get("idle_scout_day") == today and cap_room(st.get("idle_scouts", 0), IDLE_SCOUTS_PER_DAY) <= 0:
        return False
    return cap_room(st["agent_runs"], MAX_AGENT_RUNS) > 0 and vllm_up()


def verdicts(st):
    """Ideas with a practice result (each one is a verdict the study can learn from)."""
    return sum(1 for i in st["ideas"].values() if (i.get("practice") or {}).get("trades") is not None)


def study_due(st):
    n = verdicts(st)
    return n > 0 and n - (st.get("study") or {}).get("verdicts", 0) >= STUDY_EVERY


def run_study(st):
    """scripts/rejection_study.py (plain code): why the ideas fail, from their practice trade lists."""
    import rejection_study
    try:
        s = rejection_study.main([])
        first = rejection_study.findings(s)[0]
        st["study"] = {"verdicts": verdicts(st), "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        event(st, "rejection study", f"{s.get('ideas', 0)} ideas, {s.get('trades', 0)} trades: {first} "
                                     "(reports/rejection_study.md; the improvement Scout reads it)")
    except Exception as e:
        st["study"] = dict(st.get("study") or {}, verdicts=verdicts(st))   # don't retry every pass; next batch tries again
        log(f"rejection study failed: {type(e).__name__}: {e}")


def scout_mode(st, today=None):
    """The idle run: an ideas agent from agents/ that is due today (the Analyst first), else the web Scout ('weekly')."""
    import desk_agents as DA
    today = today or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    return DA.pick_ideas_agent(st, DA.roster(ROOT), today) or "weekly"


IDEAS_TASK = """Goal of the desk: {goal}
You are one of its ideas agents. Every idea tested so far was REJECTED.{copy_note}
1. Read reports/rejection_study.md (why ideas fail, measured by plain code on the practice period),
   reports/agents.md (the scoreboard), playbook.md, lessons.md, and the cards in ideas/ (never repeat one).
2. Work as your role instructions say. {data_note}
3. If you measured anything, save ONE note first: {note} (what you measured, how: the commands, and the numbers
   they printed). Then save at most 3 NEW idea cards, ideas/<rule_name>.md (rule_name: lowercase letters, digits, _).
   In Caveats, name the study finding the card answers and define every indicator.
   The file holds ONLY a '# Idea card' title line and these '- **Field:** value' lines:
   - **Rule (ONE sentence):** a mechanical rule using only data from BEFORE the bar it trades
   - **Rule name:** <rule_name>  (the same as the file name)
   - **Shape:** trend or snap-back
   - **Who is forced to trade:**
   - **Data that tests it:** EXACTLY one of: {datasets}
   - **Sources:** the URLs you read, and/or {note}
   - **Caveats:**
   - **Variants:** optional, a sweep fixed NOW: up to 11 other settings of the same rule, ';'-separated (e.g. 5m bars instead of 1m; MACD 5/34/5). Each one is scored as one more trial, and only the best goes on.
   - **Trial #:** not tested
   - **Practice:** not tested
   - **Exam (after 2026-11-01):** not tested
   - **Skeptic verdict:** not tested
4. Do not backtest a card's rule as a result, do not log trials, do not predict prices, do not edit other files."""


def ideas_task(agent, meta, today, copy=1, copies=1, now=None):
    import desk_agents as DA
    now = now or dt.datetime.now(dt.timezone.utc)
    data_note = ("Your sandbox has data/ and the practice trade lists (backtests/engine_trades/*_practice.csv), all cut "
                 f"before {EXAM}." if meta["data"] == "yes" else
                 "You have NO price data (data/FILES.txt lists names only): never compute or quote statistics.")
    copy_note = (f"\nYou are copy {copy} of {copies} of this agent working on the same brief IN PARALLEL, each in its"
                 f" own sandbox. Lead with finding number {copy} of the study's findings list (then any other), and give"
                 f" your cards names that end in _c{copy}, so the copies don't trade the same events.") if copies > 1 else ""
    datasets = "; ".join(f"{f} ({COLUMNS[f].split('(')[0].strip() if f != PANEL else 'S&P 500 daily panel'})"
                         for f in OFFERED)
    note = f"reports/analysis/{today}-{agent}-{now:%H%M}{copy}.md"
    return IDEAS_TASK.format(goal=DA.GOAL, data_note=data_note, note=note, datasets=datasets, copy_note=copy_note)


def run_ideas_agent(st, agent, today, copy=1, copies=1):
    """One copy of an ideas agent from agents/, sandboxed; the allowlist ('ideas') takes back <= 3 cards + 1 note."""
    import desk_agents as DA
    a = DA.roster(ROOT)[agent]
    task = ideas_task(agent, a["meta"], today, copy, copies)
    ok, msg = run_agent(a["path"], task, agent, agent_env(a["meta"], firecrawl_up()), allow_role="ideas", agent=agent)
    new = sorted(os.path.basename(p)[:-3] for p in _tl.applied if p.startswith("ideas/"))
    st.setdefault("card_by", {}).update({n: agent for n in new})
    DA.record_run(st, agent, "ideas", ok, cards=new, note=msg)
    tag = f" copy {copy}/{copies}" if copies > 1 else ""
    event(st, f"{agent}{tag} (ideas agent)", f"{msg}; new cards: {', '.join(new) or 'none'}")


def run_ideas_batch(st, agent, today):
    """All copies of one ideas agent at once, one per slot of this job."""
    ks = _tl.slots
    if st.get("idle_scout_day") != today:
        st["idle_scout_day"], st["idle_scouts"] = today, 0
    st["idle_scouts"] += len(ks)
    st["agent_runs"] += len(ks)
    run_parallel(ks, lambda idx, k: run_ideas_agent(st, agent, today, idx + 1, len(ks)))


def run_weekly_scout(st, today):
    """scripts/scout_weekly.sh (the web Scout) in this job's slot, when no ideas agent is due."""
    if st.get("idle_scout_day") != today:
        st["idle_scout_day"], st["idle_scouts"] = today, 0
    st["idle_scouts"] += 1
    st["agent_runs"] += 1
    before = set(glob.glob(os.path.join(ROOT, "ideas", "*.md")))
    try:
        with released(), open(os.path.join(ROOT, "logs", "scout_idle.log"), "a") as f:
            r = subprocess.run([os.path.join(ROOT, "scripts", "scout_weekly.sh"), "weekly"], cwd=ROOT, stdout=f,
                               stderr=subprocess.STDOUT, timeout=AGENT_TIMEOUT,
                               env=dict(os.environ, HERMES_HOME=slot_home(getattr(_tl, "slot", 0)),
                                        PATH=os.path.expanduser("~/.local/bin") + ":/usr/local/bin:/usr/bin:/bin"))
        new = sorted(os.path.basename(p)[:-3] for p in set(glob.glob(os.path.join(ROOT, "ideas", "*.md"))) - before)
        st.setdefault("card_by", {}).update({n: "scout" for n in new})
        event(st, "weekly scout", f"exit {r.returncode}, new cards: {', '.join(new) or 'none'} (logs/scout_idle.log)")
    except subprocess.TimeoutExpired:
        log("idle scout: timed out")


def write_scoreboard(st):
    """reports/agents.md: the goal, each source of ideas and each code agent with its record (the Director reads it)."""
    import desk_agents as DA
    try:
        with open(os.path.join(ROOT, "reports", "agents.md"), "w") as f:
            f.write(DA.scoreboard_md(st, DA.roster(ROOT)))
    except Exception as e:
        log(f"scoreboard: {type(e).__name__}: {e}")


def focus():
    """The ensembles the human told the desk to work on alone (each brief: focus: yes, owner the human, status open),
    sorted; empty when none. While any is set, no Director, Scout, ideas agent or rustish import starts: only the focus
    ensembles' turns and the pipeline work on their cards (coder, Skeptic, Monitor). Every other card would be one more
    trial on the luck bar they have to clear (greg, 2026-12-28: Double RSI / MACD divergence, premarket_movers too)."""
    import ensembles as EN
    return [n for n, e in sorted(EN.all_ensembles(ROOT).items())
            if e.get("status") == "open" and str((e.get("meta") or {}).get("focus", "")).lower() == "yes"
            and (e.get("meta") or {}).get("owner") != EN.COORDINATOR]


def director_due(st, today):
    """After each new rejection study, at most once a UTC day, while no CANDIDATE waits for you (goal reached)."""
    if focus():
        return False
    study = (st.get("study") or {}).get("at", "")
    if not study or study <= st.get("director_at", "") or st.get("director_day") == today:
        return False
    if any(i["stage"] == "CANDIDATE" for i in st["ideas"].values()):
        return False
    if not os.path.exists(os.path.join(ROOT, "agents", "director.md")):
        return False
    return cap_room(st["agent_runs"], MAX_AGENT_RUNS) > 0 and vllm_up()


DIRECTOR_TASK = """Goal of the desk: {goal}
It has not been reached: no rule has passed practice, the Skeptic and the exam.
Read reports/agents.md, reports/rejection_study.md, agents/manager.json and every agents/*.md, then make ONE change:
either to ONE file agents/<name>.md (edit a prompt, create a new agent, or retire an ideas agent with runs_per_day: 0),
or to agents/manager.json (the manager's settings, now {settings}: max_ideas 1..6 = different ideas worked on at the
same time, max_runs 1..6 = agent runs at once, max_ensembles 0..6 = ensembles open at once; keep its "change" key: one line, why). Several agents (or copies of one,
parallel: 1..3) run at the same time within those limits, on different ideas or on the same one.
Locked, never edit or create: {locked}. At most {max_agents} agents. An agent file must keep this exact frontmatter
(the desk checks it, a bad file is refused):
---
name: <name, = the file name: lowercase letters, digits, _>
kind: ideas | code      (ideas: writes idea cards + a note; code: codes one card into a rule file)
web: yes | no
data: yes | no          (the desk's data and practice trade lists, cut before 2026-11-01)
max_turns: 5..40
runs_per_day: 0..6      (ideas agents only; 0 = retired)
parallel: 1..3          (optional: copies at once; ideas: same brief, copy k leads with the k-th finding; code: race on one card)
change: <one line: what you changed and the scoreboard or study number that made you decide>
---
<the prompt: at least a few lines>
What an agent may hand back is fixed by its kind, not by its prompt.

OR, as the coordinator, ONE ensemble brief ensembles/<name>/brief.md: an ensemble is a standing team (its lead, an
ideas agent, takes turns with a memory and notes) on ONE question. Create one, or edit one you own (owner coordinator:
its question, status open|paused|closed|proposed, budgets). Never a brief the human owns (owner {human}). Open one
only while fewer than max_ensembles are open, else write status proposed and the human decides. Paused by its stop
rule = only the human reopens it. The ensembles now:
{ensembles}
A brief:
---
name: <name, = the folder name>
owner: coordinator
status: open | proposed | paused | closed
lead: <an ideas agent in agents/>
runs_per_day: 1..48
total_runs: 1..100
stop_after_rejects: 1..10
change: <one line: why, with the scoreboard or study number>
---
QUESTION: <one question, with the FORCED FLOW (who must trade, and why) behind it>
DATA ON THE DESK: <the file(s) and what is missing>
FIRST STEPS / KILL IT IF: <what would end it>
Write nothing but that one file."""


def run_director(st, today):
    """The Director (agents/director.md, locked): one change per run (an agent, or agents/manager.json), through
    the 'director' allowlist."""
    import desk_agents as DA
    st["director_day"], st["director_at"] = today, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    st["agent_runs"] += 1
    write_scoreboard(st)
    s_ = DA.settings(ROOT)
    import board, ensembles as EN
    task = DIRECTOR_TASK.format(goal=DA.GOAL, locked=", ".join(sorted(DA.LOCKED)), max_agents=DA.MAX_AGENTS,
                                settings=", ".join(f"{k} {v}" for k, v in s_.items() if k != "change"),
                                human=board.HUMAN, ensembles=EN.records_md(st["ideas"], ROOT))
    with open(os.path.join(ROOT, "agents", "director.md"), encoding="utf-8") as f:
        meta, _ = DA.parse(f.read())
    env = {"MAX_TURNS": meta.get("max_turns", "20"), "LOCAL_AGENT_TOOLS": "file", "LOCAL_AGENT_NO_DATA": "1"}
    ok, msg = run_agent(os.path.join(ROOT, "agents", "director.md"), task, "director", env, allow_role="director",
                        agent="director")
    board.safe_post(board.DESK, ["all"], "result", f"Director: {msg}", root=ROOT)
    DA.record_run(st, "director", "director", ok, note=msg)
    event(st, "director", f"{msg} (agents/CHANGELOG.md)")
    write_scoreboard(st)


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
        _wake.set()
        log("stop requested: finishing the current step" + (f" and {len(_slots)} agent run(s)" if _slots else ""))
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    mi, mr = limits()
    log(f"desk manager started (pid {os.getpid()}), tick {TICK}s, max {show_cap(MAX_AGENT_RUNS)} agent runs/day, "
        f"{mi} ideas and {mr} agent runs at once (agents/manager.json)")
    st.pop("current", None)
    st.pop("running", None)   # a crash or kill left these: nothing runs yet
    retry_failed_scoring(st)
    save_state(st)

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
    threading.Thread(target=watch_hold, daemon=True).start()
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
        with locked():
            st["pace"] = {"busy": bool(did or _slots), "next": (dt.datetime.now(dt.timezone.utc)
                                                                + dt.timedelta(seconds=pause)).isoformat(timespec="seconds")}
            save_state(st)
        refresh_running()
        _wake.wait(pause)   # busy: straight on; idle: wait, unless an agent job finishes (its result needs scoring)
        _wake.clear()
    live = [t for t in _threads if t.is_alive()]
    if live:
        log(f"waiting for {len(live)} agent job(s) to finish")
        for t in live:
            t.join()
    log("desk manager stopped")


if __name__ == "__main__":
    main()
