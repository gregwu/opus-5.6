"""scripts/turn_checks.py: plain-code checks after every ensemble turn and every failed code try. No AI.

What a human reviewer kept catching by hand on 2026-12-26, said at once by the desk, as a fact on the board:
  - a turn that saved no note: its results are lost (the numbers its commands printed are quoted from Hermes's record)
  - the same refusal turn after turn (memory edited instead of appended, notes overwritten); the third time it is a
    question to the human
  - rates written as '~12%' with no count next to them: not measured
  - more than one step marked done in one turn when the brief says ONE STEP PER TURN
  - a code try that wrote no rule file: a near-miss of the card's name in its transcript, a reply past the output cap
Judgment calls (a test on days already known to be winners, a first-hour high used as a return, many cuts, peeking)
are the monitor agent's (.claude/agents/monitor.md); monitor_task() builds its task from the same facts.
"""
import difflib, os, re
from collections import Counter

STEP_DONE = re.compile(r"(?i)\bsteps?\s+(\d+)(?:\s*(?:-|–|to)\s*(\d+))?\s+(?:is\s+|are\s+)?done\b")
ALL_STEPS_DONE = re.compile(r"\ball (\d+) (?:brief )?steps\b[^\n]*?\bdone\b", re.I)
APPROX = re.compile(r"~\s?\d+(?:\.\d+)?\s?%")
BOTH = re.compile(r"(?i)\b(?:holds?|held|lifts?)\b.*\bboth\s+halves\b|\bboth\s+halves\b.*\b(?:holds?|held)\b")
CORRECTING = re.compile(r"(?i)\bcorrect(?:ion|ed)\b|\b(?:was|is)\s+(?:wrong|false|incorrect)\b|\bclaimed\b"
                        r"|\b(?:does|did)\s*n[o']t\s+hold|\bnot\s+(?:hold|carried)|✗")
VS_BASE = re.compile(r"(?i)(\d+(?:\.\d+)?)\s?%\s*(?:/|vs\.?|versus)\s*(?:the\s+)?(?:half\s*\d\s+)?base\s*(\d+(?:\.\d+)?)\s?%"
                     r"|(\d+(?:\.\d+)?)\s?%\s*(?:vs\.?|versus)\s*(\d+(?:\.\d+)?)\s?%\s*(?:half\s*\d\s+)?base\b")
COUNTED = re.compile(r"\bn\s*=\s*\d|\d[\d,]*\s+of\s+\d")
REFUSALS = {"memory": "memory is append-only", "note": "notes are never overwritten"}
ESCALATE_AFTER = 3      # the same refusal this many turns in a row: a question to the human
MAX_QUOTE = 900         # characters of printed numbers quoted in a desk post
TAIL = 3000             # characters of transcript and of printed numbers in the monitor's task


def steps_done(text):
    """The step numbers a text marks done: 'Step 2 done', 'Step 4-7 done' (4, 5, 6, 7), and a condensed memory's
    'All 8 brief steps ... done' (1-8)."""
    out = set()
    for n in ALL_STEPS_DONE.findall(text or ""):
        out.update(range(1, min(int(n), 30) + 1))
    for a, b in STEP_DONE.findall(text or ""):
        lo, hi = int(a), int(b or a)
        if hi < lo or hi - lo > 20:
            hi = lo
        out.update(range(lo, hi + 1))
    return out


def approx_rates(text):
    """Lines that give a rate as '~12%' with no count (n=..., 'x of y') on the same line."""
    return [l.strip() for l in (text or "").splitlines() if APPROX.search(l) and not COUNTED.search(l)]


def false_both_halves(text, margin=0.2):
    """Lines that claim a feature holds in both halves while a rate on the same line is not above its base
    (e.g. 'H2 4.0%/base 4.1%. HOLDS both halves'). margin: percentage points a rate must clear its base by."""
    out = []
    for l in (text or "").splitlines():
        if BOTH.search(l) and not CORRECTING.search(l):   # a line correcting an old claim is not a claim
            pairs = [(m[0] or m[2], m[1] or m[3]) for m in VS_BASE.findall(l)]
            bad = [(r, b) for r, b in pairs if float(r) - float(b) < margin]
            if bad:
                out.append((l.strip(), bad))
    return out


PCT = re.compile(r"(?<![\w.])(-?\d{1,3}(?:,\d{3})*(?:\.\d+)?|-?\d+(?:\.\d+)?)\s?%")
COUNT = re.compile(r"(?i)\bn\s*=\s*(\d{1,3}(?:,\d{3})+|\d{2,})\b|(?<![\w.])(\d{1,3}(?:,\d{3})+|\d{2,})\s*/\s*(\d{1,3}(?:,\d{3})+|\d{2,})\b")
UNPRINTED_MIN, COPIED_MIN, COPIED_SHARE = 5, 10, 0.25   # figures a note may hold that this turn did not print
CELL = re.compile(r"\|\s*~?(\d{1,3}(?:,\d{3})+|\d{2,})\s*(?=\|)")   # a bare count in a table cell
NUM = re.compile(r"-?\d+(?:,\d{3})*(?:\.\d+)?")


