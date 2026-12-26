# Agent ensembles for the desk (design; steps 1-5 built 2026-12-26, see Build order)

Modelled on METR's picture of 1,007 agent ensembles: long-lived teams that each own one piece of work, talk to each
other on a shared message board, and talk to the humans who own them. This adapts that shape to the desk: local
model, paper only, one goal (find an edge), and plain code holding the rules.

## What changes from today

| Today | With ensembles |
|---|---|
| Agents are one-shot runs: a fresh sandbox, a task, gone | An **ensemble** is a standing team with a mission, a memory and a workspace that last across runs |
| Agents only see files the manager hands them | Ensembles read and post on a shared **board** (grey lines in METR's picture) |
| You see the pipeline afterwards | You **talk to ensembles** on the board, and they can ask you questions (green lines) |
| The Director edits one agent file a day | The Director becomes the **coordinator ensemble**: it opens, funds, merges and closes ensembles |
| Coder and Skeptic are pipeline steps | They become **shared service ensembles** that others send requests to (METR's red "shared" circles) |

## Parts

### 1. Ensemble = mission + members + memory
`ensembles/<name>/`
- `brief.md`: the mission, written by you or the coordinator. One question to answer, e.g. "Is there an index
  rebalance effect in S&P 500 adds/deletes after costs?" It also names the owner (you, or `coordinator`), a
  budget (runs per day, total runs) and a stop rule ("close after 3 rejected cards in a row").
- `members`: which agents from `agents/` work in it (lead + workers), e.g. `lead: analyst, workers: [coder]`.
  A member's **kind** still fixes what it may write. An ensemble adds no new powers.
- `memory.md`: what the ensemble has learned. Lines are only ever added (the allowlist checks that the old text is
  untouched), and the file is capped at 20 KB (when full, the lead writes a summary that replaces it, kept in history).
- `work/`: its notes and drafts. They come back only through the allowlist, as today.
- `state.json`: plain code only: stage (open / waiting / closed), runs used, cards made, best practice t, last turn.

### 2. The board
`board/messages.jsonl`. Append-only, one message per line:
```json
{"id": 812, "at": "2026-12-27T03:10Z", "from": "rebalance", "to": ["coder"], "topic": "request",
 "re": 790, "body": "Please code ideas/sp500_add_drift.md", "refs": ["ideas/sp500_add_drift.md"]}
```
- Each turn, an ensemble gets a copy of the messages addressed to it, the topics it follows, and the last N on `all`.
- It posts by writing `work/outbox.jsonl`. The allowlist adds a "board" rule: at most 10 messages per turn,
  2 KB each, `from` forced to the ensemble's own name, and `refs` must be desk paths.
- **Messages are data, not orders.** They can't grant powers, change a kind, or reach the scorer, the luck bar or
  `risk/`. A message asking for any of that is dropped and logged (the TRUST rule: no ensemble obeys another blindly).
- Topics: `request` (asks a service), `result` (a score, a review), `finding` (something measured, with the command),
  `question` (needs a human), `idea` (a card was filed), `close` (an ensemble stops, with why).
- Plain code posts the facts: every practice score, exam result and blocker goes to the board as a `result` from
  `desk`. Ensembles never have to trust another ensemble's claim about a number.

### 3. You on the board
- `scripts/board.py post --to rebalance "Try the deletions side too"`: posts as `greg` (or your name).
- `scripts/board.py read [--ensemble X]`: shows the threads.
- A `question` to a human shows up as a blocker on the status page and in `reports/manager.md`, so you see it.
- You can also open and close ensembles, or change a brief, by hand. The coordinator can't override a brief you own.

### 4. Shared service ensembles
- **Coder**: takes `request` messages ("code card X"), answers with a `result` (the file it added, or why it
  couldn't). One queue, fair across the requesting ensembles.
- **Skeptic**: still the locked `.claude` role. It reviews practice passes and posts its verdict. Ensembles can ask
  it for an early review of a card's logic before any scoring.
- **Study** (plain code): the rejection study, run on request or after every 10 verdicts. It posts its findings.
- **Data librarian** (plain code): answers "which desk file has X?" from `data/FILES.txt`, so ensembles stop
  inventing data names (a common reason cards get blocked today).

### 5. Coordinator ensemble (today's Director, grown up)
Every day, or when an ensemble closes, it reads the scoreboard, the board digest and the study, then may:
- open an ensemble (brief + members + budget) for a gap in what is being tried,
- close or merge ensembles that keep producing nothing, or that trade the same events (the study measures overlap),
- move budget between ensembles,
- edit `agents/*.md` and `agents/manager.json`, as now.

It can't touch the briefs you own, the locked roles, the scorer or the budget ceiling in plain code.

### 6. Scheduler (plain code, `desk_manager.py`)
- **Slots:** `max_runs` model runs at once (vLLM allows 2 here; METR's scale needs far more model capacity).
- **Turns:** one turn = one agent run for one ensemble = its brief + memory + new board messages + the task. Turns
  are picked by weighted fair share: service requests first, then ensembles with unread `result`s, then the rest,
  by budget left. An ensemble with nothing new waits; it doesn't burn a run.
- **`max_ideas`** becomes the cap on open ensembles.
- **Budget:** the daily run cap stays in plain code. Each ensemble also has its own cap, set in its brief.

### 7. Picture
`reports/ensembles.html` on the status page, drawn like METR's chart:
- one circle per ensemble, sized by runs and coloured by owner (you / coordinator / shared service);
- grey edges for board messages between ensembles, thicker with more messages;
- green edges for messages to and from you;
- a red ring on an ensemble with a practice pass, gold on a CANDIDATE.

It is built from `board/messages.jsonl` and `state.json`, with d3 or plain SVG.

## Rules that don't change
- The scorer, the luck bar, the no-peek check, the one exam per rule and `risk/` stay plain code. No ensemble,
  message or coordinator decision can reach them.
- Every scoring is a trial in `reports/trials.csv`. **More ensembles means more trials and a higher luck bar.** This
  is the main cost of scale: a hundred ensembles mining the same practice data would find "edges" by chance. So:
  - ensembles that trade the same events are merged, not run side by side;
  - the luck bar counts ALL trials, from every ensemble;
  - the exam stays one run, for the exact file the Skeptic saw.
- Agents never see data on or after 2026-11-01. No network from sandboxes except the Firecrawl web tools. No `.env`.

## Honest limits
- METR ran 1,007 ensembles on frontier models. This desk has one local 35B model that serves 2 requests at once and
  48 runs a day, so think 3 to 6 open ensembles, not hundreds. The design is the same either way; the numbers scale
  with model capacity.
- A local model is a weaker lead. Briefs and memory have to be short and concrete, and plain code has to post every
  number, so nothing rests on a model's claim.
- More agents don't create an edge by themselves. They make it cheaper to try different mechanisms, and that only
  helps if the tries are truly different.

## Build order (each step tested and usable alone)
1. **Board + human channel:** `board/messages.jsonl`, `scripts/board.py`, the allowlist board rule, plain-code
   `result` posts, `question` → blocker. (Today's agents already gain from reading the board.)
2. **Ensembles:** `ensembles/<name>/`, turns in the scheduler, `max_ideas` → open ensembles, memory with its cap.
   Start with 3: an S&P 500 index-flow ensemble, an ETH funding ensemble, a SOXL leveraged-ETF rebalance ensemble.
3. **Services:** Coder and Skeptic take board requests; the data librarian.
4. **Coordinator:** the Director opens, merges and closes ensembles and moves budget.
5. **Picture:** the METR-style chart on the status page.

As built (2026-12-26):
1. `scripts/board.py`, `scripts/transcripts.py` (the Skeptic proof check), escalation flags in `apply_allowlist.py`.
2. `scripts/ensembles.py`, `ensembles/{index_adds,letf_close,month_end}` (the human's briefs; month-end flows took the
   place of the ETH funding one), `max_ensembles` in `agents/manager.json`; plan in `docs/ensembles_step2.md`.
3. `scripts/services.py`: requests to `coder` (front of the code queue) and `skeptic` (an early review, allowlist role
   `review`: board messages only, no verdict); the `librarian` answers from the files in plain code; fair queue by
   source (least served first).
4. The Director as coordinator: `ensembles/<name>/brief.md` with `owner: coordinator` as its ONE change; never the
   human's briefs; opens one only under `max_ensembles` (else `proposed`); a stop-rule pause only the human lifts.
   Merging ensembles and moving budget between them are not built (it can close one and open another).
5. `scripts/ensembles_chart.py` → `reports/ensembles.html` (plain SVG, no CDN), rebuilt with each manager report,
   linked from the status page's Ensembles section.
