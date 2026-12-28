"""scripts/apply_allowlist.py: copy back ONLY what a sandboxed agent is allowed to add to the real desk.

    python scripts/apply_allowlist.py <sandbox dir> [--repo .] [--dry-run] [--role coach|scout|quant|skeptic] [--name N]

Allowed for --role coach (the default; everything else is rejected and reported, never copied):
  journal/YYYY-MM-DD.md   a NEW file (an existing journal is never overwritten), at most 20 KB
  lessons.md              lines APPENDED to the end (the old text must be an exact prefix), at most 5 new lines;
                          the shipped '*(empty)*' placeholder row may be replaced by the first lesson
  reports/trials.csv      rows APPENDED with the same header and consecutive trial numbers

Allowed for --role scout (and nothing else):
  ideas/<name>.md         a NEW idea card, at most 5 per run and 8 KB each: only '# ' headings and
                          '- **Field:** value' lines; Rule name = file name; Rule, Shape, Who is forced to trade,
                          Data that tests it and Sources filled in, Sources with at least one http(s) link;
                          Trial #, Practice, Exam and Skeptic verdict must say 'not tested' (an idea is not a result)

Allowed for --role quant --name N (and nothing else; the Quant never logs trials, the manager scores):
  backtests/agent_rules/N.py   a NEW file, at most 20 KB, imports only numpy/pandas/math, no file/exec/dunder
                               access, and a RULES dict whose only key is 'N' (the code still runs only in the sandbox)
Allowed for --role skeptic --name N:
  reviews/N.md                 a NEW file, at most 20 KB, containing [ACCEPTED] or [REJECTED]

Desk-manager agents (agents/*.md, scripts/desk_agents.py): the agent's KIND picks the role, never its prompt.
Allowed for --role ideas --name AGENT (an ideas agent such as the Analyst):
  ideas/<name>.md              a NEW card, as for the scout, at most 3 per run; Sources may cite the agent's own
                               note (reports/analysis/...) instead of a web link
  reports/analysis/YYYY-MM-DD-AGENT.md   ONE new note, at most 20 KB (what it measured, and how)
Allowed for --role code --name N [--update] (a code agent such as the Coder):
  backtests/agent_rules/N.py   as for the quant; with --update (the manager passes it only for a rule whose scoring
                               crashed, so no real result exists) the existing file may be replaced
Allowed for --role director (ONE of these per run):
  ensembles/<name>/brief.md    OR a brief with owner: coordinator (create one, or edit one the coordinator owns; never
                               the human's), per scripts/ensembles.check_coordinator_brief; a note goes to the human
  agents/manager.json          OR the manager's settings (max_ideas 1..6, max_runs 1..6, max_ensembles 0..6, change)
  agents/<name>.md             ONE new or edited agent file per run, valid per scripts/desk_agents.validate (never a
                               locked name: director, skeptic, coach, quant, scout); the old version goes to
                               agents/history/ and a line to agents/CHANGELOG.md

Allowed for --role ensemble --name ENS --agent ENS (an ensemble's turn, scripts/ensembles.py):
  ideas/<name>.md              a NEW card, as for ideas, at most 2 per turn; Sources may cite ensembles/ENS/notes/
  ensembles/ENS/notes/YYYY-MM-DD-N.md   ONE new note per turn, at most 20 KB
  ensembles/ENS/memory.md      lines APPENDED only (the old text must be an exact prefix), at most 15 new lines,
                               and the file stays under 20 KB
  ensembles/ENS/memory_summary.md   only when memory.md is within 3 KB of its cap: at most 8 KB, it REPLACES
                               memory.md (the old one goes to ensembles/ENS/history/)
  board/outbox.jsonl           as below, posted as ENS
  ensembles/ENS/work/<name>.py  the ensemble's own analysis scripts, kept between turns (new or updated), valid Python,
                               at most MAX_WORK_BYTES each and MAX_WORK_FILES in work/; the desk never runs them
  Never its brief.md or state.json (yours and plain code's), never another ensemble's folder.

Allowed for --role review --agent skeptic (an early review a board request asked for, scripts/services.py):
  board/outbox.jsonl only. No verdict, no file.

Board messages (--role ideas, code, director, ensemble or review, with --agent NAME; docs/ensembles.md step 1):
  board/outbox.jsonl           a NEW sandbox file, at most 10 JSON lines {to, topic, body, refs, re}; topic not
                               'result' (plain code posts results), body <= 2000 chars, every 'to' a known agent, the
                               human or 'all', every ref a path in the real repo, re an existing message. 'from' is
                               set here to --agent, never read from the file. Good lines go on board/messages.jsonl
                               through scripts/board.py; bad lines are dropped and reported. The file itself is never
                               copied, and an agent's edit of board/messages.jsonl is rejected like any other file.

The sandbox is a git repo whose first commit is the copy of the desk (scripts/local_agent.sh makes it),
so "what the agent changed" is `git status` there. The checks compare against the REAL repo at apply
time, so if the real file changed in the meantime the append no longer lines up and is rejected.
Exit code 0 even when something is rejected: the report says what happened.
"""
import argparse, csv, io, os, re, subprocess, sys

