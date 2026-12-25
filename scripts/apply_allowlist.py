"""scripts/apply_allowlist.py: copy back ONLY what a sandboxed agent is allowed to add to the real desk.

    python scripts/apply_allowlist.py <sandbox dir> [--repo .] [--dry-run]

Allowed (everything else is rejected and reported, never copied):
  journal/YYYY-MM-DD.md   a NEW file (an existing journal is never overwritten), at most 20 KB
  lessons.md              lines APPENDED to the end (the old text must be an exact prefix), at most 5 new lines;
                          the shipped '*(empty)*' placeholder row may be replaced by the first lesson
  reports/trials.csv      rows APPENDED with the same header and consecutive trial numbers

The sandbox is a git repo whose first commit is the copy of the desk (scripts/local_agent.sh makes it),
so "what the agent changed" is `git status` there. The checks compare against the REAL repo at apply
time, so if the real file changed in the meantime the append no longer lines up and is rejected.
Exit code 0 even when something is rejected: the report says what happened.
"""
import argparse, csv, io, os, re, subprocess, sys

JOURNAL = re.compile(r"^journal/\d{4}-\d{2}-\d{2}\.md$")
MAX_JOURNAL_BYTES = 20_000
MAX_LESSON_LINES = 5


def changed_files(sandbox):
    out = subprocess.run(["git", "-C", sandbox, "status", "--porcelain", "-uall"],
                         capture_output=True, text=True, check=True).stdout
    return [line[3:].strip('"') for line in out.splitlines() if line.strip()]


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


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("sandbox")
    ap.add_argument("--repo", default=os.path.join(os.path.dirname(__file__), ".."))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    repo, sandbox = os.path.abspath(a.repo), os.path.abspath(a.sandbox)
    applied, rejected = [], []
    for rel in changed_files(sandbox):
        src = os.path.join(sandbox, rel)
        if os.path.isdir(src) or not os.path.exists(src):
            rejected.append(f"{rel}: deleted or not a file")
            continue
        if JOURNAL.match(rel):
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
    tag = "would apply" if a.dry_run else "applied"
    print(f"{tag}: {', '.join(applied) if applied else 'nothing'}")
    for r in rejected:
        print(f"rejected: {r}")
    return applied, rejected


if __name__ == "__main__":
    main()
    sys.exit(0)