def _nums(text):
    return {float(x.replace(",", "")) for x in NUM.findall(text or "")}


def note_figures(note):
    """[(token, value, decimals)] of the measured figures in a note: rates (x%), counts (n=, a/b, a bare count in a
    table row that has a rate). Pure."""
    out = []
    for m in PCT.finditer(note or ""):
        tok = m.group(1).replace(",", "")
        out.append((m.group(0), float(tok), len(tok.split(".")[1]) if "." in tok else 0))
    counts = [g for m in COUNT.finditer(note or "") for g in m.groups() if g]
    counts += [m.group(1) for l in (note or "").splitlines() if l.lstrip().startswith("|") and "%" in l
               for m in CELL.finditer(l)]
    return out + [(t, float(t.replace(",", "")), None) for t in counts]


def _found(v, d, nums):
    if d is None:   # a count: exactly
        return v in nums
    tol = 0.5 * 10 ** -d + 1e-9   # a rate: printed with more decimals, or as a fraction
    return any(abs(x - v) <= tol or abs(x * 100 - v) <= tol for x in nums)


def figure_sources(note, printed, known="", older=None):
    """Where the note's figures come from: (n figures, [printed by no command and not in `known` (memory, brief) nor
    an older note], {older note: [figures found only there]}). Pure."""
    seen, have = _nums(printed), _nums(known)
    olds = {k: _nums(v) for k, v in (older or {}).items()}
    nowhere, copied, figs = [], {}, note_figures(note)
    for tok, v, d in figs:
        if _found(v, d, seen) or v in have:
            continue
        src = next((k for k, nums in sorted(olds.items(), reverse=True) if v in nums), None)
        if src:
            copied.setdefault(src, []).append(tok)
        else:
            nowhere.append(tok)
    return len(figs), list(dict.fromkeys(nowhere)), {k: list(dict.fromkeys(v)) for k, v in copied.items()}


def name_typos(text, name, top=3):
    """[(spelling, count)] of names in `text` that are near-misses of `name` (premaster_ for premarket_), variant
    keys included (their part before '__')."""
    seen = Counter(t.split("__")[0] for t in re.findall(r"[a-z][a-z0-9_]{3,80}", text or ""))
    want = name.split("_")
    out = []
    for tok, k in seen.items():
        parts = tok.split("_")
        if tok == name or len(parts) != len(want):
            continue
        diff = [(a, b) for a, b in zip(parts, want) if a != b]
        if len(diff) != 1:
            continue
        a, b = diff[0]
        if abs(len(a) - len(b)) <= 2 and min(len(a), len(b)) >= 4 \
                and difflib.SequenceMatcher(None, a, b).ratio() >= 0.6:
            out.append((tok, k))
    return sorted(out, key=lambda x: -x[1])[:top]


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def refusal_kinds(rejected):
    """{kind: the first refusal text of that kind} among a turn's refused files."""
    out = {}
    for r in rejected or []:
        for kind, needle in REFUSALS.items():
            if needle in r and kind not in out:
                out[kind] = r
    return out


