"""scripts/ensembles.py: standing teams with one question each (docs/ensembles_step2.md). Plain code.

    python scripts/ensembles.py list
    python scripts/ensembles.py open|pause|close <name>

ensembles/<name>/
    brief.md       YOURS (agents never write it): frontmatter + the brief.
                     name, owner (greg | coordinator), status (proposed | open | paused | closed), lead (an ideas
                     agent in agents/), runs_per_day (1-48), total_runs (1-100), stop_after_rejects (1-10)
    memory.md      what the ensemble learned: its lead may only APPEND (<= 15 lines a turn); private to the ensemble
    notes/         one new note per turn: what it measured and how
    history/       old memory files (a summary replaces memory.md only when it is near its cap)
    state.json     plain code only: turns, last turn, last board message seen, rejects in a row, paused_by
A turn = one run of the lead agent with a task built here: the brief, the memory, the ensemble's cards and the desk's
results on them, and its board inbox (the ensemble's board name is its own name). The allowlist role 'ensemble' takes
back at most 2 cards, 1 note, memory lines and board messages, all checked; the escalation flags scan everything.
Stop rule: stop_after_rejects practice rejects in a row, or total_runs used, pauses the ensemble and asks you on the
board what to do (a blocker until you answer). `open` clears it.
COORDINATOR (step 4): the Director may write ensembles/<name>/brief.md with owner: coordinator and a change: line,
as its ONE change of the run: create an ensemble, or edit one it owns (status, budgets, the question). Never a brief
the human owns. It opens one only while fewer than max_ensembles are open (else status proposed, for you to open),
at most MAX_ENSEMBLES folders in all; the old brief goes to history/, a line to agents/CHANGELOG.md, a note to you.
"""
import argparse, datetime as dt, glob, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STATUSES = ("proposed", "open", "paused", "closed")
NAME = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
MEMORY_CAP = 20_000          # bytes; past MEMORY_CAP - SUMMARY_ROOM the lead must summarize
SUMMARY_ROOM = 3_000
MAX_SUMMARY = 8_000
MAX_MEMORY_LINES = 15
MAX_CARDS = 2
PIPELINE = ("new", "coded", "practice_pass", "accepted", "repair")
BOUNDS = {"runs_per_day": (1, 48), "total_runs": (1, 100), "stop_after_rejects": (1, 10)}
UNCAPPED = ("runs_per_day", "total_runs", "stop_after_rejects")   # 'none' in the human's brief: no cap (the resource
# watch still holds); stop_after_rejects none = never pause on rejects (greg, 2026-12-28: "until an edge is found")


def over(n, cap):
    """True when n has reached cap; a cap of None is no cap."""
    return cap is not None and n >= cap
MAX_ENSEMBLES = 8            # brief folders in all, the human's included
COORDINATOR = "coordinator"
BRIEF_FILE = re.compile(r"^ensembles/([a-z][a-z0-9_]{1,30})/brief\.md$")


def folder(name, root=None):
    return os.path.join(root or ROOT, "ensembles", name)


def parse_brief(text, name):
    """(meta, body) of a brief, or ValueError with the reason."""
    import desk_agents
    meta, body = desk_agents.parse(text)
    if meta.get("name") != name or not NAME.match(name):
        raise ValueError(f"name must be {name!r}")
    if meta.get("status") not in STATUSES:
        raise ValueError(f"status must be one of {', '.join(STATUSES)}")
    if meta.get("owner") not in ("greg", "coordinator") and meta.get("owner") != os.environ.get("DESK_HUMAN", "greg"):
        raise ValueError("owner must be the human or coordinator")
    for k, (lo, hi) in BOUNDS.items():
        if k in UNCAPPED and str(meta.get(k, "")).strip().lower() == "none":
            meta[k] = None
            continue
        try:
            v = int(meta.get(k, ""))
        except ValueError:
            raise ValueError(f"{k} must be a number")
        if not lo <= v <= hi:
            raise ValueError(f"{k} must be {lo}..{hi}")
        meta[k] = v
    if len(body) < 100:
        raise ValueError("the brief is (nearly) empty")
    return meta, body


