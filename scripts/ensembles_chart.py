"""scripts/ensembles_chart.py: reports/ensembles.html, who talks to whom on the desk (docs/ensembles.md step 5).

Plain code, no CDN. Nodes: the human, the desk (plain code), the ensembles, the agents and the services. A node's size
is its agent runs (state agent_log); an edge's width is the number of board messages between the two (either way);
edges that touch the human are green. A dark ring marks an ensemble with a card past practice (practice_pass or
accepted). Hover a node or an edge for its numbers; the table under the chart has every edge.

    python scripts/ensembles_chart.py      # writes reports/ensembles.html from reports/manager_state.json
"""
import html, json, math, os, sys
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = "reports/ensembles.html"
W, H = 900, 640
CX, CY = W / 2, H / 2 + 20
PASSED = ("practice_pass", "accepted")
KINDS = (  # kind, label, css var (fixed categorical order: slots 1-3; the human green as asked; the desk neutral)
    ("ensemble", "ensemble", "--series-1"),
    ("agent", "agent", "--series-2"),
    ("service", "service", "--series-3"),
    ("human", "you", "--human"),
    ("desk", "desk (plain code)", "--neutral"),
)
CSS = """
:root { --surface-1:#ffffff; --text-primary:#191919; --text-secondary:#666666; --grid:#e3e3e3;
  --series-1:#257de0; --series-2:#f47230; --series-3:#00b894; --human:#008a17; --neutral:#8c8c8c; }
@media (prefers-color-scheme: dark) { :root { --surface-1:#191919; --text-primary:#efefef; --text-secondary:#9c9c9c;
  --grid:#383838; --series-1:#338ced; --series-2:#e76624; --series-3:#00a888; --human:#0aac23; --neutral:#7a7a7a; } }
body { background:var(--surface-1); color:var(--text-primary); font:14px system-ui,sans-serif; margin:24px; }
h1 { font-size:18px; margin:0 0 4px; } p.sub { color:var(--text-secondary); margin:0 0 12px; }
.legend { display:flex; gap:16px; flex-wrap:wrap; margin:0 0 8px; color:var(--text-secondary); }
.legend span { display:inline-flex; align-items:center; gap:6px; }
.legend i { width:10px; height:10px; border-radius:50%; display:inline-block; }
svg text { fill:var(--text-primary); font-size:12px; paint-order:stroke; stroke:var(--surface-1); stroke-width:3px; }
svg .edge { stroke:var(--neutral); stroke-opacity:.55; stroke-linecap:round; }
svg .edge.human { stroke:var(--human); stroke-opacity:.8; }
svg .hit { stroke:transparent; stroke-width:14px; }
svg g.edgeg:hover .edge, svg g.node:hover circle.dot { stroke-opacity:1; filter:brightness(1.1); }
svg circle.dot { stroke:var(--surface-1); stroke-width:2px; }
svg circle.ring { fill:none; stroke:var(--text-primary); stroke-width:2px; }
table { border-collapse:collapse; margin-top:16px; } td, th { padding:3px 10px; border-bottom:1px solid var(--grid);
  text-align:left; } td.n { text-align:right; font-variant-numeric:tabular-nums; }
details summary { cursor:pointer; color:var(--text-secondary); margin-top:12px; }
"""


def graph(st, msgs, ens, roster, services, human, desk="desk"):
    """(nodes {name: {kind, runs, passed}}, edges Counter{(a, b): n}) from the state and the board."""
    runs = Counter(x.get("agent") for x in st.get("agent_log", []))
    nodes = {human: {"kind": "human"}, desk: {"kind": "desk"}}
    for n in ens:
        cards = [i for i in st.get("ideas", {}).values() if i.get("by") == n]
        nodes[n] = {"kind": "ensemble", "passed": any(i.get("stage") in PASSED for i in cards),
                    "status": ens[n]["status"]}
    for n in roster:
        nodes.setdefault(n, {"kind": "agent"})
    for n in services:
        nodes.setdefault(n, {"kind": "service"})
    edges = Counter()
    for m in msgs:
        for t in m.get("to", []):
            if t == "all" or t == m["from"]:
                continue
            for x in (m["from"], t):
                nodes.setdefault(x, {"kind": "agent"})
            edges[tuple(sorted((m["from"], t)))] += 1
    for n, v in nodes.items():
        v["runs"] = runs.get(n, 0)
    return nodes, edges


def layout(nodes):
    """Desk in the middle, you at the top, ensembles on the inner ring, agents and services on the outer one."""
    pos = {}
    for n, v in nodes.items():
        if v["kind"] == "desk":
            pos[n] = (CX, CY)
        elif v["kind"] == "human":
            pos[n] = (CX, 48)
    def ring(names, r, start):
        for k, n in enumerate(names):
            a = start + 2 * math.pi * k / max(1, len(names))
            pos[n] = (CX + r * math.cos(a), CY + r * 0.82 * math.sin(a))
    ring(sorted(n for n, v in nodes.items() if v["kind"] == "ensemble"), 140, math.pi / 2)
    ring(sorted(n for n, v in nodes.items() if v["kind"] in ("agent", "service")), 260, math.pi / 2 + 0.35)
    return pos