JOURNAL = re.compile(r"^journal/\d{4}-\d{2}-\d{2}\.md$")
MAX_JOURNAL_BYTES = 20_000
MAX_LESSON_LINES = 5
IDEA = re.compile(r"^ideas/([a-z][a-z0-9_]{1,40})\.md$")
MAX_IDEA_BYTES, MAX_IDEAS = 8_000, 5
CARD_LINE = re.compile(r"^- \*\*(.+?):\*\*\s*(.*)$")
IDEA_REQUIRED = ("Rule (ONE sentence)", "Shape", "Who is forced to trade", "Data that tests it", "Sources")
RULE_OK_IMPORTS = {"numpy", "pandas", "math"}
RULE_OK_MODULES = {"backtests.minute_tools"}   # the desk's own minute helpers, exactly this module (not backtests.trials)
RULE_BANNED = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars", "getattr", "setattr",
               "delattr", "input", "breakpoint", "memoryview", "help"}
MAX_CODE_BYTES = 20_000
MAX_WORK_FILES = 20   # an ensemble's ensembles/<name>/work/*.py scripts
MAX_WORK_BYTES = 100_000   # each: analysis scripts measuring many features run longer than a rule
MAX_AGENT_IDEAS = 3
AGENT_FILE = re.compile(r"^agents/([a-z][a-z0-9_]{1,30})\.md$")
IDEA_UNTESTED = ("Trial #", "Practice", "Exam (after 2026-11-01)", "Skeptic verdict")


def changed_files(sandbox):
    out = subprocess.run(["git", "-C", sandbox, "status", "--porcelain", "-uall"],
                         capture_output=True, text=True, check=True).stdout
    changed = [line[3:].strip('"') for line in out.splitlines() if line.strip()]
    # board/ is git-ignored (the live board), so git status never lists the outbox: look for it directly.
    if OUTBOX not in changed and os.path.isfile(os.path.join(sandbox, OUTBOX)):
        changed.append(OUTBOX)
    return changed


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check_journal(rel, sandbox, repo):
    if os.path.exists(os.path.join(repo, rel)):
        return f"{rel}: already exists in the repo; journals are never overwritten"
    if os.path.getsize(os.path.join(sandbox, rel)) > MAX_JOURNAL_BYTES:
        return f"{rel}: larger than {MAX_JOURNAL_BYTES} bytes"
    return None


PLACEHOLDER = "| – | *(empty)* | | | |\n"  # lessons.md ships with this row; the first lesson may replace it


def appended_text(rel, sandbox, repo):
    old, new = read(os.path.join(repo, rel)), read(os.path.join(sandbox, rel))
    if rel == "lessons.md" and old.endswith(PLACEHOLDER) and not new.startswith(old):
        base = old[: -len(PLACEHOLDER)]
        if new.startswith(base) and PLACEHOLDER not in new[len(base):]:
            return new[len(base):], None  # placeholder row removed, real rows in its place: REPLACE applies
    if not new.startswith(old):
        return None, f"{rel}: existing text was changed, not only appended to"
    tail = new[len(old):]
    if not tail.strip():
        return None, f"{rel}: nothing new"
    if old and not old.endswith("\n") and not tail.startswith("\n"):
        tail = "\n" + tail
    return tail, None


