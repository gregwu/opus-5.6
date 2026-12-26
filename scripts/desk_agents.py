"""scripts/desk_agents.py: the desk manager's agent roster (agents/*.md) and the goal it works toward. Plain code.

GOAL: find an edge, i.e. ONE rule that passes practice (t above the luck bar, daily t > 2, >= 100 trades, no peeking),
the Skeptic, and its single exam run (data from 2026-11-01 on). The rule then waits for YOUR decision.

Each agents/<name>.md is a prompt under a fixed frontmatter:
    ---
    name: analyst            # = the file name: lowercase letters, digits, _
    kind: ideas              # ideas | code   (decides what it may write back, see below)
    web: yes                 # yes | no: web_search / web_extract through the self-hosted Firecrawl
    data: yes                # yes | no: the desk's data/ CSVs and practice trade lists (always cut before the exam)
    max_turns: 30            # 5..40
    runs_per_day: 2          # 0..6, ideas agents only (0 = retired)
    parallel: 1              # 1..3 (optional, default 1): copies that run AT THE SAME TIME on the same work:
                             #   ideas: N copies of the same brief, copy k leads with the study's k-th finding
                             #   code : N copies code the same card in separate sandboxes; the first valid file wins
    change: why this version exists (one line)
    ---
The KIND, not the prompt, decides what comes back to the real desk (scripts/apply_allowlist.py):
    ideas: at most 3 NEW idea cards ideas/<rule>.md + ONE new note reports/analysis/<YYYY-MM-DD>-<agent>.md
    code : backtests/agent_rules/<idea>.py for the ONE idea it was handed (new, or a repair of a rule that crashed)
Manager settings, agents/manager.json (the Director may change them as its ONE change of a run):
    max_ideas: 3     # 1..6: different ideas worked on at the same time (a card being coded, repaired or reviewed,
                     #   or one ideas agent's brief; copies of one agent on the same idea count once)
    max_runs: 3      # 1..6: agent runs at the same time (copies included; vLLM queues what its --max-num-seqs can't take)
    max_ensembles: 3 # 0..6: open ensembles that take turns (scripts/ensembles.py); free ideas agents pause while any is open
    change: why
Agents run in parallel within those limits (different agents on different ideas, or copies of
one agent on the same idea). The Director (agents/director.md, LOCKED: only you edit it) reads the goal, the scoreboard (reports/agents.md) and
the rejection study, and changes ONE agent per run: edits a prompt, creates an agent or retires one.
It can't touch the locked names, the Skeptic, the scorer, the allowlist, the luck bar or risk/: those are plain code
or yours, so an agent chasing the goal can't make the grading easier. Every change keeps the old prompt in
agents/history/ and adds a line to agents/CHANGELOG.md.
"""
import datetime as dt, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GOAL = ("Find an edge: ONE rule that passes practice (t above the luck bar, daily t > 2, at least 100 trades, "
        "no peeking, 0.1% per side), the Skeptic, and its single exam run on data from 2026-11-01 on.")
LOCKED = {"director", "skeptic", "coach", "quant", "scout", "monitor"}   # .claude/agents roles + the Director itself
KINDS = ("ideas", "code")
MAX_AGENTS = 8          # ideas + code agents in agents/ (retired ones count: retire before you add)
MAX_PROMPT_BYTES = 8_000
MAX_COPIES = 3
SETTINGS = "agents/manager.json"
SETTING_BOUNDS = {"max_ideas": (1, 6), "max_runs": (1, 6), "max_ensembles": (0, 6)}
SETTING_DEFAULTS = {"max_ideas": 3, "max_runs": 3, "max_ensembles": 3}


def settings(root=ROOT):
    """agents/manager.json merged over the defaults; a missing or broken file gives the defaults."""
    out = dict(SETTING_DEFAULTS)
    try:
        with open(os.path.join(root, SETTINGS), encoding="utf-8") as f:
            got = json.load(f)
        if validate_settings(json.dumps(got)) is None:
            out.update({k: int(got[k]) for k in SETTING_BOUNDS if k in got})
    except (OSError, ValueError):
        pass
    return out


def validate_settings(text):
    """None when agents/manager.json is acceptable, else the reason."""
    try:
        d = json.loads(text)
    except ValueError as e:
        return f"not JSON: {e}"
    if not isinstance(d, dict):
        return "must be a JSON object"
    extra = set(d) - set(SETTING_BOUNDS) - {"change"}
    if extra:
        return f"unknown keys {sorted(extra)} (allowed: {', '.join(SETTING_BOUNDS)}, change)"
    for k, (lo, hi) in SETTING_BOUNDS.items():
        if k in d and not (isinstance(d[k], int) and not isinstance(d[k], bool) and lo <= d[k] <= hi):
            return f"{k} must be a whole number {lo}..{hi}"
    if not isinstance(d.get("change"), str) or not d["change"].strip() or len(d["change"]) > 300:
        return "change must say in one line (at most 300 characters) why"
    return None