def radius(runs):
    return min(30, 8 + 3 * math.sqrt(runs))


def svg(nodes, edges):
    pos = layout(nodes)
    color = {k: var for k, _, var in KINDS}
    top = max(edges.values() or [1])
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" style="max-width:{W}px" role="img" '
           f'aria-label="Board messages between the desk, its ensembles, agents and services">']
    for (a, b), n in sorted(edges.items()):
        (x1, y1), (x2, y2) = pos[a], pos[b]
        w = 1.5 + 6 * math.sqrt(n / top)
        cls = "edge human" if "human" in (nodes[a]["kind"], nodes[b]["kind"]) else "edge"
        out.append(f'<g class="edgeg"><title>{html.escape(a)} \u2194 {html.escape(b)}: {n} message(s)</title>'
                   f'<line class="{cls}" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke-width="{w:.1f}"/>'
                   f'<line class="hit" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"/></g>')
    for n, v in sorted(nodes.items()):
        x, y = pos[n]
        r = radius(v["runs"])
        sent = sum(c for e, c in edges.items() if n in e)
        tip = f"{n} ({v['kind']}{', ' + v['status'] if v.get('status') else ''}): {v['runs']} agent run(s), {sent} message(s)"
        if v.get("passed"):
            tip += ", a card past practice"
        ring = f'<circle class="ring" cx="{x:.1f}" cy="{y:.1f}" r="{r + 5:.1f}"/>' if v.get("passed") else ""
        off = r + (5 if v.get("passed") else 0)
        dy = off + 16 if y >= CY - 1 else -(off + 8)
        out.append(f'<g class="node"><title>{html.escape(tip)}</title>{ring}'
                   f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 6:.1f}" fill="transparent"/>'
                   f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="var({color[v["kind"]]})"/>'
                   f'<text x="{x:.1f}" y="{y + dy:.1f}" text-anchor="middle">{html.escape(n)}</text></g>')
    out.append("</svg>")
    return "".join(out)


def page(nodes, edges, at):
    legend = "".join(f'<span><i style="background:var({var})"></i>{lab}</span>' for k, lab, var in KINDS
                     if any(v["kind"] == k for v in nodes.values()))
    legend += ('<span><i style="background:transparent;border:2px solid var(--text-primary)"></i>card past practice</span>'
               '<span>size = agent runs, width = board messages</span>')
    rows = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td class=n>{n}</td></tr>"
                   for (a, b), n in sorted(edges.items(), key=lambda e: -e[1]))
    nrows = "".join(f"<tr><td>{html.escape(n)}</td><td>{v['kind']}</td><td class=n>{v['runs']}</td>"
                    f"<td>{'yes' if v.get('passed') else ''}</td></tr>" for n, v in sorted(nodes.items()))
    empty = "" if edges else "<p class=sub>No board messages between names yet: the lines appear as they talk.</p>"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Desk ensembles</title>
<meta http-equiv="refresh" content="300"><style>{CSS}</style></head><body>
<h1>Who talks to whom on the desk</h1>
<p class=sub>Board messages (board/messages.jsonl, broadcasts to "all" left out) and agent runs, as of {html.escape(at)}.
Built by scripts/ensembles_chart.py; <a href="status.html">status page</a>.</p>
<div class=legend>{legend}</div>{empty}
{svg(nodes, edges)}
<details open><summary>Table: messages per pair</summary>
<table><tr><th>between</th><th>and</th><th>messages</th></tr>{rows or '<tr><td colspan=3>none yet</td></tr>'}</table>
</details>
<details><summary>Table: nodes</summary>
<table><tr><th>name</th><th>kind</th><th>agent runs</th><th>card past practice</th></tr>{nrows}</table></details>
</body></html>
"""


def write(st, root=None, now=None):
    import datetime as dt, board, desk_agents, ensembles, services
    root = root or ROOT
    nodes, edges = graph(st, board.read_all(root), ensembles.all_ensembles(root),
                         [n for n in desk_agents.roster(root)] + sorted(desk_agents.LOCKED),
                         services.SERVICES, board.HUMAN, board.DESK)
    from zoneinfo import ZoneInfo
    at = (now or dt.datetime.now(dt.timezone.utc)).astimezone(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d %H:%M PT")
    p = os.path.join(root, OUT)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        f.write(page(nodes, edges, at))
    os.replace(p + ".tmp", p)
    return p


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(__file__))
    try:
        st = json.load(open(os.path.join(ROOT, "reports", "manager_state.json")))
    except (OSError, ValueError):
        st = {}
    print(write(st))