def check_lessons(tail):
    lines = [l for l in tail.splitlines() if l.strip()]
    if len(lines) > MAX_LESSON_LINES:
        return f"lessons.md: {len(lines)} new lines (max {MAX_LESSON_LINES})"
    return None


def check_trials(tail, repo):
    old_rows = list(csv.reader(io.StringIO(read(os.path.join(repo, "reports/trials.csv")))))
    header, last = old_rows[0], len(old_rows) - 1
    new_rows = [r for r in csv.reader(io.StringIO(tail)) if r]
    for i, r in enumerate(new_rows, start=1):
        if len(r) != len(header):
            return f"reports/trials.csv: row {r[:1]} has {len(r)} columns, expected {len(header)}"
        if r[0] != str(last + i):
            return f"reports/trials.csv: trial number {r[0]!r}, expected {last + i} (consecutive)"
    return None


def check_idea(rel, sandbox, repo, desk_source=False, source_prefix="reports/analysis/"):
    name = IDEA.match(rel).group(1)
    if os.path.exists(os.path.join(repo, rel)):
        return f"{rel}: already exists in the repo; cards are never overwritten"
    if os.path.getsize(os.path.join(sandbox, rel)) > MAX_IDEA_BYTES:
        return f"{rel}: larger than {MAX_IDEA_BYTES} bytes"
    fields = {}
    for line in read(os.path.join(sandbox, rel)).splitlines():
        if not line.strip() or line.startswith("# "):
            continue
        m = CARD_LINE.match(line)
        if not m:
            return f"{rel}: line is not '- **Field:** value': {line[:60]!r}"
        fields[m.group(1).strip()] = m.group(2).strip()
    if fields.get("Rule name", "").strip("`").strip() != name:
        return f"{rel}: Rule name must be {name!r}"
    missing = [f for f in IDEA_REQUIRED if not fields.get(f)]
    if missing:
        return f"{rel}: missing {', '.join(missing)}"
    if not re.search(r"https?://", fields["Sources"]) and not (desk_source and source_prefix in fields["Sources"]):
        return f"{rel}: Sources has no http(s) link" + (f" and no {source_prefix} note" if desk_source else "")
    claimed = [f for f in IDEA_UNTESTED if fields.get(f, "not tested").lower() != "not tested"]
    if claimed:
        return f"{rel}: {', '.join(claimed)} must say 'not tested' (only a real backtest fills them)"
    return None


MAX_RULE_KEYS = 12   # the card's rule + its Variants (desk_manager.MAX_VARIANTS)
VARIANT_LABEL = re.compile(r"[a-z0-9_]{1,40}")


def card_variants(repo, name):
    """How many variants the card ideas/<name>.md lists in its Variants field (';'-separated), 0 without one."""
    card = os.path.join(repo, "ideas", f"{name}.md")
    for line in (read(card) if os.path.exists(card) else "").splitlines():
        m = CARD_LINE.match(line)
        if m and m.group(1).strip() == "Variants":
            return len([v for v in m.group(2).split(";") if v.strip()])
    return 0


def rule_keys_error(keys, name, variants=0):
    """None when RULES holds the card's rule `name` plus at most `variants` keys `name__<label>`; else why not. A key
    with another spelling would never be scored (score_rule.variant_keys), so it is refused, not dropped."""
    if not keys or name not in keys:
        return (f"RULES must be {{'{name}': <function>" + (", '" + name + "__<label>': <function>, ..." if variants else "")
                + f"}}, found keys {keys}: copy the name '{name}' exactly from the task")
    wrong = [k for k in keys if k != name and not (k.startswith(name + "__") and VARIANT_LABEL.fullmatch(k[len(name) + 2:]))]
    if wrong:
        return (f"RULES keys {wrong} are not '{name}' or '{name}__<label>' (label: lowercase letters, digits, _): "
                f"copy the name '{name}' exactly from the task; a misspelled key is never scored")
    if len(set(keys)) != len(keys):
        return f"RULES has a key twice: {sorted(k for k in set(keys) if keys.count(k) > 1)}"
    if len(keys) - 1 > variants:
        return (f"RULES has {len(keys) - 1} variant key(s) but the card lists {variants}: "
                "write exactly the card's variants, no others" if variants else
                f"RULES must be {{'{name}': <function>}}: the card has no Variants field, found keys {keys}")
    if len(keys) > MAX_RULE_KEYS:
        return f"RULES has {len(keys)} keys, at most {MAX_RULE_KEYS}"
    return None


