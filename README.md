<div align="center">

<a href="https://github.com/maxdeg0/opus-5.6">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <img alt="Opus Quant: turn Claude Opus 5.6 into a 24/7 autonomous trader that learns. By @MAXdeg0" src="assets/banner-light.png" width="100%">
  </picture>
</a>

<br/>

[![Claude Code](https://img.shields.io/badge/Claude_Code-Opus_5.6-D97757?style=flat-square)](https://github.com/maxdeg0/opus-5.6)
[![Stars](https://img.shields.io/github/stars/maxdeg0/opus-5.6?style=flat-square&logo=github&color=D97757)](https://github.com/maxdeg0/opus-5.6/stargazers)
[![Agents](https://img.shields.io/badge/desk_agents-4_%2B_risk_desk-D97757?style=flat-square)](.claude/agents)
[![Tests](https://img.shields.io/badge/tests-python_%2B_rust-D97757?style=flat-square&logo=python&logoColor=white)](tests)
[![Mode](https://img.shields.io/badge/mode-paper_trading_only-0F172A?style=flat-square)](DISCLAIMER.md)
[![License](https://img.shields.io/badge/license-MIT-0F172A?style=flat-square)](LICENSE)

[![Follow @MAXdeg0](https://img.shields.io/badge/Follow-@MAXdeg0-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/intent/follow?screen_name=MAXdeg0)
[![MAXI YouTube](https://img.shields.io/badge/MAXI-YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://www.youtube.com/@Maxdeg0_12)
[![Telegram](https://img.shields.io/badge/Telegram-max__lab__1-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/max_lab_1)

**[🚀 Quick start](#-quick-start)** &nbsp;·&nbsp;
**[🧠 Setup](opus/getting-started.md)** &nbsp;·&nbsp;
**[🔁 Research loop](#-the-self-improving-research-loop)** &nbsp;·&nbsp;
**[⚡ Rust engine](engine/README.md)** &nbsp;·&nbsp;
**[🧱 Risk wall](risk/README.md)** &nbsp;·&nbsp;
**[🧾 Master prompt](opus/master-prompt.md)**

<sub>⭐ If this helps you, star the repo so others can find it, and follow <a href="https://x.com/MAXdeg0">@MAXdeg0</a> for a new free resource almost every day.</sub>

</div>

---

## ⚡ What is this?

A free, open-source, **runnable trading desk** for **Claude Opus 5.6** in Claude Code: a self-improving team of research agents that discovers strategy ideas, kills the ones that can't beat luck, learns from every paper trade, and leaves execution and risk to plain code behind a wall no AI can cross.

- 🧠 **Desk rules and a hard wall**: [`CLAUDE.md`](CLAUDE.md) plus deny rules in [`.claude/settings.json`](.claude/settings.json) that stop any agent from reading secrets or editing `risk/`
- 👥 **Four agents + a risk desk**: [Scout, Quant, Skeptic, Coach](.claude/agents), each with one job and one thing it can never do
- 🔁 **Strategy discovery loop** with an append-only [trial log](backtests/trials.py), an honest [backtester](backtests/run.py) and a [luck bar](#-the-whole-system-in-7-lines-of-math) that rises with every idea tried
- 🧑‍🏫 **Self-improvement with statistics**: nightly [trade autopsy](coach/autopsy.py), a champion vs challenger [promotion gate](coach/promote.py), and a [bandit](coach/next_focus.py) that learns which area is worth improving
- ⚡ **Low-latency Rust engine**: [microprice + order gate](engine/) with tests and a latency benchmark
- 🧱 **Risk wall in Rust and Python**: 0.5% sizing, drawdown brake, stale-data and spread checks, four [kill switches](risk/README.md)
- 📄 **24/7 paper loop** ([live/run.py](live/run.py)) with no AI calls, plus a [schedule](opus/schedule.md) for the nightly and Sunday research jobs
- 🤖 **An agent team on a local model**: a [desk manager](scripts/desk_manager.py) service runs the Analyst, Coder, Skeptic and standing [ensembles](docs/ensembles.md) on vLLM, two at a time, each in an offline sandbox; an [allowlist](scripts/apply_allowlist.py) decides what comes back
- 📈 **Minute-bar research**: 1-minute bars with pre-market, [helpers](backtests/minute_tools.py) that keep the future out, and card sweeps where every variant counts as one more trial
- 🖥️ **Live status**: a status page and a [system-flow chart](opus/system-flow.html) that light up whatever is running now, with every time shown in Pacific time

> [!NOTE]
> **Built for the article** [*How to Turn Claude Opus 5.6 Into a 24/7 Autonomous Trader*](https://x.com/RohOnChain/status/2135396213910581658) by [@RohOnChain](https://x.com/RohOnChain) (Dec 22, 2026). Its idea: a team of agents on Claude Opus 5.6 researches every night, a referee that isn't the player decides when the work is done, math counts every try, and plain code trades behind a risk wall. This repo is the free, runnable companion. It is an independent community project, not affiliated with the author or Anthropic.

> [!WARNING]
> **Paper trading and education only. Not financial advice.** No live keys, no exchange client, no real orders. The bundled demo data is simulated. See [DISCLAIMER.md](DISCLAIMER.md).

### Step-by-step mapping to the article

| Part / step in Roan's article | Where it lives here |
|---|---|
| **Part 1**: four desk rules (no forecasts, exam on unseen data, no live keys, Claude thinks / code trades) | [CLAUDE.md](CLAUDE.md) · [opus/getting-started.md](opus/getting-started.md#four-rules-the-desk-runs-on) |
| **Part 2**: trend vs snap-back, the four tolls, impact square-root law, Sharpe and losing years | [opus/markets-and-math.md](opus/markets-and-math.md) |
| **Part 3, Step 2**: install Claude Code, `/model` → Claude Opus 5.6 | [opus/getting-started.md](opus/getting-started.md) |
| **Part 3, Step 3**: effort by job (medium / high / xhigh / max / ultracode) | [opus/getting-started.md](opus/getting-started.md) |
| **Part 3, Step 4**: six habits that unlock Opus 5.6 | [opus/getting-started.md](opus/getting-started.md) |
| **Part 3, Step 5**: desk rules in `CLAUDE.md`, memory in `playbook.md` & `lessons.md` | [CLAUDE.md](CLAUDE.md) · [playbook.md](playbook.md) · [lessons.md](lessons.md) |
| **Part 3, Step 6**: the wall, `.claude/settings.json` deny rules | [.claude/settings.json](.claude/settings.json) |
| **Part 4**: the team (Scout, Quant, Skeptic, Coach, Risk desk) and the loop | [.claude/agents/](.claude/agents) |
| **Part 4, Step 1**: data pipe, missing bars, the 2026-11-01 exam line | [data/check_gaps.py](data/check_gaps.py) · [scripts/fetch_data.py](scripts/fetch_data.py) · [data/make_demo_data.py](data/make_demo_data.py) |
| **Part 4, Step 2**: the Scout's night shift | [.claude/agents/scout.md](.claude/agents/scout.md) · [/scout-night-shift](.claude/commands/scout-night-shift.md) |
| **Part 4, Step 3**: backtest every rule (next bar, 0.1% costs, exam split, t-stat) | [backtests/run.py](backtests/run.py) |
| **Part 4, Step 4**: the multiple-testing trap, `luck_bar` | [backtests/run.py](backtests/run.py) · [opus/markets-and-math.md](opus/markets-and-math.md) |
| **Part 4, Step 5**: hire the Skeptic | [.claude/agents/skeptic.md](.claude/agents/skeptic.md) |
| **Part 4, Step 6**: the Coach's nightly trade autopsy | [.claude/agents/coach.md](.claude/agents/coach.md) · [coach/autopsy.py](coach/autopsy.py) · [journal template](templates/journal-entry.md) |
| **Part 4, Step 7**: every Sunday fix ONE thing, champion vs challenger | [coach/promote.py](coach/promote.py) |
| **Part 4, Step 8**: let math pick what to fix (bandit) | [coach/next_focus.py](coach/next_focus.py) |
| **Part 4, Step 9**: lessons become skills | [.claude/skills/funding-filter/SKILL.md](.claude/skills/funding-filter/SKILL.md) |
| **Part 4, Step 10**: weekly review with one `/goal` command | [.claude/commands/weekly-review.md](.claude/commands/weekly-review.md) · [scripts/weekly_review.py](scripts/weekly_review.py) |
| **Part 5**: Rust engine, microprice, spread + throttle gate, the grind prompt | [engine/](engine/README.md) · [/engine-grind](.claude/commands/engine-grind.md) |
| **Part 6, Steps 1–3**: sizing, drawdown brake, risk gate | [risk/](risk/README.md) |
| **Part 6, Step 4**: put it on a clock | [opus/schedule.md](opus/schedule.md) · [live/run.py](live/run.py) |
| **Part 6, Step 5**: climb, don't jump (5 rungs) | [opus/go-live.md](opus/go-live.md) |
| **Part 6, Step 6**: kill switches | [risk/gate.py](risk/gate.py) |
| **The Master Prompt** | [opus/master-prompt.md](opus/master-prompt.md) |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph NIGHT["🌙 Night: the team thinks (Claude Opus 5.6)"]
        S[Scout<br/>ideas with a reason] --> Q[Quant<br/>one rule + code]
        Q --> B[Backtest<br/>next bar · 0.1% costs<br/>exam after 2026-11-01]
        B --> T[(Trial log<br/>reports/trials.csv)]
        T --> K{Skeptic<br/>tries to kill it}
        K -- REJECTED --> L[(lessons.md)]
        K -- ACCEPTED --> P[(playbook.md)]
    end
    subgraph DAY["☀️ All day: code trades (no AI calls)"]
        P --> LL[Hourly paper loop<br/>live/run.py]
        LL --> RG{Risk gate<br/>risk/ · locked}
        RG -- NO --> X[No trade]
        RG -- size --> PA[Paper account<br/>trade log]
    end
    subgraph WEEK["📅 Sunday: the desk learns"]
        PA --> C[Coach<br/>trade autopsy]
        C --> L
        L --> BD[Bandit<br/>next_focus.py]
        BD --> CH[ONE challenger]
        CH --> G{Promotion gate<br/>luck bar · gain t>2 · drawdown}
        G -- PROMOTED --> P
        G -- REJECTED --> BD
        SK[Skills<br/>.claude/skills] -. lesson won 3x .-> S
    end
    subgraph TEAM["🤖 Around the clock: the agent team (local LLM, run by the desk manager)"]
        DIR[Director 🔒<br/>one change per run] -. agents · limits · briefs .-> EN[Ensembles + Analyst<br/>one question each, with memory]
        EN -- idea cards --> CO[Coder<br/>card → rule code]
        EN <--> BO[(Board<br/>board/messages.jsonl)]
        BO <--> SV[Services<br/>coder · skeptic · librarian]
        BO -- questions = blockers --> HU([You])
    end
    CO --> B
    W[Deny rules<br/>.claude/settings.json] -. locks .-> RG
```

<a href="https://mermaid.live/view#pako:eNp1VQtvIjcQ_isjpEpETXidLu1F10g8ViQNAQK019NuVHnXBly89taPEIry3ztrh7Ag3UqsbO_MeOb7vhn2tUxRVruB2lKobbYm2sJolkjAx7h0pUmxhvH98G4RJ7XE0V8_Zfhetr_AmK_W9gbsmoFlJMcFlxsD9b4gjjKYFM7A58b1RVJ7DuHKZx7PM-Xs11Q3bzllxMCW2zUQ0LhW8hmurm7hKX5yRAYjJRloJxj8DGWilVBP3rYX90i2scwEc8leLaREQ-JarfQXaDXaP6GjscZ_Zq-YKFlapqHT6lxftdtXrXYlZs_HXMT1heZEgFAr76ZZobQ1TVuemkZmXi4qTgvv9LCfb1hheeY90JIZsAo2XAjg9u1o_oDmMIt-j_qLaOBdR3FdMIPlm0ZOq5G9abffj6YH02lcLwTZpUptKrZM0jPGBt3vnq_OdauVuCVrLaGLiVCyu_E4gtWEYoZ1qaB7DxkRwpwyNQ2pjeI75bTYQUEKRE0oVfgCBX9hTe1ko9hVnEYj7zUb7mfcbGBFLAsA4q554ESobMNoBZHZsKxzPPG-f8VjFbJ7Prcw_D8WUOjGU58OyVBN70rxPiVlPwTlWxQ9HFRM8Z1ln2HupAellDECsgHBiJbmFIquv7Uf9xXJ1pXLiLOqMFUA-gG1CiJBpQOUqaT8KNK_lypz5hS9XuC4fxdPxhFgLwrB5Irpavw7bzLcT7XKleVKHkEWLttUtb8iXIK97Rz2VJMtVVtZQd7DOp1NHicfAjv7eCLU3qDSyQ_xvBR3aKxG5ru-afwRtnEDgqRhi79Pr9BA9_mPiFlE3ccDMQzftH0NXY3MUs9LViomUERWTNowb-p4ij06Gj1e4oSQkO6OJOZEoqU-VfTgfhYPuGaZVSVG7yKg7c7HoEHIEW8olYURfRX-QvMhXZ7z4y7FJl8aX1o0jiNpWJ5i1TiqupKInTlOsH8dDqiSLIYCugwzL2e50lX6o3EJeDkVsR81NUEME1QdZdqHKo_x8k77SycMxbORiBG-ep4mcb2n0Nh7peWqmSMdWIxp_IOsiOqU6U2C1_zPeM70C89Y4LQM_iEmE4bbEYhUE5yG8jQO5n8o1cBvkPpW16GSuz_q8Xflni_OVNAPfd8Lu2_xgMmdr-5MWcxaLlch_yAwDB7Qnw1rl1DLmc4Jp-V_2T6poRZyluAmqVG2JE7YpPZWmpVNO9_JDD9Z7RieuIJiDw04QTXm78dv_wP48ybA" target="_blank" rel="noopener">Open this diagram in a new tab ↗</a> · <a href="opus/system-flow.html" target="_blank" rel="noopener">interactive system flow</a> (open the file in a browser; on the desk it is served at <code>/rustish/desk/flow</code> and lights up what is running)

**The loop:** `SCOUT → RULE → BACKTEST → TRIAL LOG → SKEPTIC → PAPER TRADE → COACH → SCOUT`

**Around it:** `DIRECTOR → ENSEMBLES / ANALYST → IDEA CARDS → CODER → BACKTEST`, all talking on the board, two agent runs at once. A Skeptic verdict counts only if its transcript shows it ran the scorer; a question to you is a blocker until you answer. Design: [docs/ensembles.md](docs/ensembles.md); live picture: [opus/system-flow.html](opus/system-flow.html); how it runs day to day: [The agent team](#-the-agent-team-desk-manager).

| Role | Job | Can never |
|---|---|---|
| Scout | finds ideas with a reason | touch money |
| Quant | turns ideas into rules & code | grade its own work |
| Skeptic | tries to kill every idea | edit anything |
| Coach | reviews trades, fixes ONE thing | change the risk rules |
| Risk desk | plain code, no AI | be talked out of a NO |
| Analyst | measures the data, writes notes & cards; leads the ensembles | score its own cards |
| Coder | turns a card into rule code (copies can race) | score anything |
| Director | changes ONE agent, limit or ensemble brief per run | edit its own file, the Skeptic or your briefs |
| Monitor | reads each ensemble turn and failed code try, posts corrections | edit anything but its board messages |

---

## 🚀 Quick start

```bash
git clone https://github.com/maxdeg0/opus-5.6.git trading-desk
cd trading-desk
./scripts/setup.sh            # venv + pandas/numpy/scipy + simulated demo data

# 1. A tester that can say NO: random prices
python3 backtests/run.py data/demo_ETHUSDT_1h_random.csv 1 2026-11-01
# PRACTICE (before cutoff): trades=1391 t=-3.53 bar=3.00 -> REJECT
# EXAM (after cutoff):      trades=196  t=-1.37 bar=3.00 -> REJECT

# 2. A tester that can say YES: a planted trend
python3 backtests/run.py data/demo_ETHUSDT_1h_trend.csv 1 2026-11-01
# PRACTICE (before cutoff): trades=854 t=7.54 bar=3.00 -> PASS
# EXAM (after cutoff):      trades=114 t=4.64 bar=3.00 -> PASS

# 3. Sunday: champion vs challenger "step aside when funding is extreme"
python3 coach/promote.py data/demo_ETHUSDT_1h.csv --challenger trend50_funding --trials 3
# RESULT: PROMOTED   (challenger t=3.97, bar 3.00)
python3 coach/promote.py data/demo_ETHUSDT_1h.csv --challenger trend50_funding --trials 10000
# RESULT: PROMOTED   (bar 3.86: still under t=3.97)
python3 coach/promote.py data/demo_ETHUSDT_1h.csv --challenger trend50_funding --trials 30000
# RESULT: REJECTED   (the bar rose to 4.12: too many tries)

# 4. The whole Sunday review, and the test suite
python3 scripts/weekly_review.py
python3 -m unittest discover -s tests -v
(cd engine && cargo test) && (cd risk && cargo test)
```

<sub>Outputs above were produced on the simulated demo data bundled in this repo. Real data: `python3 scripts/fetch_data.py --symbol ETHUSDT --interval 1h`.</sub>

Then open the folder in Claude Code, `/model` → **Claude Opus 5.6**, and use the [Master Prompt](opus/master-prompt.md).

No Claude for a role? Run it on a local model served by vLLM: [opus/local-llm.md](opus/local-llm.md) (`scripts/local_agent.sh quant "<task>"`, sandboxed, nothing copied back).

---

## 🔁 The self-improving research loop

1. **Data pipe.** Years of hourly prices, every missing bar printed, one line marked: **November 1, 2026**. Before it is practice, after it is the exam.
2. **Scout.** Five ideas as testable rules: trend or snap-back, *who is forced to trade*, and what data tests it.
3. **Backtest.** Next-bar execution, 0.1% per side, t-stat vs `max(3, luck_bar(trials))`, at least 100 trades.
4. **Trial log.** Every idea and every change is counted, forever.
5. **Skeptic.** Read-only reviewer: re-runs from raw data, rejects peeking, missing costs, early exams, tuning on exam data.
6. **Coach, nightly.** Trade autopsy → `journal/[date].md` with numbers and ONE lesson.
7. **Coach, Sunday.** ONE challenger vs the champion. Promoted only if it wins all three:
   1. its t-stat clears the luck bar, counting EVERY change ever tried
   2. it beats the champion hour by hour on exam data, with t > 2
   3. its worst losing stretch is no more than 1.2x the champion's
8. **Bandit.** Thompson sampling picks the area to improve: new ideas, entries, exits or costs.
9. **Skills.** A lesson that wins 3 times becomes `.claude/skills/[name]/SKILL.md`.
10. **Weekly review.** One `/goal` command, on a copy of the project.

## 🤖 The agent team (desk manager)

The desk manager (`scripts/desk_manager.py`, a systemd user service) keeps the desk busy without cron. It moves each idea card through the same gates as the night loop, and runs the agents on a local model (vLLM, see [opus/local-llm.md](opus/local-llm.md)).

**How a card moves:** `idea card → Coder writes backtests/agent_rules/<name>.py → practice score → Skeptic → ONE exam run → CANDIDATE`

- **The Coder** gets 2 tries per card. Two failed tries park the card as `quant_failed`, a blocker for you. A run stopped on purpose (a restart, a kill) doesn't count as a try.
- **Scoring** is plain code, in an offline Docker sandbox: `scripts/score_rule.py`. It passes a rule only if t > max(3, luck bar), daily t > 2, at least 100 trades, and no peeking, after 0.1% per side.
- **Every score** goes to `reports/trials.csv`, so the luck bar rises with every try.

### Minute-bar cards

- **Data:** `data/minute_sip/<TICKER>_1m.csv` holds practice bars, 20 tickers with pre-market from 04:00 ET, timestamps as UTC bar starts. Its exam twin is `data/minute/`, from 2026-11-01. Neither is in git: both are built from a local minute-bar cache.
- **A rule** returns one position per 1m bar, decided at that bar's close and filled at the next bar's open.
- **Helpers:** [backtests/minute_tools.py](backtests/minute_tools.py) has `bars(d, 5)` for complete 5m bars, plus 1h and 4h bars, `daily(d)`, `to_minutes`, `pt_minutes`, `et_minutes` and `pt_date`. Each bar is usable only from the minute it is complete.
- **The Coder's task** includes a working minute rule to start from: indicators on 5m bars, an entry window, one trade a day, exits, then back to 1m positions. The agent replaces only the entry and exit logic.
- **Sweeps:** a card's `Variants` field lists a fixed sweep. Each variant is its own `RULES` key, `<name>__<label>`, up to 12 keys, scored as its own trial. The allowlist refuses a misspelled key, because it would never be scored, and more variants than the card lists.

```bash
# score a rule file on the minute panel by hand: practice, with its variants; <trials> = trials logged so far
python3 scripts/score_rule.py backtests/agent_rules/<name>.py <name> data/minute_sip practice <trials> --variants
```

### Ensembles: standing teams on one question

Each ensemble lives in `ensembles/<name>/`:

| File | What it is | Who writes it |
|---|---|---|
| `brief.md` | the question and limits | you, or the Director as coordinator |
| `memory.md` | lessons with numbers, carried between turns | its lead, append only |
| `notes/` | one note per turn, with the measurements | its lead |
| `work/` | analysis scripts it reruns and extends (up to 20, 100 KB each; data files are not kept) | its lead |

A brief can make the lead do one step per turn, as `premarket_movers` does. Limits sit in the brief's header:

- `runs_per_day`: 1–48, or `none` (no cap; only the human may set it);
- `total_runs`: 1–100, or `none`;
- `stop_after_rejects`: 1–10.

### Resource watch: the black box

[scripts/resource_watch.py](scripts/resource_watch.py) runs as its own service ([scripts/resource-watch.service](scripts/resource-watch.service)). Every 10 s it writes one line to `logs/resources/<date>.jsonl` and forces it to disk, so the record survives a freeze. Each line holds free memory, swap, pressure stalls, load, GPU temperature, power and use, the hottest thermal zone, the biggest processes and the running containers.

- **Hold:** under 12 GB memory free, under 50 GB disk free, during memory stalls, or at 95 °C, it writes `logs/RESOURCE_HOLD`. The desk then starts no agent and no scoring, and you get a board note. The hold clears by itself after a minute with more than 20 GB free and every sensor under 88 °C, so a sensor hovering at 95 °C does not flap the hold on and off.
- **OOM first:** memory is what it watches most closely. Under 24 GB free it samples every 2 s instead of every 10 s. It fits the trend of the last minute and holds early when free memory would fall under 12 GB within a minute. Every kernel OOM kill is posted to you with the kernel's own lines.
- **Stop:** under 6 GB free, or under 24 GB and falling fast enough to reach 6 GB within 30 s, it stops the desk's work: its agent runs (not counted as code tries) and its containers (the `desk-sandbox` image: agent sandboxes, engine and scoring runs), biggest first. It never touches vLLM or rustish.
- **After a reboot:** it posts what the last samples before the gap showed.

### Turn checks and the Monitor

After every ensemble turn and every code try that wrote no rule file, the desk checks the work in two passes.

1. **Plain code first** ([scripts/turn_checks.py](scripts/turn_checks.py)). It posts facts on the board at once:
   - a turn that saved no note, quoting the last numbers its commands printed;
   - the same refusal turn after turn, which becomes a question to you on the 3rd turn;
   - rates like `~12%` with no count;
   - figures in the note that no command printed this turn: made up (in no earlier note or memory), or copied from an older note and shown as new;
   - a "holds in both halves" claim where one half's rate is not above that half's base;
   - more than one step marked done when the brief says one step per turn;
   - a misspelled card name in a code try's transcript, or a reply past the output cap.
2. **Then the Monitor** ([.claude/agents/monitor.md](.claude/agents/monitor.md)) reads the work. It looks for numbers nobody printed, tests run only on known winners, returns no buyer gets, peeking, and many cuts. It posts:
   - corrections to the agent;
   - prompt or limit changes to the Director;
   - code or brief changes to you.

   It edits nothing else. It runs one at a time, at most 24 times a day, with up to 5 reviews waiting. An ensemble waits for its review before it takes its next turn.

```bash
python3 scripts/ensembles.py list                     # status, turns, rejects in a row
python3 scripts/ensembles.py open|pause|close <name>
python3 scripts/ensembles.py reset-day <name>         # free today's turns; the total still counts them
python3 scripts/board.py post --to <name> "..."       # a note the ensemble reads on its next turn
python3 scripts/board.py reply <id> "..."             # answer a question (a blocker until you do)
```

### Limits

| Limit | Value | Where |
|---|---|---|
| Agent runs at once | 2 | `agents/manager.json` (`max_runs`) |
| Agent runs per day (UTC) | no cap (`None`): the slots and the resource watch set the pace | `MAX_AGENT_RUNS` in `scripts/desk_manager.py` |
| Idle Scout runs per day (on any free slot, one at a time) | no cap | `IDLE_SCOUTS_PER_DAY` in `scripts/desk_manager.py` |
| Monitor reviews per day | no cap | `MONITOR_PER_DAY` in `scripts/desk_manager.py` |
| One agent run | 60 min | `AGENT_TIMEOUT` |
| Code tries per card | 2 | `MAX_QUANT_TRIES` |
| Model context | 131,072 tokens | vLLM `--max-model-len` |
| Output per agent reply | 32,000 tokens | `MAX_TOKENS` on the desk-manager service (read by `scripts/local_agent.sh`) |

### Watching it

- **`reports/status.html`:** health, blockers, Running now (refreshed every minute), ensembles, the board, and every rule with its latest score. Sweep variants show under their card.
- **`reports/manager.md`:** the pipeline and recent events.
- **[opus/system-flow.html](opus/system-flow.html):** the whole desk as boxes. Served next to the status page, it lights up the boxes that are working right now.

All pages show Pacific time (PT). Logs, state, the board and data keep UTC.

## 🧮 The whole system in 7 lines of math

```
SIZE        position = (account × 0.5%) ÷ (entry − stop)
LUCK TEST   t-stat = average return ÷ bumpiness × √(number of bars)
LUCK BAR    the t-stat the luckiest of N worthless ideas would get
PROMOTE     t > luck bar AND gain over champion t > 2
            AND worst drawdown ≤ 1.2 × champion's
NEXT FOCUS  each area's win rate ~ Beta(1 + wins, 1 + losses). fix the highest draw
BRAKE       size × 1, ½, ¼ or 0 as drawdown passes 5%, 10%, 15%
COST        impact ≈ daily volatility × √(your size ÷ daily volume)
```

And one rule above all seven: **the exam only uses data the model has never seen.**

## 🪜 Climb, don't jump

| Rung | Stage | Requirement |
|---|---|---|
| 1 | PRACTICE | the Skeptic accepted |
| 2 | EXAM | passes on data after the cutoff |
| 3 | PAPER, 30 DAYS | every order through the gate |
| 4 | LIVE, 10% SIZE | real money, tiny size |
| 5 | FULL SIZE | only after weeks of clean logs |

Every promoted challenger starts again at rung 1. Every rung is signed by YOU. This repo ships rungs 1–3 only.

## 📂 Layout

```
opus-5.6/
├── CLAUDE.md                  desk rules (read first by Claude Code)
├── AGENTS.md                  same rules for other coding agents
├── .claude/
│   ├── settings.json          deny rules: .env, secrets/, edit risk/
│   ├── agents/                scout · quant · skeptic · coach
│   ├── commands/              scout-night-shift · trade-autopsy · weekly-review · engine-grind
│   └── skills/funding-filter/ a lesson that won 3 times
├── opus/                      getting started · prompts · schedule · go-live · math · master prompt · local LLM
├── data/                      demo data (simulated), gap checker, exam line · minute_sip/ + minute/ (local, not in git)
├── backtests/                 run.py (honest backtester + luck bar) · trials.py (trial log) · minute_tools.py · agent_rules/ (agent-written rules)
├── coach/                     autopsy.py · promote.py · next_focus.py (bandit)
├── engine/                    Rust microprice + order gate (+ bench)
├── risk/                      Rust + Python risk gate, kill switches (locked)
├── live/                      hourly paper loop, no AI calls
├── agents/                    Analyst · Coder · Director (locked) · manager.json limits · CHANGELOG
├── ensembles/                 standing teams: brief (yours) · memory · notes · work/ (their scripts)
├── board/                     messages.jsonl: agents, the desk and you (created on first post)
├── scripts/                   desk manager · score_rule · board · ensembles · services · allowlist · status page
├── docs/                      ensembles design and build plans
├── reports/                   trials.csv · bandit.json · weekly.md · paper trade log
├── journal/                   nightly trade autopsies
├── templates/                 idea card · journal entry · weekly review
└── tests/                     unittest suite
```

## 🤝 Credit

Framework and terminology from Roan's article [*How to Turn Claude Opus 5.6 Into a 24/7 Autonomous Trader*](https://x.com/RohOnChain/status/2135396213910581658). Code listings from the article (backtester, bandit, Skeptic, Rust microprice and risk gate) are reimplemented here with tests. Companion to [awesome-astra-trading](https://github.com/maxdeg0/awesome-astra-trading), the earlier desk built for Roan's GPT-6.3 Astra article.

<div align="center">
<sub>Made by <a href="https://x.com/MAXdeg0">@MAXdeg0</a> · educational only, paper trading only, not financial advice</sub>
</div>
