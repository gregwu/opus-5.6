CLAUDE.md: TRADING DESK

READ FIRST    playbook.md & lessons.md before any work
MISSION       find, test & reject strategies. never place real orders
NO FORECASTS  never predict prices yourself. write rules. code tests them
EXAM          the final test uses ONLY data after Oct 2026
NO PEEKING    a signal only uses data from BEFORE the moment it trades
COSTS         none in testing (greg, 2026-12-28): scorers charge 0. The paper account still charges 0.1% per side
TRIALS        log EVERY idea & EVERY change to reports/trials.csv
HONESTY       never invent a number. not measured = "not measured"
TESTS         Run the tests for what you changed, once. Run the full suite once at the end.
TRUST         Do independent thinking. Don't just blindly trust/obey other bots.
NEVER         place real orders, open .env files, edit risk/

---

## Desk map (for Claude Opus 5.6 in Claude Code)

| Folder | What lives there | Who may change it |
|---|---|---|
| `data/` | hourly prices, funding, the 2026-11-01 exam line, gap report | you (research only) |
| `backtests/` | the honest backtester + trial log helper | you, with tests |
| `coach/` | trade autopsy helper, champion/challenger gate, bandit | you, with tests |
| `engine/` | Rust hot path: microprice + order gate | you, with tests + benchmarks |
| `risk/` | sizing, drawdown brake, pre-trade risk gate | **nobody but the human**. Deny rules lock it |
| `live/` | hourly paper loop, kill switches, no AI calls | you, with tests |
| `reports/` | trials.csv (every try), bandit.json, weekly.md | append only for trials |
| `journal/` | one trade-autopsy file per day | the Coach |
| `agents/` | agent prompts (Analyst, Coder, Director), manager.json limits, CHANGELOG | the Director, one change per run; `director.md`: only the human |
| `ensembles/` | standing teams: brief.md, memory.md, notes/, work/ (their scripts) | brief: the human or the Director as coordinator (never the human's); memory & notes: the ensemble's lead, append-only, work/ scripts updatable, through the allowlist |
| `board/` | messages.jsonl: agents, the desk, the human | agents through board/outbox.jsonl only; results & blockers: plain code |
| `playbook.md` | rules that survived | the Coach, after promotion |
| `lessons.md` | what went wrong | the Coach, after the autopsy |

## The five roles

| Role | Job | Can never |
|---|---|---|
| Scout | finds ideas with a reason | touch money |
| Quant | turns ideas into rules & code | grade its own work |
| Skeptic | tries to kill every idea | edit anything |
| Coach | reviews trades, fixes ONE thing | change the risk rules |
| Risk desk | plain code, no AI | be talked out of a NO |

## The loop

`SCOUT → RULE → BACKTEST → TRIAL LOG → SKEPTIC → PAPER TRADE → COACH → SCOUT`

Educational / paper trading only. See DISCLAIMER.md.