def memory_change_hint(old, new):
    """Why an ensemble's memory.md was refused, and what to do instead (2026-12-26: a lead rewrote an old line three
    turns in a row, told only 'append-only', and every turn's lessons were lost)."""
    o, n = old.splitlines(), new.splitlines()
    k = next((i for i, (a, b) in enumerate(zip(o, n)) if a != b), min(len(o), len(n)))
    line = o[k] if k < len(o) else ""
    return (f"memory is append-only: you changed or removed old line {k + 1} ({line[:80]!r}), so NOTHING was saved. "
            "Keep every old line exactly as it is (copy the file, then add at the END only) and correct a wrong line "
            "with a new line below it, e.g. 'CORRECTION (turn N): <what is right now, with numbers>'.")


def next_note_name(notes_dir, day):
    """The next free notes/<day>-<n>.md name."""
    have = [int(m.group(1)) for f in (os.listdir(notes_dir) if os.path.isdir(notes_dir) else [])
            if (m := re.fullmatch(re.escape(day) + r"-(\d+)\.md", f))]
    return f"{day}-{max(have, default=0) + 1}.md"


def check_rule(rel, sandbox, repo, name, update=False):
    import ast
    if rel != f"backtests/agent_rules/{name}.py":
        return f"{rel}: the quant may only add backtests/agent_rules/{name}.py"
    if os.path.exists(os.path.join(repo, rel)) and not update:
        return f"{rel}: already exists; rules are never overwritten (a change is a new rule name)"
    src = read(os.path.join(sandbox, rel))
    if len(src.encode()) > MAX_CODE_BYTES:
        return f"{rel}: larger than {MAX_CODE_BYTES} bytes"
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return f"{rel}: syntax error: {e}"
    keys = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            bad = [a.name for a in node.names if a.name.split(".")[0] not in RULE_OK_IMPORTS and a.name not in RULE_OK_MODULES]
        elif isinstance(node, ast.ImportFrom):
            ok = (node.module or "").split(".")[0] in RULE_OK_IMPORTS or node.module in RULE_OK_MODULES
            bad = [node.module] if not ok or node.level else []
        else:
            bad = []
        if bad:
            return f"{rel}: import of {bad[0]} (allowed: numpy, pandas, math, backtests.minute_tools)"
        if isinstance(node, ast.Name) and node.id in RULE_BANNED:
            return f"{rel}: uses {node.id}"
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return f"{rel}: dunder attribute {node.attr}"
        if isinstance(node, ast.Attribute) and node.attr in ("read_csv", "to_csv", "read_parquet", "to_pickle", "read_pickle", "eval", "query", "system"):
            return f"{rel}: file or eval access ({node.attr})"
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "RULES" for t in node.targets) \
                and isinstance(node.value, ast.Dict):
            keys = [k.value for k in node.value.keys if isinstance(k, ast.Constant)]
    why = rule_keys_error(keys, name, card_variants(repo, name))
    return f"{rel}: {why}" if why else None


def check_review(rel, sandbox, repo, name):
    if rel != f"reviews/{name}.md":
        return f"{rel}: the skeptic may only add reviews/{name}.md"
    if os.path.exists(os.path.join(repo, rel)):
        return f"{rel}: already exists; reviews are never overwritten"
    text = read(os.path.join(sandbox, rel))
    if len(text.encode()) > MAX_CODE_BYTES:
        return f"{rel}: larger than {MAX_CODE_BYTES} bytes"
    if "[ACCEPTED]" not in text and "[REJECTED]" not in text:
        return f"{rel}: no [ACCEPTED] or [REJECTED] verdict"
    return None