def check_coordinator_brief(text, name, root=None, max_open=3):
    """None if the Director (the coordinator) may write this brief, else the reason."""
    import desk_agents
    try:
        meta, _ = parse_brief(text, name)
    except ValueError as e:
        return str(e)
    if meta["owner"] != COORDINATOR:
        return f"owner must be {COORDINATOR}"
    if any(meta[k] is None for k in UNCAPPED):
        return "runs_per_day, total_runs and stop_after_rejects must be numbers: only the human sets 'none'"
    if str(meta.get("focus", "")).lower() == "yes":
        return "focus: only the human sets it"
    if not str(meta.get("change", "")).strip():
        return "change: one line, why (which scoreboard or study number)"
    agents = desk_agents.roster(root or ROOT)
    if meta.get("lead") not in agents or agents[meta["lead"]]["meta"]["kind"] != "ideas":
        return f"lead {meta.get('lead')!r} is not an ideas agent in agents/"
    path = os.path.join(folder(name, root), "brief.md")
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            old = desk_agents.parse(f.read())[0]
        if old.get("owner") != COORDINATOR:
            return f"ensembles/{name} is owned by {old.get('owner')}: only they change it"
    elif len(glob.glob(os.path.join(root or ROOT, "ensembles", "*", "brief.md"))) >= MAX_ENSEMBLES:
        return f"already {MAX_ENSEMBLES} ensembles; close or edit one of yours instead"
    if meta["status"] == "open" and (old or {}).get("status") != "open":
        if len(open_names(root)) >= max_open:
            return f"already {max_open} ensembles open (max_ensembles): use status proposed, the human opens it"
    if meta["status"] == "open" and load_state(name, root).get("paused_by"):
        return "paused by the stop rule: only the human reopens it (python scripts/ensembles.py open)"
    return None