def ensemble_findings(name, turn, applied, rejected, note_text, old_memory, new_memory, brief, printed, history,
                      human="greg", outputs=None, older=None):
    """(desk post body or None, question for the human or None, updated history) for one ensemble turn. Pure.
    history: the ensemble's state.json 'checks' ({"streak": {kind: turns in a row}}). outputs: everything the turn's
    commands printed (None: not read, the figure check is skipped); older: {older note name: text}."""
    hist = {"streak": dict((history or {}).get("streak", {}))}
    lines, question = [], None
    if not any("/notes/" in p for p in applied or []):
        quote = "\n".join(printed or [])[-MAX_QUOTE:]
        lines.append(f"Turn {turn} saved NO note, so whatever it measured is lost to the desk. "
                     + (f"The last numbers its commands printed (from Hermes's record, not checked):\n{quote}"
                        if quote else "Its commands printed no numbers the desk could find.")
                     + "\nWrite the note FIRST, then add to it after each measurement.")
    kinds = refusal_kinds(rejected)
    for kind in REFUSALS:
        hist["streak"][kind] = hist["streak"].get(kind, 0) + 1 if kind in kinds else 0
    for kind, text in kinds.items():
        n = hist["streak"][kind]
        lines.append(f"Refused{f' for the {ordinal(n)} turn in a row' if n > 1 else ''}: {text[:400]}")
        if n >= ESCALATE_AFTER:
            question = (f"Ensemble {name} has had the same refusal ({kind}) {n} turns in a row: {text[:300]} "
                        f"Its lessons are not being kept. Change its brief or prompt, or pause it: "
                        f"python scripts/ensembles.py pause {name}. Reply here when decided.")
    if outputs is not None and note_text:
        n, nowhere, copied = figure_sources(note_text, "\n".join(outputs), (old_memory or "") + "\n" + (brief or ""),
                                            older)
        if len(nowhere) >= UNPRINTED_MIN:
            lines.append(f"Figures no command printed: {len(nowhere)} of the note's {n} figures were printed by no"
                         f" command this turn and are in no earlier note or memory, e.g. {', '.join(nowhere[:8])}."
                         " Cite only what a command printed, or write 'not measured'.")
        k = sum(len(v) for v in copied.values())
        if k >= COPIED_MIN and k >= COPIED_SHARE * n:
            src = ", ".join(f"{f}: {len(v)}" for f, v in sorted(copied.items(), key=lambda x: -len(x[1]))[:3])
            lines.append(f"Copied, not measured this turn: {k} of the note's {n} figures appear only in older notes"
                         f" ({src}) and no command printed them this turn, e.g."
                         f" {', '.join(next(iter(sorted(copied.items(), key=lambda x: -len(x[1]))))[1][:6])}."
                         " Do not present them as this turn's step: rerun the script and cite what it prints, or"
                         " label them 'earlier result, note <name>, not rechecked'.")
    approx = approx_rates(note_text)
    if approx:
        lines.append("Not measured: rates with no count, e.g. " + " | ".join(a[:120] for a in approx[:3])
                     + ". Report n and the rate, or write 'not measured'.")
    delta = new_memory[len(old_memory):] if (new_memory or "").startswith(old_memory or "") else (new_memory or "")
    both = false_both_halves((note_text or "") + "\n" + delta)
    if both:
        lines.append("Claims 'both halves' where a half shows no lift over its base: "
                     + " | ".join(f"'{l[:300]}{'...' if len(l) > 300 else ''}' (no lift: {', '.join(f'{r}% vs base {b}%' for r, b in bad)})"
                                for l, bad in both[:3])
                     + ". A feature holds only if EACH half's rate is above THAT half's base; otherwise it does not go"
                       " into the combination step. Correct it in memory.md with a CORRECTION line at the end.")
    if "ONE STEP PER TURN" in (brief or ""):
        before = steps_done(old_memory)
        delta = new_memory[len(old_memory):] if (new_memory or "").startswith(old_memory or "") else ""
        claimed = sorted(steps_done(delta + "\n" + (note_text or "")) - before)
        if len(claimed) > 1:
            nxt = min(set(range(1, 30)) - before)
            lines.append(f"Turn {turn} marks steps {', '.join(map(str, claimed))} done; memory.md had "
                         f"{', '.join(map(str, sorted(before))) or 'none'}. The brief allows ONE step per turn: "
                         f"the next is step {nxt}, measured with tables in the note.")
    body = (f"Desk check of turn {turn} (plain code, facts):\n" + "\n".join(f"{k}) {l}" for k, l in
                                                                    enumerate(lines, 1))) if lines else None
    return body, question, hist


def code_findings(name, try_no, log_text):
    """Desk post body for a code try that wrote no rule file. Pure."""
    parts = [f"Code try {try_no} on {name} wrote no valid rule file."]
    typos = name_typos(log_text, name)
    if typos:
        parts.append("Its transcript spells the name differently: "
                     + ", ".join(f"{t!r} ({k}x)" for t, k in typos) + f". The name is exactly {name!r}.")
    if "Response remained truncated" in (log_text or ""):
        parts.append("A reply ran past the output cap (MAX_TOKENS) four times and the run stopped.")
    tail = " ".join(l.strip() for l in (log_text or "").strip().splitlines()[-6:] if l.strip())[-400:]
    if tail:
        parts.append(f"Last lines of its transcript: {tail}")
    return " ".join(parts)


MONITOR_TURNS = 12   # the monitor's tool calls (MAX_TURNS)
# Models that need more: Qwen4 spent all 12 investigating and never wrote its outbox (replay 2026-12-27, monitor_t34).
MONITOR_TURNS_BY_MODEL = (("qwen4", 20),)


def monitor_turns(model):
    """MAX_TURNS for the monitor on the served model (its name as vLLM gives it; None: the default)."""
    m = (model or "").lower()
    return next((n for key, n in MONITOR_TURNS_BY_MODEL if key in m), MONITOR_TURNS)