def check_note(rel, sandbox, repo, agent):
    if not re.fullmatch(rf"reports/analysis/\d{{4}}-\d{{2}}-\d{{2}}-{re.escape(agent)}(-\d+)?\.md", rel):
        return f"{rel}: not on the ideas allowlist (a note is reports/analysis/YYYY-MM-DD-{agent}.md)"
    if os.path.exists(os.path.join(repo, rel)):
        return f"{rel}: already exists; notes are never overwritten"
    if os.path.getsize(os.path.join(sandbox, rel)) > MAX_CODE_BYTES:
        return f"{rel}: larger than {MAX_CODE_BYTES} bytes"
    return None


def check_ensemble_file(rel, sandbox, repo, ens):
    """(why or None, how to apply: 'new' | 'append' | 'summary') for a file in the ensemble's own folder."""
    import ensembles as EN
    base = f"ensembles/{ens}/"
    if not rel.startswith(base):
        return f"{rel}: an ensemble may only write in {base}", None
    sub = rel[len(base):]
    mem = os.path.join(repo, base, "memory.md")
    if re.fullmatch(r"notes/\d{4}-\d{2}-\d{2}-\d+\.md", sub):
        if os.path.exists(os.path.join(repo, rel)):
            return (f"{rel}: notes are never overwritten; write a NEW note "
                    f"{base}notes/{next_note_name(os.path.join(repo, base, 'notes'), sub[6:16])}"), None
        if os.path.getsize(os.path.join(sandbox, rel)) > MAX_CODE_BYTES:
            return f"{rel}: larger than {MAX_CODE_BYTES} bytes", None
        return None, "new"
    if sub == "memory.md":
        old = read(mem) if os.path.exists(mem) else ""
        new = read(os.path.join(sandbox, rel))
        if not new.startswith(old):
            return f"{rel}: {memory_change_hint(old, new)}", None
        lines = [l for l in new[len(old):].splitlines() if l.strip()]
        if not lines:
            return f"{rel}: nothing new", None
        if len(lines) > EN.MAX_MEMORY_LINES:
            return f"{rel}: {len(lines)} new lines (max {EN.MAX_MEMORY_LINES})", None
        if len(new.encode()) > EN.MEMORY_CAP:
            return f"{rel}: over its {EN.MEMORY_CAP}-byte cap: write memory_summary.md instead", None
        return None, "append"
    if sub == "memory_summary.md":
        size = os.path.getsize(mem) if os.path.exists(mem) else 0
        if size <= EN.MEMORY_CAP - EN.SUMMARY_ROOM:
            return f"{rel}: a summary may replace memory only near its cap ({size} of {EN.MEMORY_CAP} bytes)", None
        if os.path.getsize(os.path.join(sandbox, rel)) > EN.MAX_SUMMARY:
            return f"{rel}: larger than {EN.MAX_SUMMARY} bytes", None
        return None, "summary"
    if re.fullmatch(r"work/[a-z0-9_]{1,40}\.py", sub):
        src = read(os.path.join(sandbox, rel))
        if len(src.encode()) > MAX_WORK_BYTES:
            return f"{rel}: larger than {MAX_WORK_BYTES} bytes", None
        try:
            __import__("ast").parse(src)
        except SyntaxError as e:
            return f"{rel}: syntax error: {e}", None
        work = os.path.join(repo, base, "work")
        have = {f for f in os.listdir(work) if f.endswith(".py")} if os.path.isdir(work) else set()
        if os.path.basename(rel) not in have and len(have) >= MAX_WORK_FILES:
            return f"{rel}: work/ already holds {MAX_WORK_FILES} scripts: update one instead", None
        return None, "work"
    return (f"{rel}: not on the ensemble allowlist (notes/, memory.md, work/<name>.py; brief.md and state.json are"
            f" not the ensemble's to write; data files are not kept: rebuild them from a work/ script)"), None