def apply_coordinator_brief(name, text, root=None, now=None):
    """Write a coordinator brief: the old one to history/, a line to agents/CHANGELOG.md. Returns the summary line."""
    import desk_agents
    now = now or dt.datetime.now(dt.timezone.utc)
    base = folder(name, root)
    path = os.path.join(base, "brief.md")
    action = "created"
    if os.path.exists(path):
        action = "edited"
        os.makedirs(os.path.join(base, "history"), exist_ok=True)
        os.replace(path, os.path.join(base, "history", f"brief-{now:%Y%m%dT%H%M%S}.md"))
    os.makedirs(base, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    meta = desk_agents.parse(text)[0]
    line = f"ensemble {name} {action} by the director (status {meta['status']}): {meta['change']}"
    with open(os.path.join(root or ROOT, "agents", "CHANGELOG.md"), "a", encoding="utf-8") as f:
        f.write(f"- {now:%Y-%m-%d %H:%M}Z {line}\n")
    return line


def records_md(ideas, root=None):
    """One line per ensemble for the Director: owner, status, turns, cards and their stages, rejects in a row."""
    rows = []
    for n, e in all_ensembles(root).items():
        m, s = e["meta"], e["state"]
        cards = [c for c, i in ideas.items() if i.get("by") == n]
        stages = ", ".join(f"{c} {ideas[c]['stage']}" for c in cards) or "no cards yet"
        rows.append(f"- {n}: owner {m.get('owner', '?')}, status {e['status']}, lead {m.get('lead', '?')}, turns "
                    f"{len(s.get('turns', []))}/{'no cap' if m.get('total_runs', '?') is None else m.get('total_runs', '?')}, rejects in a row {s.get('rejects_in_row', 0)}; "
                    f"{stages}" + (f"; ERROR {e['error']}" if e["error"] else ""))
    return "\n".join(rows) or "- none yet"


def load_state(name, root=None):
    try:
        with open(os.path.join(folder(name, root), "state.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(name, s, root=None):
    p = os.path.join(folder(name, root), "state.json")
    with open(p + ".tmp", "w") as f:
        json.dump(s, f, indent=1, sort_keys=True)
    os.replace(p + ".tmp", p)


def all_ensembles(root=None):
    """{name: {"meta", "body", "state", "status", "error"}}: status is the brief's, unless plain code paused it."""
    import desk_agents
    agents = desk_agents.roster(root or ROOT)
    out = {}
    for p in sorted(glob.glob(os.path.join(root or ROOT, "ensembles", "*", "brief.md"))):
        name = os.path.basename(os.path.dirname(p))
        with open(p, encoding="utf-8") as f:
            text = f.read()
        try:
            meta, body = parse_brief(text, name)
            err = None if meta.get("lead") in agents and agents[meta["lead"]]["meta"]["kind"] == "ideas" else \
                f"lead {meta.get('lead')!r} is not an ideas agent in agents/"
        except ValueError as e:
            meta, body, err = {}, "", str(e)
        st = load_state(name, root)
        status = "invalid" if err else ("paused" if meta["status"] == "open" and st.get("paused_by") else meta["status"])
        out[name] = {"meta": meta, "body": body, "state": st, "status": status, "error": err}
    return out


def open_names(root=None, limit=None):
    names = [n for n, e in all_ensembles(root).items() if e["status"] == "open"]
    return names[:limit] if limit else names


def turns_today(state, today):
    """Turns on this UTC day, after the human's last `reset-day` (day_reset_at). They all still count to total_runs."""
    since = state.get("day_reset_at", "")
    return sum(1 for t in state.get("turns", []) if t[:10] == today and t > since)


def reset_day(name, root=None, now=None):
    """The human's reset of today's turn count: earlier turns stay in `turns` (total_runs) but no longer hold back
    runs_per_day. Returns the reset time."""
    s = load_state(name, root)
    s["day_reset_at"] = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    save_state(name, s, root)
    return s["day_reset_at"]


def is_due(name, e, ideas, inbox_ids, today):
    """Plain due rule: open, under both budgets, and something new: a board message for it since its last turn, or
    none of its cards still in the pipeline (it has to make cards to learn anything)."""
    if e["status"] != "open":
        return False
    s, m = e["state"], e["meta"]
    if over(turns_today(s, today), m["runs_per_day"]) or over(len(s.get("turns", [])), m["total_runs"]):
        return False
    if any(i > s.get("seen", 0) for i in inbox_ids):
        return True
    return not any(i.get("by") == name and i["stage"] in PIPELINE for i in ideas.values())


def note_path(name, today, root=None):
    n = len(glob.glob(os.path.join(folder(name, root), "notes", f"{today}-*.md"))) + 1
    return f"ensembles/{name}/notes/{today}-{n}.md"


def worth_showing(rejected, limit=8):
    """The refusals the lead can act on: cards, notes, memory and board lines; scratch scripts and data are dropped
    every turn anyway and only add noise."""
    keep = [r for r in rejected if r.split(":", 1)[0].strip().startswith(("ideas/", "board/", "ensembles/"))
            and not r.split(":", 1)[0].strip().endswith((".py", ".csv", ".json", ".parquet"))]
    return [r[:300] for r in keep[:limit]]


def task(name, e, ideas, board_block, datasets, today, root=None, bar=3.0):
    """The lead's task for one turn. Plain code: the brief and memory are quoted, never rewritten."""
    import apply_allowlist as AA   # the work/ caps the task quotes (imported here: apply_allowlist imports this module)
    mem_path = os.path.join(folder(name, root), "memory.md")
    memory = open(mem_path, encoding="utf-8").read() if os.path.exists(mem_path) else ""
    cards = [f"- {n}: {i['stage']}" + (f", practice t={i['practice']['t']:.2f} on {i['practice'].get('trades')} trades"
                                         if "t" in (i.get("practice") or {}) else "")
             for n, i in sorted(ideas.items()) if i.get("by") == name] or ["(none yet)"]
    refused = e["state"].get("last_rejected") or []
    near_cap = len(memory.encode()) > MEMORY_CAP - SUMMARY_ROOM
    note = note_path(name, today, root)
    wdir = os.path.join(folder(name, root), "work")
    have = sorted(f for f in os.listdir(wdir) if f.endswith(".py")) if os.path.isdir(wdir) else []
    work_list = (f"\n   Already there from your earlier turns: {', '.join('ensembles/' + name + '/work/' + f for f in have)}"
                 if have else "")
    return f"""ENSEMBLE TURN. You lead the ensemble '{name}'. Turn {len(e['state'].get('turns', [])) + 1}{'' if e['meta']['total_runs'] is None else f" of at most {e['meta']['total_runs']}"}.

THE BRIEF (written by the human; it is your mission, fixed):
{e['body']}

YOUR MEMORY (what this ensemble learned in earlier turns; only you and the human read it):
{memory.strip() or '(empty: first turn)'}

YOUR CARDS AND THE DESK'S RESULTS ON THEM (plain code; a reject is a finding too):
{chr(10).join(cards)}

WHAT THE DESK REFUSED FROM YOUR LAST TURN (fix the cause, or the same files are refused again):
{chr(10).join('- ' + r for r in refused) if refused else '(nothing)'}

THE DESK'S PASS BAR (a card below it is a wasted trial):
- t > {bar:.2f} in EACH half (no cost: the desk tests gross since 2026-12-28), with at least 100 trades in each half; the desk's daily
  t must also exceed 2. Today's bar is max(3, the luck bar after every trial so far): it rises with each card.
- Compute t on INDEPENDENT observations: one return per trade on a single instrument, or one return per day (or per
  month) for a basket of stocks. Stocks that trade on the same day move together: counting each stock-day or
  stock-month as its own observation inflates t many times over, and the desk will not count it.

FAST TOOLS (a skill, read it first: backtests/QUICK.md, ~80 lines): backtests/quick.py loads the minute data once and
scores a rule on all 20 tickers in seconds, exactly as the desk scores a card (all / half 1 / half 2, t, daily t),
and sweeps a small fixed grid ranked by half 1 only. Use it instead of writing your own backtester.

{board_block}

HAND BACK ONLY THESE FILES (the desk drops anything else):
1. FIRST, by your 8th step, save {note}: what you measured, the exact commands, the numbers they printed, both halves of
   the practice period (2024-04-01..2025-06-30 and 2025-07-01..2026-10-31). Save it early and add to it as you go:
   a run that ends without the note hands back nothing. YOUR CONTEXT IS SMALL and the run ends without warning when it
   fills: append each measurement's numbers to the note right after you get them, write your memory lines (2.) as
   soon as you have a finding, and print summaries only (a few rows per table, never whole frames or long logs).
2. Append to ensembles/{name}/memory.md at most {MAX_MEMORY_LINES} lines: lasting lessons for your next turns (what was
   measured and what failed, with numbers), not plans or chat. Your next turn reads ONLY the brief and memory.md, never
   your notes: a turn that leaves no 'step N done' line in memory.md is done again from scratch next turn.{' Your memory is near its cap: ALSO save ensembles/' + name + '/memory_summary.md (at most 8000 bytes), the whole memory condensed; it replaces memory.md.' if near_cap else ''}
   Your analysis scripts: save them as ensembles/{name}/work/<short_name>.py (lowercase, digits, _; at most {AA.MAX_WORK_FILES} files,
   {AA.MAX_WORK_BYTES // 1000} KB each; new or updated). They are in your sandbox next turn: RERUN or extend them instead of rewriting. The
   desk keeps no data files (csv, parquet): a work/ script rebuilds them.{work_list}
3. At most {MAX_CARDS} NEW idea cards, ideas/<rule_name>.md, only for patterns that held in BOTH halves (no cost
   since 2026-12-28) with at least 100 trades in each, at the pass bar above. Write every field as a list line
   exactly as shown, starting with "- **". Each card names the forced flow, states the brief's data limits in
   Caveats, and uses only '# Idea card' plus these lines:
   - **Rule (ONE sentence):** a mechanical rule using only data from BEFORE the bar it trades
   - **Rule name:** <rule_name>  (the same as the file name)
   - **Shape:** trend or snap-back
   - **Who is forced to trade:**
   - **Data that tests it:** EXACTLY one of: {datasets} (or 'needs new data: <what>' if the brief says so)
   - **Sources:** the URLs you read, and/or {note}
   - **Caveats:**
   - **Variants:** optional, a sweep fixed NOW: up to 11 other settings of the same rule, ';'-separated (e.g. 5m bars instead of 1m; MACD 5/34/5). Each one is scored as one more trial, and only the best goes on.
   - **Trial #:** not tested
   - **Practice:** not tested
   - **Exam (after 2026-11-01):** not tested
   - **Skeptic verdict:** not tested
4. Optional: board/outbox.jsonl messages (see BOARD above). Services that answer on the board:
   - "librarian" (topic question): which desk file has a column and the dates it covers. Plain code, quick.
   - "coder" (topic request, refs ["ideas/<your card>.md"]): your new card goes to the front of the code queue.
   - "skeptic" (topic request, refs ["ideas/<your card>.md"]): an early review of the card BEFORE it is scored
     (one waiting at a time). Its answer reaches your next turn.
No card is better than a weak card: every card is a trial and raises the luck bar for everyone."""


def on_verdict(st, idea, passed, post=None, root=None):
    """A practice verdict on an ensemble's card: count rejects in a row; at the stop rule, pause and ask the human."""
    name = (st["ideas"].get(idea) or {}).get("by")
    ens = all_ensembles(root)
    if name not in ens:
        return None
    s = ens[name]["state"]
    s["rejects_in_row"] = 0 if passed else s.get("rejects_in_row", 0) + 1
    why = None
    if over(s["rejects_in_row"], ens[name]["meta"]["stop_after_rejects"]):
        why = f"{s['rejects_in_row']} practice rejects in a row"
    save_state(name, s, root)
    if why:
        pause_by_rule(name, why, post, root)
    return why


def pause_by_rule(name, why, post=None, root=None):
    s = load_state(name, root)
    if s.get("paused_by"):
        return
    s["paused_by"] = why
    save_state(name, s, root)
    if post:
        post("desk", ["all", name], "close", f"ensemble {name} paused: {why} (record in reports/agents.md)",
             [f"ensembles/{name}/brief.md"])
        post("desk", [os.environ.get("DESK_HUMAN", "greg")], "question",
             f"Ensemble {name} stopped itself ({why}). Close it, re-brief it (edit ensembles/{name}/brief.md), or reopen "
             f"it: python scripts/ensembles.py open|close {name}. Reply here when decided.", [f"ensembles/{name}/brief.md"])


def set_status(name, status, root=None):
    p = os.path.join(folder(name, root), "brief.md")
    with open(p, encoding="utf-8") as f:
        text = f.read()
    text, n = re.subn(r"(?m)^status:\s*\S+", f"status: {status}", text, count=1)
    if not n:
        raise ValueError("no status line in the brief")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    s = load_state(name, root)
    if status == "open":
        s.pop("paused_by", None)
        s["rejects_in_row"] = 0
        if over(len(s.get("turns", [])), parse_brief(text, name)[0]["total_runs"]):
            s["turns_before_reopen"] = s.pop("turns")   # a fresh budget: raise total_runs instead to keep the count
    save_state(name, s, root)


def main(argv=None):
    ap = argparse.ArgumentParser(description="The desk's ensembles")
    ap.add_argument("cmd", choices=("list", "open", "pause", "close", "reset-day"))
    ap.add_argument("name", nargs="?")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        for n, e in all_ensembles().items():
            s = e["state"]
            print(f"{n}: {e['status']}" + (f" ({e['error']})" if e["error"] else "")
                  + (f" ({s['paused_by']})" if s.get("paused_by") else "")
                  + f" · turns {len(s.get('turns', []))}/{e['meta'].get('total_runs', '?')} · rejects in a row "
                    f"{s.get('rejects_in_row', 0)}")
        return
    if not a.name or not os.path.exists(os.path.join(folder(a.name), "brief.md")):
        sys.exit(f"no ensemble {a.name!r}")
    if a.cmd == "reset-day":
        print(f"{a.name}: today's turn count reset at {reset_day(a.name)} (total turns unchanged)")
        return
    set_status(a.name, {"open": "open", "pause": "paused", "close": "closed"}[a.cmd])
    print(f"{a.name}: {a.cmd} done")


if __name__ == "__main__":
    main()