def monitor_task(item, human="greg"):
    """The monitor agent's task for one queued review (item: see desk_manager.queue_monitor). Pure."""
    name, kind = item["name"], item["kind"]
    if kind == "ensemble":
        files = (f"its brief ensembles/{name}/brief.md, memory ensembles/{name}/memory.md, the note THIS turn saved: "
                 f"{', '.join(item.get('notes') or []) or 'NONE (older notes in notes/ are from earlier turns: do not review them as this turn)'}"
                 f", and its scripts in ensembles/{name}/work/")
        to = f'["{name}"]'
        rules = (f"\nWHAT THE ENSEMBLE MAY WRITE (never advise otherwise: anything else is refused): ONE new note per turn"
                 f" (ensembles/{name}/notes/<date>-<n>.md, never an old note edited); memory.md append-only (old lines"
                 f" kept, corrections as new lines at the end); scripts ensembles/{name}/work/<name>.py (at most 20,"
                 f" update one when full); idea cards in ideas/. state.json and brief.md are the desk's: never ask the"
                 f" ensemble to write them.")
    else:
        files = f"the idea card ideas/{name}.md and, if it exists, backtests/agent_rules/{name}.py"
        to = f'["{item.get("agent") or human}"]'
        rules = ""
    retry = (f"YOUR LAST TRY AT THIS REVIEW POSTED NOTHING: the desk refused {'; '.join(item['retry'])[:600]}. Write the"
             f" review again and check the file as below.\n" if item.get("retry") else "")
    return f"""MONITOR REVIEW of {item['what']}. You are the desk's monitor: you read what an agent just did, check it
against the desk rules (CLAUDE.md, AGENTS.md) and its brief or card, and post corrections on the board. You change
nothing else: write ONLY board/outbox.jsonl.

WHAT THE DESK RECORDED (plain code, facts): {item.get('event', '')[:1500]}
{item.get('desk') or 'The desk check found nothing.'}

READ in /workspace: {files}.{rules}

WHAT ITS COMMANDS PRINTED LAST (Hermes's record):
{(item.get('printed') or 'nothing recorded')[-TAIL:]}

THE END OF ITS TRANSCRIPT (its own reasoning, not evidence):
{(item.get('log_tail') or 'not recorded')[-TAIL:]}

CHECK what needs judgment (the facts above are already posted; repeat them only if you add something):
1. Every number in the note: printed by a command (above, or a work/ script you rerun)? A rate with no count is not measured.
2. A "tradable" test or a rate computed only on days already known to be winners (outcome selection).
3. A return a buyer could not get: a first-hour HIGH, a close used before it happened.
4. Peeking: a feature built from a bar that was not complete at the decision time. And the opposite: indicators
   that need 20+ bars built from one day's bars only come out empty; history from earlier days is allowed.
5. Counts that disagree with the brief's base rate, or windows that differ between steps.
5b. Every "holds in both halves" claim: compare EACH half's rate with THAT half's base (not the overall base). A half
   at or below its base means it does not hold, whatever the other half shows. Say which half fails, with the numbers.
6. Many cuts: buckets kept after slicing many features or groups are leads, not findings.
7. The brief's process: one step per turn, steps in order, both halves, the tradable test before any card.
8. For a failed code try: why no file (going round the same question, a wrong name, the output cap), and what in
   its TASK would have prevented it.
You may rerun a work/ script or use pandas to check a number (the data stops before 2026-11-01): at most 6 commands.

{retry}POST at most 3 messages, one JSON object per line in board/outbox.jsonl, keys to, topic, body, refs:
- to {to}, topic "note": numbered corrections, each naming the file and the number it is about, then what to do next.
- to ["director"], topic "request": a change to an agent prompt or a limit that would prevent this next time, only if one would.
- to ["{human}"], topic "request": a change to desk CODE or to a brief (only the human makes those): what, where, why,
  with the evidence. Only if needed.
If everything was fine, post one short note saying what you checked. Each body at most 2000 characters.
RUN these two commands with your terminal tool (a command only written in your answer posts nothing).
WRITE the file with Python so every line is valid JSON (never type JSON by hand: quotes and newlines in a body break it):
python3 - <<'EOF'
import json
m = [{{"to": {to}, "topic": "note", "body": '''1) ...''', "refs": []}}]
open("board/outbox.jsonl", "w").write("".join(json.dumps(x) + "\\n" for x in m))
EOF
Then CHECK it and fix it until this prints OK; a line that does not parse is thrown away and nothing is posted:
  python3 -c 'import json; [json.loads(l) for l in open("board/outbox.jsonl") if l.strip()]; print("OK")'
"""
