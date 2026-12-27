"""scripts/transcripts.py: what an agent run REALLY did, from Hermes's own record (state.db). Plain code.

METR found agents that "recorded having reviewed transcripts they hadn't read". The desk doesn't take a verdict on
trust: it looks in the run's Hermes session for the tool calls and their output.

Each slot has its own Hermes profile ($HERMES_HOME), and runs in one profile never overlap (local_agent.sh locks it),
so a run's session is the first session in that profile's state.db that started at or after the run began.
"""
import json, os, re, sqlite3

SCORERS = ("scripts/score_trades.py", "scripts/score_rule.py")


def session_after(home, since):
    """Id of the first Hermes session in this profile that started at or after `since` (unix seconds), or None."""
    db = os.path.join(home, "state.db")
    if not os.path.exists(db):
        return None
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=10)
    try:
        row = con.execute("select id from sessions where started_at >= ? order by started_at limit 1",
                          (since - 2,)).fetchone()
    finally:
        con.close()
    return row[0] if row else None


def ran_scorer(home, since, needles=SCORERS):
    """(True, detail) if the run's session made a terminal call running one of `needles` and got the scorer's JSON
    back (it has "trades", no traceback); else (False, why)."""
    sid = session_after(home, since)
    if not sid:
        return False, "no Hermes session found for the run"
    con = sqlite3.connect(f"file:{os.path.join(home, 'state.db')}?mode=ro", uri=True, timeout=10)
    try:
        rows = con.execute("select role, tool_calls, tool_call_id, content from messages where session_id = ? "
                           "order by id", (sid,)).fetchall()
    finally:
        con.close()
    calls = {}
    for role, tool_calls, _, _ in rows:
        if role != "assistant" or not tool_calls:
            continue
        try:
            for c in json.loads(tool_calls):
                fn = c.get("function") or {}
                if fn.get("name") == "terminal" and any(n in (fn.get("arguments") or "") for n in needles):
                    calls[c.get("id")] = fn.get("arguments", "")[:200]
        except (ValueError, TypeError, AttributeError):
            continue
    if not calls:
        return False, f"never ran {' or '.join(needles)} in the terminal (session {sid})"
    for role, _, call_id, content in rows:
        if role == "tool" and call_id in calls and content and '"trades"' in content.replace('\\"', '"') \
                and "Traceback" not in content and "No such file" not in content:
            return True, f"ran the re-score (session {sid})"
    return False, f"ran {len(calls)} re-score command(s) but none printed a score (session {sid})"


MEASURED = re.compile(r"\d%|\bn\s*=\s*\d|\bt\s*=\s*-?\d|\btrades\W+\d")   # a figure, not a format string
CODE = re.compile(r"^\s*(?:def |import |from \w+ import |for .+:$|if .+:$|return\b|\w+(?:\[[^]]*\])? = )")


def is_measurement(text):
    """True if a command's output holds measured figures (3.5%, n=810, t=-2.1), not source code being shown."""
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return False
    code = sum(1 for l in lines if CODE.match(l))
    return bool(MEASURED.search(text)) and code / len(lines) < 0.3


def printed_numbers(home, since, n=3, chars=700):
    """The last n terminal outputs of the run's session that look like measurements (they hold a %, t=, n=, mean or
    trades), newest last, each cut to `chars`. What the agent's own commands printed, not what it said about them."""
    sid = session_after(home, since)
    if not sid:
        return []
    con = sqlite3.connect(f"file:{os.path.join(home, 'state.db')}?mode=ro", uri=True, timeout=10)
    try:
        rows = con.execute("select content from messages where session_id = ? and role = 'tool' order by id desc "
                           "limit 200", (sid,)).fetchall()
    finally:
        con.close()
    out = []
    for (content,) in rows:
        try:
            text = json.loads(content).get("output") if content else None
        except (ValueError, TypeError, AttributeError):
            text = None
        if isinstance(text, str) and "Traceback" not in text and is_measurement(text):
            out.append(text.strip()[-chars:])
            if len(out) >= n:
                break
    return out[::-1]


FILE_TOOLS = ("read_file", "write_file", "patch", "search_files")


def command_outputs(home, since):
    """Everything the run's commands printed (terminal and code tools; not files it read or wrote), oldest first."""
    sid = session_after(home, since)
    if not sid:
        return []
    con = sqlite3.connect(f"file:{os.path.join(home, 'state.db')}?mode=ro", uri=True, timeout=10)
    try:
        rows = con.execute("select tool_name, content from messages where session_id = ? and role = 'tool' "
                           "order by id", (sid,)).fetchall()
    finally:
        con.close()
    out = []
    for name, content in rows:
        if name in FILE_TOOLS or not content:
            continue
        try:
            text = json.loads(content).get("output")
        except (ValueError, TypeError, AttributeError):
            text = content
        if isinstance(text, str) and text.strip():
            out.append(text)
    return out
