"""scripts/paper_rule.py: which rule the paper account trades.

    python scripts/paper_rule.py          # prints "<rule> <champion|demo>"

The playbook's champion ("Champion: `name`" in playbook.md) once one has survived the practice test, the
exam, the Skeptic and the promotion gate; until then the demo rule trend50, which only exercises the
plumbing. The name must be a rule the paper loop can run (backtests/run.py RULES), else it is ignored.
"""
import os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
DEMO = "trend50"


def champion(playbook_text, known):
    m = re.search(r"^Champion:\s*`?([A-Za-z_]\w*)`?\s*$", playbook_text, re.M)
    return m.group(1) if m and m.group(1) in known else None


def main():
    from backtests.run import RULES
    path = os.path.join(ROOT, "playbook.md")
    name = champion(open(path, encoding="utf-8").read() if os.path.exists(path) else "", RULES)
    print(f"{name} champion" if name else f"{DEMO} demo")


if __name__ == "__main__":
    main()