def check_agent(rel, sandbox, repo):
    import desk_agents
    if rel == desk_agents.SETTINGS:   # the manager's settings (max_ideas, max_runs): bounds checked
        why = desk_agents.validate_settings(read(os.path.join(sandbox, rel)))
        return f"{rel}: {why}" if why else None
    m = AGENT_FILE.match(rel)
    if not m:
        return f"{rel}: the director may only write agents/<name>.md or agents/manager.json"
    why = desk_agents.validate(read(os.path.join(sandbox, rel)), m.group(1), director_wrote=True)
    if why:
        return f"{rel}: {why}"
    if not os.path.exists(os.path.join(repo, rel)) and len(desk_agents.roster(repo)) >= desk_agents.MAX_AGENTS:
        return f"{rel}: already {desk_agents.MAX_AGENTS} agents; retire or edit one instead"
    return None


OUTBOX = "board/outbox.jsonl"
MAX_POSTS, MAX_POST_BODY, MAX_REFS = 10, 2_000, 5


def known_names(repo):
    import board, desk_agents, ensembles
    import services
    return (set(desk_agents.roster(repo)) | desk_agents.LOCKED | set(ensembles.all_ensembles(repo))
            | set(services.SERVICES) | {board.HUMAN, "all"})


def check_outbox(sandbox, repo, agent):
    """(messages to post, reasons for dropped lines) from a sandbox's board/outbox.jsonl. Pure apart from reading."""
    import board
    names, ids = known_names(repo), {m["id"] for m in board.read_all(repo)}
    good, bad = [], []
    for k, raw in enumerate(read(os.path.join(sandbox, OUTBOX)).splitlines(), start=1):
        if not raw.strip():
            continue
        where = f"{OUTBOX} line {k}"
        if len(good) >= MAX_POSTS:
            bad.append(f"{where}: more than {MAX_POSTS} messages in one run")
            continue
        try:
            m = __import__("json").loads(raw)
        except ValueError:
            bad.append(f"{where}: not JSON")
            continue
        if not isinstance(m, dict) or set(m) - {"to", "topic", "body", "refs", "re"}:
            bad.append(f"{where}: only to, topic, body, refs, re (from is set by the desk)")
            continue
        to = [m["to"]] if isinstance(m.get("to"), str) else m.get("to")
        refs = m.get("refs") or []
        if not isinstance(to, list) or not to or any(t not in names or t == agent for t in to):
            bad.append(f"{where}: 'to' must name known agents, {board.HUMAN} or all (not itself): {to!r}"[:200])
        elif m.get("topic") not in board.AGENT_TOPICS:
            bad.append(f"{where}: topic must be one of {', '.join(board.AGENT_TOPICS)}")
        elif not isinstance(m.get("body"), str) or not m["body"].strip() or len(m["body"]) > MAX_POST_BODY:
            bad.append(f"{where}: body must be 1..{MAX_POST_BODY} characters")
        elif not isinstance(refs, list) or len(refs) > MAX_REFS or not all(
                isinstance(r, str) and not os.path.isabs(r) and ".." not in r.split("/")
                and os.path.exists(os.path.join(repo, r)) for r in refs):
            bad.append(f"{where}: refs must be at most {MAX_REFS} existing desk paths")
        elif m.get("re") is not None and m["re"] not in ids:
            bad.append(f"{where}: re: no message {m['re']!r}")
        else:
            good.append({"to": to, "topic": m["topic"], "body": m["body"], "refs": refs, "re": m.get("re")})
    return good, bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sandbox")
    ap.add_argument("--repo", default=os.path.join(os.path.dirname(__file__), ".."))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--role", choices=("coach", "scout", "quant", "skeptic", "ideas", "code", "director", "ensemble", "review"), default="coach")
    ap.add_argument("--name", default="", help="the one rule name a quant/code/skeptic run may write for; the agent for ideas")
    ap.add_argument("--update", action="store_true", help="code role: the rule file may be replaced (a crashed rule's repair)")
    ap.add_argument("--agent", default="", help="ideas/code/director: the agent's name, posted as 'from' on the board")
    a = ap.parse_args(argv)
    repo, sandbox = os.path.abspath(a.repo), os.path.abspath(a.sandbox)
    applied, rejected, ideas, notes = [], [], 0, 0
    changed = changed_files(sandbox)
    agent_files = [r for r in changed if r.startswith("agents/") or (r.startswith("ensembles/") and r.endswith("/brief.md"))]
    import board
    if not hasattr(board, "flag"):   # a long-running desk manager imported an older scripts/board.py: use the file's
        import importlib
        importlib.reload(board)
    outbox = OUTBOX in changed and a.role in ("ideas", "code", "director", "ensemble", "review")
    new_text = {}   # what each file adds (new lines only), for the escalation flags after applying
    for rel in changed:
        src = os.path.join(sandbox, rel)
        if rel == OUTBOX or not os.path.isfile(src):
            continue
        old = read(os.path.join(repo, rel)).splitlines() if os.path.isfile(os.path.join(repo, rel)) else []
        try:
            new_text[rel] = "\n".join(l for l in read(src).splitlines() if l not in set(old))
        except UnicodeDecodeError:
            pass
    for rel in changed:
        if rel == OUTBOX and outbox:
            continue   # after the other files: a message may refer to a card written in this same run
        src = os.path.join(sandbox, rel)
        if os.path.isdir(src) or not os.path.exists(src):
            rejected.append(f"{rel}: deleted or not a file")
            continue
        if a.role in ("quant", "skeptic", "code"):
            if not re.fullmatch(r"[a-z][a-z0-9_]{1,40}", a.name):
                why = "--name is required for the quant, code and skeptic roles"
            elif a.role in ("quant", "code"):
                why = check_rule(rel, sandbox, repo, a.name, update=a.role == "code" and a.update)
            else:
                why = check_review(rel, sandbox, repo, a.name)
            if why is None and not a.dry_run:
                os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
                with open(os.path.join(repo, rel), "w" if a.role == "code" and a.update else "x", encoding="utf-8") as f:
                    f.write(read(src))
        elif a.role == "ideas":
            if not re.fullmatch(r"[a-z][a-z0-9_]{1,30}", a.name):
                why = "--name (the agent) is required for the ideas role"
            elif IDEA.match(rel):
                why = check_idea(rel, sandbox, repo, desk_source=True)
                if why is None and ideas >= MAX_AGENT_IDEAS:
                    why = f"{rel}: more than {MAX_AGENT_IDEAS} cards in one run"
                ideas += why is None
            else:
                why = check_note(rel, sandbox, repo, a.name)
                if why is None and notes >= 1:
                    why = f"{rel}: only one note per run"
                notes += why is None
            if why is None and not a.dry_run:
                os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
                with open(os.path.join(repo, rel), "x", encoding="utf-8") as f:
                    f.write(read(src))
        elif a.role == "review":   # an early review: board messages only (handled after this loop)
            why = f"{rel}: an early review may only post board messages (board/outbox.jsonl)"
        elif a.role == "ensemble":
            import ensembles as EN
            how = None
            if not EN.NAME.match(a.name or "") or not os.path.exists(os.path.join(repo, "ensembles", a.name, "brief.md")):
                why = "--name must be an ensemble with a brief"
            elif IDEA.match(rel):
                why = check_idea(rel, sandbox, repo, desk_source=True, source_prefix=f"ensembles/{a.name}/notes/")
                if why is None and ideas >= EN.MAX_CARDS:
                    why = f"{rel}: more than {EN.MAX_CARDS} cards in one turn"
                ideas += why is None
                how = "new"
            else:
                why, how = check_ensemble_file(rel, sandbox, repo, a.name)
                if why is None and how == "new":
                    why = f"{rel}: only one note per turn" if notes >= 1 else None
                    notes += why is None
            if why is None and not a.dry_run:
                dst = os.path.join(repo, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                if how == "new":
                    with open(dst, "x", encoding="utf-8") as f:
                        f.write(read(src))
                elif how in ("append", "work"):
                    with open(dst, "w", encoding="utf-8") as f:
                        f.write(read(src))
                else:   # summary: the old memory to history, the summary becomes memory.md
                    base = os.path.join(repo, "ensembles", a.name)
                    os.makedirs(os.path.join(base, "history"), exist_ok=True)
                    stamp = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y%m%dT%H%M%S")
                    os.replace(os.path.join(base, "memory.md"), os.path.join(base, "history", f"memory-{stamp}.md"))
                    with open(os.path.join(base, "memory.md"), "w", encoding="utf-8") as f:
                        f.write(read(src))
        elif a.role == "director":
            import ensembles as EN
            mb = EN.BRIEF_FILE.match(rel)
            if mb:
                import desk_agents
                why = EN.check_coordinator_brief(read(src), mb.group(1), repo,
                                                 desk_agents.settings(repo).get("max_ensembles", 3))
                why = f"{rel}: {why}" if why else None
            else:
                why = check_agent(rel, sandbox, repo)
            if why is None and len(agent_files) > 1:
                why = f"{rel}: the director changed {len(agent_files)} agent/brief files; ONE change per run"
            if why is None and not a.dry_run:
                if mb:
                    line = EN.apply_coordinator_brief(mb.group(1), read(src), repo)
                    print("director:", line)
                    import board
                    board.safe_post(board.DESK, [board.HUMAN], "note", f"FYI {line}. Pause or close it with "
                                    f"python scripts/ensembles.py pause|close {mb.group(1)}", [rel], root=repo)
                else:
                    import desk_agents
                    print("director:", desk_agents.apply_change(repo, rel, read(src)))
        elif a.role == "scout":
            why = check_idea(rel, sandbox, repo) if IDEA.match(rel) else f"{rel}: not on the scout allowlist"
            if why is None and ideas >= MAX_IDEAS:
                why = f"{rel}: more than {MAX_IDEAS} cards in one run"
            if why is None:
                ideas += 1
                if not a.dry_run:
                    os.makedirs(os.path.join(repo, "ideas"), exist_ok=True)
                    with open(os.path.join(repo, rel), "x", encoding="utf-8") as f:
                        f.write(read(src))
        elif JOURNAL.match(rel):
            why = check_journal(rel, sandbox, repo)
            if why is None and not a.dry_run:
                os.makedirs(os.path.join(repo, "journal"), exist_ok=True)
                with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
                    f.write(read(src))
        elif rel in ("lessons.md", "reports/trials.csv"):
            tail, why = appended_text(rel, sandbox, repo)
            if why is None:
                why = check_lessons(tail) if rel == "lessons.md" else check_trials(tail, repo)
            if why is None and not a.dry_run:
                old = read(os.path.join(repo, rel))
                if rel == "lessons.md" and old.endswith(PLACEHOLDER) and not read(src).startswith(old):
                    old = old[: -len(PLACEHOLDER)]  # the first real lesson replaces the placeholder row
                with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
                    f.write(old + tail)
        else:
            why = f"{rel}: not on the allowlist"
        (rejected if why else applied).append(why or rel)
    if outbox:
        import board
        agent = a.agent or a.name
        if not re.fullmatch(r"[a-z][a-z0-9_]{1,40}", agent) or agent in (board.DESK, board.HUMAN):
            rejected.append(f"{OUTBOX}: --agent is required (and may not be {board.DESK} or {board.HUMAN})")
        else:
            good, bad = check_outbox(sandbox, repo, agent)
            for m in good:
                if not a.dry_run:
                    posted = board.post(agent, m["to"], m["topic"], m["body"], m["refs"], m["re"], root=repo)
                    board.flag(f"board message #{posted['id']} from {agent}", m["body"], re_id=posted["id"], root=repo)
            if good:
                applied.append(f"{OUTBOX}: {len(good)} message(s) posted as {agent}")
            rejected += bad
    if not a.dry_run:   # escalation flags on everything this agent got onto the desk (new lines only)
        import board
        who = a.agent or a.name or a.role
        for rel in applied:
            rel = rel.split(":")[0]
            if rel in new_text and board.suppression_hits(new_text[rel]):
                board.flag(f"{rel} (from {who}, role {a.role})", new_text[rel], refs=[rel], root=repo)
    tag = "would apply" if a.dry_run else "applied"
    print(f"{tag}: {', '.join(applied) if applied else 'nothing'}")
    for r in rejected:
        print(f"rejected: {r}")
    return applied, rejected


if __name__ == "__main__":
    main()
    sys.exit(0)
