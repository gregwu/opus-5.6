# Ensembles, step 2: plan (for approval, not built)

Step 1 (the board) is live. Step 2 adds the ensembles: standing teams with one question each, their own memory, a
budget and a stop rule, taking turns on the agent slots. Services (step 3), the coordinator (step 4) and the chart
(step 5) come later.

## 1. The three opening briefs (you approve, edit or replace each)

Each brief must: name a FORCED flow with a reason; be testable with data the desk HAS (checked below); not repeat a
rejected idea; and stop by itself when it isn't working.

### A. `index_adds`: S&P 500 additions
- **Flow:** index funds must hold a stock from its effective date, so they buy at or near the close before it.
  The literature says the price rises into inclusion and partly reverses after, and that the effect has shrunk as
  index investing grew. The ensemble must find and cite the papers itself; nothing here is a source.
- **Data on the desk:** `data/sp500_members.csv` (ticker, `added` = effective date) + `data/sp500_daily.csv`.
- **Limits, to state in every card:**
  - current members only: adds that were later deleted are missing (survivor bias);
  - no announcement dates, so the run-up between announcement and effective date can't be traded;
  - no deletions.
  So it tests the after-inclusion side only (e.g. hold or avoid new adds for N days after the effective date).
  A card that needs announcement dates or deletions says `needs new data: …` and stays blocked, telling you what
  to fetch.
- **Not tried before:** no index-change card exists.

### B. `letf_close`: leveraged-ETF rebalancing into the close (SOXL)
- **Flow:** a 3x ETF must buy after an up day and sell after a down day to reset its leverage, mostly in the last
  half hour. That can push the last 30 minutes the same way as the day so far. Known in the literature on
  leveraged-ETF rebalancing and on intraday momentum. The ensemble must cite what it reads.
- **Data on the desk:** `data/SOXL_30m_rth.csv` (13 bars a day, 2022-03 to 2026-12; practice stops at 2026-10-31).
- **Hard part, to measure first:** 0.2% round-trip costs against a 30-minute move. The idea only has a chance on
  big days, so the first note must show the last-bar move by size of the day's move so far, in both halves of the
  practice period.
- **Not tried before:** no closing-flow card. (`soxx200` was a daily trend rule.)

### C. `month_end`: month-end and turn-of-month flows (S&P 500)
- **Flow:** money arrives on schedule (payroll into retirement plans around the turn of the month), and balanced
  funds rebalance at month and quarter ends, selling what rose. Both are calendar-forced, not chosen.
- **Data on the desk:** `data/sp500_daily.csv` (the panel). It has no bond data, so the version "rebalance when
  stocks beat bonds this month" can't be built. It is `needs new data: a Treasury or bond-index daily series`.
- **Not tried before:** no calendar card.

### Not opening: ETH funding
Funding has been tried three times (`funding_reset_bounce`, `liquidation_bounce`, `trend50_funding`), all
REJECT. Another funding ensemble would mostly re-test the same hours and raise the luck bar. It can come back if
a brief finds a truly different event (one that isn't the reset, a liquidation candle or crowded longs).

## 2. What gets built

**Files**, one folder per ensemble, `ensembles/<name>/`:
- `brief.md`: frontmatter `name, owner (greg | coordinator), status (proposed | open | paused | closed), lead (an
  ideas agent from agents/), runs_per_day (1-4), total_runs (cap), stop_after_rejects (default 3)` + the brief
  text above. Plain code reads it; agents never write it.
- `memory.md`: what the ensemble has learned. Its lead may only APPEND (at most 15 lines a turn). At 20 KB the
  lead must submit `memory_summary.md`, which replaces it, and the old one goes to `ensembles/<name>/history/`.
  Memory is private to the ensemble: others learn only through the board. (METR saw one memory-borne rule spread
  to hundreds of ensembles.)
- `notes/<date>-<n>.md`: its measurements, one new note per turn.
- `state.json`: plain code only: turns, last turn, cards, trials used, best practice t, rejects in a row.

**A turn** = one run of the brief's lead agent, its task built by plain code from:
1. the brief;
2. its memory;
3. its board inbox (the board name is the ensemble's name, so other agents and you write to `index_adds`);
4. the desk's results on its own cards.

It may hand back: at most 2 cards, one note, memory lines and board messages. A new allowlist role, `ensemble`,
extends the ideas rules with those paths, all inside its own folder. The escalation flags scan everything,
memory included.

**Scheduler** (`desk_manager.py`): ensembles come before the free Analyst in `dispatch()`. A turn is due when the
ensemble is open, under `runs_per_day` and `total_runs`, AND something is new for it: a board message, a desk
result on one of its cards, or none of its cards still waiting in the pipeline. With nothing new it waits and
burns no run. A new `max_ensembles` (default 3) in `agents/manager.json` caps open ensembles. `max_ideas` and
`max_runs` keep their meaning.

**Stop rule** (plain code): after `stop_after_rejects` practice rejects in a row, or at `total_runs`, the ensemble
is paused. It posts a `close` message with its record and asks you, on the board, whether to close, reopen or
re-brief it. That question is a blocker until you answer.

**Trials per ensemble:** its row on the scoreboard shows cards, trials used, best and median practice t, and
rejects in a row. The luck bar still counts every trial from everyone.

**Your controls:** `python scripts/ensembles.py list | open <name> | pause <name> | close <name>`. Briefs start
as `proposed`. Nothing runs until you `open` it. Edit `brief.md` yourself any time.

**Status page:** an Ensembles table (status, lead, turns, cards, trials, best t, rejects in a row, last turn).

## 3. Tests
- Brief parsing and validation (bad status, unknown lead agent, budgets out of range).
- Due logic: nothing new → no turn; a new message or result → turn; budgets respected; paused or proposed → none.
- Allowlist `ensemble` role: own folder only, memory append-only and capped, summary replaces only at the cap,
  at most 2 cards and 1 note, a flag on suppression text in memory.
- Stop rule: 3 rejects in a row → paused + `close` message + a question to you.
- Dispatch order: ensembles before the free Analyst; `max_ensembles` respected.
- The full suite once at the end.

## 4. Rollout
1. Build it with the three briefs as `proposed`.
2. You read and edit the briefs, then open the ones you want.
3. I watch the first turns live, as now.
4. No change to `local_agent.sh` (no shell edits while runs are live).

## 5. Open questions for you
- Approve, edit or replace the three briefs (and is skipping ETH funding right?).
- Budget: `runs_per_day: 2` and `total_runs: 20` each to start? That's at most 6 runs a day for the three, out of 48.
- Should the free Analyst keep running beside the ensembles, or pause while they're open?
