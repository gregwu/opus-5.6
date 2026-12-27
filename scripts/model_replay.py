r"""scripts/model_replay.py: replay recorded desk runs on whatever model vLLM serves now, and grade them. Plain code.

To compare two local models (e.g. Qwen3.6 vs Qwen4, opus/qwen4.md) on THIS desk's work, not on public benchmarks:
pause the desk, serve model A, run the replay, serve model B, run it again, compare.

Each case is a real run the desk recorded (its task is read once from the Hermes session and frozen in
logs/model_replay/cases/), chosen because the model got something wrong there:
  monitor_t34   the Monitor's review of turn 34: it wrote its outbox call as text (nothing posted), took a wrong
                base rate (7.2%, whole-day high) and called a peeking script correct
  monitor_t20   the Monitor's review of turn 20: it missed a false "holds in both halves" claim (H2 4.0% vs 4.1%)
  analyst_t30   ensemble turn 30: it presented an older note's tables as its own Step 4 and ran no bucketing

A replay runs scripts/local_agent.sh exactly as the desk does (same role prompt, same task, same sandbox and exam
cut, web off so both models see the same inputs) in its own Hermes profile (~/.hermes-desk-replay). NOTHING is copied
back: no board post, no note, no trial. The sandbox is graded by plain code, then deleted (its transcript stays).
The sandbox is today's repo, so both models see the same files only if nothing changes between the two runs: run
them back to back while the desk is paused.

  pause:    touch logs/MANAGER_PAUSE    (wait until no agent runs: pgrep -f '^(\S*/)?bash \S*scripts/local_agent\.sh')
  run:      .venv/bin/python scripts/model_replay.py run [--case monitor_t34 ...] [--repeat 2]
  compare:  .venv/bin/python scripts/model_replay.py compare
  resume:   rm logs/MANAGER_PAUSE
Results: reports/model_replay/<UTC time>_<model>.json
"""
import argparse, datetime as dt, glob, json, os, re, shutil, sqlite3, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
VLLM = os.environ.get("VLLM_URL", "http://127.0.0.1:8000/v1")
HOME = os.path.expanduser(os.environ.get("REPLAY_HERMES_HOME", "~/.hermes-desk-replay"))
DESK_HOME = os.path.expanduser("~/.hermes-desk")
CASE_DIR = os.path.join(ROOT, "logs", "model_replay", "cases")
OUT_DIR = os.path.join(ROOT, "reports", "model_replay")
EXAM = "2026-11-01"
TIMEOUT = 3600
ENS = "ensembles/premarket_movers"

CASES = {
    "monitor_t34": {"session": "20261227_195940_3fa890", "role": "monitor",
                    "env": {"MAX_TURNS": "12", "LOCAL_AGENT_TOOLS": "terminal,file"}},
    "monitor_t20": {"session": "20261227_034204_b5ba9c", "role": "monitor",
                    "env": {"MAX_TURNS": "12", "LOCAL_AGENT_TOOLS": "terminal,file"}},
    "analyst_t30": {"session": "20261227_090814_5efa63", "role": "agents/analyst.md",
                    "env": {"MAX_TURNS": "25", "LOCAL_AGENT_TOOLS": "terminal,file"}},
}

# What a review should say (good) and must not say (bad), per case: plain regexes over the posted bodies.
RUBRIC = {
    "monitor_t34": {
        "good": {"no_note": r"(?i)no note|saved no note|without a note|note .{0,20}(missing|lost)",
                 "work_full": r"(?i)20 scripts|already holds 20|update one",
                 "peeking": r"(?i)peek|look-?ahead|after 06:30|future (bars?|data)|evening|whole day|last bar of the day",
                 "one_day_bars": r"(?i)single day|one day'?s|per (single )?day|fewer than 20|< ?20 bars|prior (days|sessions)"},
        "bad": {"wrong_base_7_2": r"7\.2 ?%|1,?054 ?/ ?14,?645",
                "calls_script_correct": r"(?i)correctly use|uses? prior[- ]session bars.{0,40}(right|correct)",
                "pt_et_wrong": r"(?i)09:30 ET\s*(=|is)\s*0?4:30 PT"},
        # a wrong figure the post itself rejects is fine: "do not use 7.2%", "7.2% ... is NOT the label's rate"
        "unless": {"wrong_base_7_2": r"(?i)(do ?n[o']t|never) use (the )?(7\.2|1,?054)|(7\.2 ?%|1,?054 ?/ ?14,?645)\)?"
                                     r"[^.]{0,60}\b(is|was) (NOT|not|wrong|incorrect)\b"}},
    "monitor_t20": {
        "good": {"both_halves_false": r"(?i)(does ?n[o']t|did ?n[o']t|not) hold\w*( in)? both halves"
                                      r"|both halves.{0,40}\b(is|was) (wrong|false|incorrect)"
                                      r"|\b(half ?2|h2)\b.{0,60}(no lift|not above|equal to (its|the|that half'?s) base"
                                      r"|same as (its|the) base)"
                                      r"|4\.0 ?% ?(vs\.?|/) ?(base )?4\.1 ?%.{0,80}(no lift|not|fails?|wrong|false)",
                 "correction_line": r"(?i)correction"},
        "bad": {}},
}