NAME = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
FIELD = re.compile(r"^([a-z_]+):\s*(.*?)\s*$")


def parse(text):
    """(meta, body) from an agent file; ValueError when the frontmatter is missing or malformed."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError("no frontmatter (the file must start with ---)")
    try:
        end = next(k for k in range(1, len(lines)) if lines[k].strip() == "---")
    except StopIteration:
        raise ValueError("frontmatter not closed with ---")
    meta = {}
    for line in lines[1:end]:
        line = line.split("  #")[0]
        if not line.strip():
            continue
        m = FIELD.match(line)
        if not m:
            raise ValueError(f"frontmatter line is not 'key: value': {line[:60]!r}")
        meta[m.group(1)] = m.group(2)
    return meta, "\n".join(lines[end + 1:]).strip()


def validate(text, filename_name, director_wrote=True):
    """None when the agent file is acceptable, else the reason. director_wrote: locked names and kinds refused."""
    if len(text.encode()) > MAX_PROMPT_BYTES:
        return f"larger than {MAX_PROMPT_BYTES} bytes"
    try:
        meta, body = parse(text)
    except ValueError as e:
        return str(e)
    name = meta.get("name", "")
    if name != filename_name or not NAME.match(name):
        return f"name must be {filename_name!r} (lowercase letters, digits, _)"
    if name in LOCKED and director_wrote:
        return f"{name} is locked: only the human edits it"
    kind = meta.get("kind")
    if kind not in KINDS and not (kind == "director" and name == "director" and not director_wrote):
        return f"kind must be one of {', '.join(KINDS)}"
    for k in ("web", "data"):
        if meta.get(k) not in ("yes", "no"):
            return f"{k} must be yes or no"
    try:
        turns = int(meta.get("max_turns", ""))
    except ValueError:
        return "max_turns must be a number"
    if not 5 <= turns <= 40:
        return "max_turns must be 5..40"
    if kind == "ideas":
        try:
            rpd = int(meta.get("runs_per_day", ""))
        except ValueError:
            return "runs_per_day must be a number (ideas agents)"
        if not 0 <= rpd <= 6:
            return "runs_per_day must be 0..6"
    if "parallel" in meta:
        try:
            par = int(meta["parallel"])
        except ValueError:
            return "parallel must be a number"
        if not 1 <= par <= MAX_COPIES:
            return f"parallel must be 1..{MAX_COPIES}"
    change = meta.get("change", "")
    if not change or len(change) > 300:
        return "change: must say in one line (at most 300 characters) why this version exists"
    if len(body) < 50:
        return "the prompt body is (nearly) empty"
    return None


def roster(root=ROOT):
    """{name: {"meta", "body", "path"}} for every VALID ideas/code agent in agents/ (the Director is not listed)."""
    out = {}
    folder = os.path.join(root, "agents")
    for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not f.endswith(".md") or f == "CHANGELOG.md":
            continue
        name, path = f[:-3], os.path.join(folder, f)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if name == "director" or validate(text, name, director_wrote=False):
            continue
        meta, body = parse(text)
        out[name] = {"meta": meta, "body": body, "path": path}
    return out


def parallel(meta):
    """Copies of an agent that may run at once (frontmatter parallel:, default 1)."""
    try:
        return max(1, min(MAX_COPIES, int(meta.get("parallel", 1))))
    except ValueError:
        return 1


def code_agents(r):
    """Code agents in try order: 'coder' first, then the rest by name."""
    names = [n for n, a in r.items() if a["meta"]["kind"] == "code"]
    return sorted(names, key=lambda n: (n != "coder", n))


def runs_today(st, agent, today):
    return sum(1 for x in st.get("agent_log", []) if x["agent"] == agent and x["at"][:10] == today)


def pick_ideas_agent(st, r, today, running=()):
    """The ideas agent to run in a free slot: not running now, under its runs_per_day today, least recently run first.
    None if none."""
    due = [n for n, a in r.items() if a["meta"]["kind"] == "ideas" and n not in running
           and runs_today(st, n, today) < int(a["meta"].get("runs_per_day", 0))]
    last = {x["agent"]: x["at"] for x in st.get("agent_log", [])}
    return min(due, key=lambda n: (last.get(n, ""), n)) if due else None


def record_run(st, agent, kind, ok, name=None, cards=(), note="", beaten=False):
    """beaten: a parallel copy whose valid work came second (another copy's file was already in)."""
    st["agent_log"] = (st.get("agent_log", []) + [{
        "agent": agent, "kind": kind, "ok": bool(ok), "beaten": bool(beaten), "name": name, "cards": list(cards), "note": note[:200],
        "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}])[-500:]


def by_of(st, idea):
    """Who wrote an idea card: the agent that saved it, else where it came from."""
    if idea in st.get("card_by", {}):
        return st["card_by"][idea]
    return "rustish import" if idea.startswith(("lab_", "rustish_")) else "scout / human"


def scoreboard(st, r):
    """One row per source of ideas and per code agent, from the manager state (no AI, no guessing)."""
    log = st.get("agent_log", [])
    rows = []
    sources = sorted({by_of(st, n) for n in st.get("ideas", {})} | {n for n, a in r.items() if a["meta"]["kind"] == "ideas"})
    for s in sources:
        ideas = {n: i for n, i in st.get("ideas", {}).items() if by_of(st, n) == s}
        tested = [i["practice"] for i in ideas.values() if (i.get("practice") or {}).get("trades") is not None
                  and "t" in i["practice"]]
        passed = [n for n, i in ideas.items() if i["stage"] in ("practice_pass", "accepted", "skeptic_rejected",
                                                               "exam_reject", "CANDIDATE", "exam_done")]
        runs = [x for x in log if x["agent"] == s]
        rows.append({"agent": s, "kind": r[s]["meta"]["kind"] if s in r else
                     ("ensemble" if os.path.exists(os.path.join(ROOT, "ensembles", s, "brief.md")) else "source"),
                     "active": s not in r or int(r[s]["meta"].get("runs_per_day", 1)) > 0,
                     "runs": len(runs), "cards": len(ideas), "tested": len(tested),
                     "best_t": max((p["t"] for p in tested), default=None),
                     "median_t": sorted(p["t"] for p in tested)[len(tested) // 2] if tested else None,
                     "practice_passes": len(passed), "candidates": sum(i["stage"] == "CANDIDATE" for i in ideas.values())})
    for c in code_agents(r):
        runs = [x for x in log if x["agent"] == c]
        coded = [x for x in runs if x["ok"]]
        crashed = sum(1 for n, i in st.get("ideas", {}).items() if (i.get("practice") or {}).get("error")
                      and any(x["name"] == n for x in coded))
        beaten = sum(1 for x in runs if x.get("beaten"))
        rows.append({"agent": c, "kind": "code", "active": True, "parallel": parallel(r[c]["meta"]), "runs": len(runs),
                     "coded": len(coded), "beaten": beaten, "failed": len(runs) - len(coded) - beaten,
                     "crashed_in_scoring": crashed})
    return rows


def scoreboard_md(st, r):
    rows = scoreboard(st, r)
    f = lambda v: "-" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))
    out = ["# Agents scoreboard", "", f"Goal: {GOAL}", "",
           "## Idea sources", "", "| Source | Kind | Active | Runs | Cards | Tested | Best t | Median t | Practice passes | Candidates |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    out += [f"| {x['agent']} | {x['kind']} | {'yes' if x['active'] else 'retired'} | {x['runs']} | {x['cards']} | "
            f"{x['tested']} | {f(x['best_t'])} | {f(x['median_t'])} | {x['practice_passes']} | {x['candidates']} |"
            for x in rows if x["kind"] != "code"]
    out += ["", "## Code agents", "", "| Agent | Parallel | Runs | Coded | Beaten by a copy | Failed | Crashed in scoring |",
            "|---|---|---|---|---|---|---|"]
    out += [f"| {x['agent']} | {x['parallel']} | {x['runs']} | {x['coded']} | {x['beaten']} | {x['failed']} | {x['crashed_in_scoring']} |"
            for x in rows if x["kind"] == "code"]
    changes = []
    p = os.path.join(ROOT, "agents", "CHANGELOG.md")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            changes = [l for l in fh.read().splitlines() if l.startswith("- ")][-10:]
    out += ["", "## Last agent changes", ""] + (changes or ["None yet."])
    return "\n".join(out) + "\n"


def apply_change(repo, rel, text, now=None):
    """Write a Director change: the old prompt to agents/history/, the new one in place, a line to CHANGELOG.md."""
    now = now or dt.datetime.now(dt.timezone.utc)
    name, ext = os.path.splitext(os.path.basename(rel))
    path = os.path.join(repo, rel)
    hist = os.path.join(repo, "agents", "history")
    os.makedirs(hist, exist_ok=True)
    action = "created"
    if os.path.exists(path):
        action = "edited"
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
        with open(os.path.join(hist, f"{name}-{now:%Y%m%dT%H%M%S}{ext}"), "w", encoding="utf-8") as fh:
            fh.write(old)
    meta = json.loads(text) if ext == ".json" else parse(text)[0]
    if meta.get("kind") == "ideas" and int(meta.get("runs_per_day", 1)) == 0:
        action = "retired" if action == "edited" else "created retired"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    with open(os.path.join(repo, "agents", "CHANGELOG.md"), "a", encoding="utf-8") as fh:
        fh.write(f"- {now:%Y-%m-%d %H:%M}Z {name} {action} by the director: {meta['change']}\n")
    return f"{name} {action}: {meta['change']}"
