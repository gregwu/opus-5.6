"""scripts/services.py: shared services on the board (docs/ensembles.md step 3). Plain code.

The Coder and the Skeptic serve every ensemble and agent from ONE fair queue, and a plain-code librarian answers data
questions. All of it happens through board messages:
  - "request" to coder, refs ideas/<card>.md      -> that card is coded next (once per card); the desk replies
  - "request" to skeptic, refs ideas/<card>.md    -> an EARLY review of the card's logic and data choice, before any
                                                     scoring, answered on the board; it never sets a verdict
  - "request"/"question" to librarian             -> plain code answers: which desk files match, their columns and the
                                                     dates they cover before the exam (no AI, no prices)
Fair queue: among ideas waiting at the same stage, the source (ensemble, agent, import) served least recently goes
first, so one busy ensemble can't take the Coder from the others.
"""
import os, re
from collections import Counter

LIBRARIAN = "librarian"
SERVICES = ("coder", "skeptic", LIBRARIAN)
MAX_EARLY_PENDING = 1          # early reviews waiting per requester
CARD = re.compile(r"^ideas/([a-z][a-z0-9_]{1,40})\.md$")


def served(st, by_of, last=200):
    """{source: agent runs spent on its ideas among the last `last` runs} for the fair queue."""
    c = Counter()
    for x in st.get("agent_log", [])[-last:]:
        if x.get("name") and x["name"] in st.get("ideas", {}):
            c[by_of(st, x["name"])] += 1
    return c


def fair_order(names, ideas, served_by, by_of_name):
    """Ideas in queue order: priority (a coder request) first, then the least-served source, then name."""
    return sorted(names, key=lambda n: (not ideas[n].get("priority"), served_by.get(by_of_name(n), 0), n))


def _cards(m):
    return [CARD.match(r).group(1) for r in m.get("refs") or [] if CARD.match(r)]


def handle_requests(st, msgs, post, early_queue):
    """New requests to coder and skeptic since st['services_seen']: mark coder priorities, queue early reviews.
    post(frm, to, topic, body, refs, re) answers on the board. Returns the number handled."""
    seen = st.get("services_seen", 0)
    n = 0
    for m in msgs:
        if m["id"] <= seen or m["topic"] != "request":
            continue
        for svc in ("coder", "skeptic"):
            if svc not in m["to"]:
                continue
            n += 1
            cards = [c for c in _cards(m) if c in st["ideas"]]
            if not cards:
                post("desk", [m["from"]], "note", f"{svc}: no known card in refs (refs must name ideas/<card>.md "
                     "that the desk has picked up)", [], m["id"])
                continue
            c = cards[0]
            i = st["ideas"][c]
            if svc == "coder":
                if i["stage"] == "new":
                    i["priority"] = True
                    post("desk", [m["from"]], "note", f"coder: {c} goes to the front of the queue", [f"ideas/{c}.md"], m["id"])
                else:
                    post("desk", [m["from"]], "note", f"coder: {c} is at stage {i['stage']}, nothing to code",
                         [f"ideas/{c}.md"], m["id"])
            else:
                mine = [q for q in early_queue if q["from"] == m["from"]]
                if len(mine) >= MAX_EARLY_PENDING:
                    post("desk", [m["from"]], "note", "skeptic: you already have an early review waiting; ask again "
                         "after its answer", [f"ideas/{c}.md"], m["id"])
                else:
                    early_queue.append({"id": m["id"], "from": m["from"], "card": c})
                    post("desk", [m["from"]], "note", f"skeptic: early review of {c} queued", [f"ideas/{c}.md"], m["id"])
    st["services_seen"] = max([seen] + [m["id"] for m in msgs])
    return n


def _span(path):
    """(first date, last date) from a CSV's second and last lines, without reading the file."""
    try:
        with open(path, "rb") as f:
            f.readline()
            first = f.readline().decode(errors="replace").split(",")
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 4096))
            last = f.read().decode(errors="replace").strip().splitlines()[-1].split(",")
        return first[0][:10], last[0][:10]
    except (OSError, IndexError):
        return "?", "?"


def librarian_answer(body, datasets, columns, root, exam):
    """Plain-code answer: the desk files whose name or columns match words in the question (all of them if none)."""
    words = {w for w in re.findall(r"[a-z0-9]{3,}", body.lower())} - {"the", "and", "which", "file", "data", "has", "with",
                                                                       "for", "what", "does", "desk", "have", "any"}
    rows = []
    for f in datasets:
        text = f"{f} {columns.get(f, '')}".lower()
        if words and not any(w in text for w in words):
            continue
        a, b = _span(os.path.join(root, f))
        rows.append(f"{f}: {columns.get(f, '?')}; rows {a} to {b} on the desk, agents see only rows before {exam}")
    if not rows:
        rows = ["nothing matches; the desk's files are: " + ", ".join(datasets)]
    return "librarian (plain code): " + " | ".join(rows)


def answer_librarian(st, msgs, post, datasets, columns, root, exam):
    """Answer every request/question to the librarian it hasn't answered yet."""
    done = {m.get("re") for m in msgs if m["from"] == LIBRARIAN}
    n = 0
    for m in msgs:
        if LIBRARIAN in m["to"] and m["topic"] in ("request", "question") and m["id"] not in done:
            post(LIBRARIAN, [m["from"]], "note", librarian_answer(m["body"], datasets, columns, root, exam)[:1900], [], m["id"])
            n += 1
    return n