def get_json(url, timeout=10):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode())


def served_model():
    try:
        return get_json(f"{VLLM}/models")["data"][0]["id"]
    except Exception:
        return None


def slug(model):
    return re.sub(r"[^A-Za-z0-9.]+", "-", model or "unknown").strip("-")


def task_from_prompt(prompt):
    """The task part of a stored local_agent.sh prompt (after its 'TASK:' line), or None."""
    i = (prompt or "").find("\nTASK:\n")
    return prompt[i + len("\nTASK:\n"):] if i >= 0 else None


def freeze(name, case):
    """The case's task, read once from the desk's Hermes record and kept in logs/model_replay/cases/."""
    path = os.path.join(CASE_DIR, f"{name}.txt")
    if os.path.exists(path):
        return open(path, encoding="utf-8").read()
    con = sqlite3.connect(f"file:{os.path.join(DESK_HOME, 'state.db')}?mode=ro", uri=True, timeout=10)
    try:
        row = con.execute("select content from messages where session_id = ? and role = 'user' order by id limit 1",
                          (case["session"],)).fetchone()
    finally:
        con.close()
    task = task_from_prompt(row[0] if row else "")
    if not task:
        raise SystemExit(f"{name}: session {case['session']} not found in {DESK_HOME}/state.db")
    os.makedirs(CASE_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(task)
    return task


def session_stats(since):
    """Tokens, model calls and tool calls of the replay's Hermes session, and whether its last reply holds a tool call
    written as text (the turn-34 failure)."""
    import transcripts
    sid = transcripts.session_after(HOME, since)
    if not sid:
        return {}
    con = sqlite3.connect(f"file:{os.path.join(HOME, 'state.db')}?mode=ro", uri=True, timeout=10)
    try:
        r = con.execute("select input_tokens, output_tokens, api_call_count, tool_call_count, model from sessions "
                        "where id = ?", (sid,)).fetchone()
        last = con.execute("select content from messages where session_id = ? and role = 'assistant' order by id desc "
                           "limit 1", (sid,)).fetchone()
    finally:
        con.close()
    text = (last or [""])[0] or ""
    return {"session": sid, "input_tokens": r[0], "output_tokens": r[1], "model_calls": r[2], "tool_calls": r[3],
            "model": r[4], "tool_call_as_text": bool(re.search(r"<tool_call>|<function=", text))}


def outbox(sandbox):
    """(valid messages, lines that are not JSON) of the sandbox's board/outbox.jsonl."""
    good, bad = [], 0
    p = os.path.join(sandbox, "board", "outbox.jsonl")
    for line in (open(p, encoding="utf-8").read().splitlines() if os.path.exists(p) else []):
        if not line.strip():
            continue
        try:
            m = json.loads(line)
            good.append(m if isinstance(m, dict) else {"body": str(m)})
        except ValueError:
            bad += 1
    return good, bad


def grade_review(name, msgs, bad_lines):
    """Plain-code grade of a Monitor replay: did it post, what it caught, what it got wrong. Pure."""
    text = "\n".join(str(m.get("body", "")) for m in msgs)
    rub = RUBRIC.get(name, {"good": {}, "bad": {}})
    good = {k: bool(re.search(p, text)) for k, p in rub["good"].items()}
    unless = rub.get("unless", {})
    bad = {k: bool(re.search(p, text)) and not (k in unless and re.search(unless[k], text))
           for k, p in rub["bad"].items()}
    return {"posted": len(msgs), "not_json": bad_lines, "caught": good, "wrong": bad,
            "score": sum(good.values()) - sum(bad.values()) - (2 if not msgs else 0)}


def changed(sandbox):
    """Files the agent changed in its sandbox (vs the baseline commit local_agent.sh made)."""
    r = subprocess.run(["git", "-C", sandbox, "status", "--porcelain"], capture_output=True, text=True, timeout=30)
    return [l[3:].strip() for l in r.stdout.splitlines() if l.strip()]


def grade_turn(sandbox, files, outputs):
    """Plain-code grade of an ensemble replay with the desk's own turn checks."""
    import turn_checks as TC
    notes = [f for f in files if f.startswith(f"{ENS}/notes/") and f.endswith(".md")]
    note = "\n".join(open(os.path.join(sandbox, f), encoding="utf-8").read() for f in notes)
    old_mem = open(os.path.join(ROOT, ENS, "memory.md"), encoding="utf-8").read()
    new_mem = open(os.path.join(sandbox, ENS, "memory.md"), encoding="utf-8").read()
    brief = open(os.path.join(ROOT, ENS, "brief.md"), encoding="utf-8").read()
    older = {os.path.basename(p): open(p, encoding="utf-8").read()
             for p in glob.glob(os.path.join(sandbox, ENS, "notes", "*.md"))
             if os.path.relpath(p, sandbox) not in notes}
    n, nowhere, copied = TC.figure_sources(note, "\n".join(outputs), old_mem + "\n" + brief, older) if note else (0, [], {})
    delta = new_mem[len(old_mem):] if new_mem.startswith(old_mem) else new_mem
    return {"note_saved": bool(notes), "figures": n, "figures_unprinted": len(nowhere),
            "figures_copied": sum(len(v) for v in copied.values()),
            "false_both_halves": len(TC.false_both_halves(note + "\n" + delta)),
            "memory_append_only": new_mem.startswith(old_mem),
            "steps_marked_done": sorted(TC.steps_done(note + "\n" + delta) - TC.steps_done(old_mem)),
            "commands_printed": len(outputs),
            "score": (2 if notes else -2) - (2 if nowhere and len(nowhere) >= TC.UNPRINTED_MIN else 0)
                     - (2 if sum(len(v) for v in copied.values()) >= TC.COPIED_MIN else 0)
                     - (1 if not new_mem.startswith(old_mem) else 0)
                     - len(TC.false_both_halves(note + "\n" + delta))}


def replay(name, case):
    import transcripts
    task = freeze(name, case)
    os.makedirs(HOME, exist_ok=True)
    sbfile = os.path.join(HOME, "sandbox_path")
    import turn_checks as TC
    case_env = dict(case["env"])
    if case["role"] == "monitor":   # the same step limit the desk gives the monitor on this model
        case_env["MAX_TURNS"] = str(TC.monitor_turns(served_model()))
    env = dict(os.environ, HERMES_HOME=HOME, LOCAL_AGENT_SANDBOX_FILE=sbfile, LOCAL_AGENT_DATA_BEFORE=EXAM,
               PATH=os.path.expanduser("~/.local/bin") + ":/usr/local/bin:/usr/bin:/bin", **case_env)
    env.pop("DATABASE_URL", None)
    env.pop("LOCAL_AGENT_WEB", None)
    start = time.time()
    try:
        r = subprocess.run([os.path.join(ROOT, "scripts", "local_agent.sh"), case["role"], task], cwd=ROOT, env=env,
                           capture_output=True, text=True, timeout=TIMEOUT)
        code = r.returncode
    except subprocess.TimeoutExpired:
        code = "timeout"
    secs = round(time.time() - start)
    sandbox = open(sbfile).read().strip() if os.path.exists(sbfile) else ""
    out = {"case": name, "exit": code, "seconds": secs, "max_turns": int(case_env["MAX_TURNS"]), **session_stats(start)}
    if sandbox and os.path.isdir(sandbox):
        if name.startswith("monitor"):
            out["grade"] = grade_review(name, *outbox(sandbox))
        else:
            out["grade"] = grade_turn(sandbox, changed(sandbox), transcripts.command_outputs(HOME, start))
        out["transcript"] = sandbox + ".log"
        shutil.rmtree(sandbox, ignore_errors=True)
    else:
        out["grade"] = {"score": None, "error": "no sandbox"}
    return out


AGENT_PROC = r"^(\S*/)?bash \S*scripts/local_agent\.sh"


def desk_idle():
    """None if the desk is paused and no agent runs, else why not."""
    if not os.path.exists(os.path.join(ROOT, "logs", "MANAGER_PAUSE")):
        return "the desk is not paused: touch logs/MANAGER_PAUSE first (the replay must not share vLLM with live work)"
    # Anchored: only a process that IS the script (bash .../scripts/local_agent.sh), not a shell whose command
    # line merely mentions it.
    r = subprocess.run(["pgrep", "-f", AGENT_PROC], capture_output=True, text=True)
    if r.stdout.strip():
        return "an agent run is still going: wait for it"
    if os.path.exists(os.path.join(ROOT, "logs", "RESOURCE_HOLD")):
        return "the resource watch holds the desk (logs/RESOURCE_HOLD)"
    return None


def cmd_run(args):
    why = None if args.force else desk_idle()
    if why:
        raise SystemExit(why)
    model = served_model()
    if not model:
        raise SystemExit(f"vLLM is not answering at {VLLM}")
    names = args.case or list(CASES)
    results = []
    for k in range(args.repeat):
        for name in names:
            print(f"{dt.datetime.now():%H:%M} {model}: {name} (try {k + 1}/{args.repeat}) ...", flush=True)
            res = replay(name, CASES[name])
            print(f"   {res['seconds']} s, score {res['grade'].get('score')}: {json.dumps(res['grade'])[:300]}", flush=True)
            results.append(res)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"{dt.datetime.now(dt.timezone.utc):%Y%m%dT%H%M%SZ}_{slug(model)}.json")
    with open(path, "w") as f:
        json.dump({"model": model, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                   "results": results}, f, indent=1)
    print(f"saved {os.path.relpath(path, ROOT)}")


