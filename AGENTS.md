# AGENTS.md: instructions for coding agents in this repo

This is **opus-quant**, a free, runnable desk for turning **Claude Opus 5.6** into a 24/7 research-and-paper-trading team, made by **@MAXdeg0** (https://x.com/MAXdeg0). It follows Roan's article *How to Turn Claude Opus 5.6 Into a 24/7 Autonomous Trader*.

The desk rules are in [CLAUDE.md](CLAUDE.md). They apply to every agent, whatever tool you are.

## Non-negotiables

- **Paper / research only.** Never place real orders. No live exchange keys in this repo.
- **No forecasts.** Write rules; let code test them on raw price data.
- **Exam = data after 2026-11-01.** Test on it, never tune on it.
- **No peeking.** Signals use only data from before the bar they trade on; trades fill on the next bar.
- **No cost in testing** (greg, 2026-12-28): the scorers charge nothing; results are gross. Say so when you
  report a result; the paper account still charges 0.1% per side.
- **Count every try.** Every idea and every change goes into `reports/trials.csv`, failures included.
- **Never edit `risk/`.** The human approves it once; deny rules lock it.
- **Never invent a number.** If it wasn't measured, write "not measured".

## Quick commands

```bash
./scripts/setup.sh                      # venv + deps
python3 data/make_demo_data.py           # synthetic hourly data with an exam split
python3 scripts/fetch_data.py --symbol BTCUSDT --interval 1h   # real public klines (optional)
python3 backtests/run.py data/demo_ETHUSDT_1h.csv 1 2026-11-01
python3 scripts/weekly_review.py
python3 live/run.py --once
python3 -m unittest discover -s tests -v
scripts/local_agent.sh quant "<task>"    # one role on a local vLLM model, in a sandbox (opus/local-llm.md)
```
