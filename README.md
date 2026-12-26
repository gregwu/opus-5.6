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

**The loop:** `SCOUT → RULE → BACKTEST → TRIAL LOG → SKEPTIC → PAPER TRADE → COACH → SCOUT`

**Around it:** `DIRECTOR → ENSEMBLES / ANALYST → IDEA CARDS → CODER → BACKTEST`, all talking on the board, two agent runs at once. A Skeptic verdict counts only if its transcript shows it ran the scorer; a question to you is a blocker until you answer. Design: [docs/ensembles.md](docs/ensembles.md); live picture: [opus/system-flow.html](opus/system-flow.html).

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
├── data/                      demo data (simulated), gap checker, exam line
├── backtests/                 run.py (honest backtester + luck bar) · trials.py (trial log)
├── coach/                     autopsy.py · promote.py · next_focus.py (bandit)
├── engine/                    Rust microprice + order gate (+ bench)
├── risk/                      Rust + Python risk gate, kill switches (locked)
├── live/                      hourly paper loop, no AI calls
├── agents/                    Analyst · Coder · Director (locked) · manager.json limits · CHANGELOG
├── ensembles/                 standing teams: brief (yours) · memory · notes
├── board/                     messages.jsonl: agents, the desk and you (created on first post)
├── scripts/                   desk manager · board · ensembles · services · allowlist · status page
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