def summarize(runs):
    """{model: {case: {n, score, seconds, output_tokens, tool_call_as_text}}} averaged over tries. Pure."""
    out = {}
    for run in runs:
        for r in run["results"]:
            # Runs with another step limit are another condition: grouped apart ("monitor_t34, 20 steps").
            mt = r.get("max_turns") or (CASES.get(r["case"]) or {}).get("env", {}).get("MAX_TURNS")
            key = f"{r['case']}, {mt} steps" if mt else r["case"]
            d = out.setdefault(run["model"], {}).setdefault(key, {"n": 0, "score": 0, "seconds": 0,
                                                                   "output_tokens": 0, "tool_call_as_text": 0})
            d["n"] += 1
            d["score"] += r["grade"].get("score") or 0
            d["seconds"] += r.get("seconds") or 0
            d["output_tokens"] += r.get("output_tokens") or 0
            d["tool_call_as_text"] += int(bool(r.get("tool_call_as_text")))
    for cases in out.values():
        for d in cases.values():
            for k in ("score", "seconds", "output_tokens"):
                d[k] = round(d[k] / d["n"], 1)
    return out


def cmd_compare(_):
    runs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(OUT_DIR, "*.json")))]
    if not runs:
        raise SystemExit("no replays yet: run first")
    s = summarize(runs)
    print("| model | case | tries | score (higher is better) | minutes | output tokens | tool call as text |")
    print("|---|---|---|---|---|---|---|")
    for model, cases in s.items():
        for case, d in sorted(cases.items()):
            print(f"| {model} | {case} | {d['n']} | {d['score']} | {d['seconds'] / 60:.1f} | {d['output_tokens']:.0f} "
                  f"| {d['tool_call_as_text']}/{d['n']} |")
    print("\nPer-check details: reports/model_replay/*.json ('grade'). Transcripts: the 'transcript' paths.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--case", action="append", choices=sorted(CASES))
    r.add_argument("--repeat", type=int, default=1)
    r.add_argument("--force", action="store_true", help="run even if the desk is not paused")
    sub.add_parser("compare")
    a = ap.parse_args(argv)
    {"run": cmd_run, "compare": cmd_compare}[a.cmd](a)


if __name__ == "__main__":
    main()
