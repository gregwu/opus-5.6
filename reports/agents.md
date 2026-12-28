# Agents scoreboard

Goal: Find an edge: ONE rule that passes practice (t above the luck bar, daily t > 2, at least 100 trades, no peeking, 0.1% per side), the Skeptic, and its single exam run on data from 2026-11-01 on.

## Idea sources

| Source | Kind | Active | Runs | Cards | Tested | Best t | Median t | Practice passes | Candidates |
|---|---|---|---|---|---|---|---|---|---|
| analyst | ideas | yes | 2 | 0 | 0 | - | - | 0 | 0 |
| rustish import | source | yes | 0 | 47 | 47 | 1.11 | -2.73 | 0 | 0 |
| scout | source | yes | 0 | 40 | 34 | 2.57 | 0.00 | 0 | 0 |
| scout / human | source | yes | 0 | 8 | 8 | 1.40 | 0.18 | 0 | 0 |

## Code agents

| Agent | Parallel | Runs | Coded | Beaten by a copy | Failed | Crashed in scoring |
|---|---|---|---|---|---|---|
| coder | 1 | 45 | 37 | 0 | 8 | 0 |

## Last agent changes

- 2026-12-26 seed: analyst (ideas), coder (code), director (locked) written by the human
- 2026-12-26 02:27Z manager edited by the human: max_runs 3 -> 2 (matches vLLM --max-num-seqs 2)
- 2026-12-26 02:28Z shorts: the director's proposal (crashed run, never applied) DISCARDED by the human: evidence was t 0.4 (noise), the mechanism was backwards, and it copied the analyst with a short-only filter
- 2026-12-26 02:53Z manager.json max_runs 2 -> 1 (temporary, desk): parallel runs shared one Hermes container; letf_close turn 1 wrote into index_adds' sandbox
- 2026-12-26 02:55Z manager.json max_runs 1 -> 2 (human): Hermes file_tools now honors docker_persist_across_processes; a parallel probe got its own container
- 2026-12-27 00:11Z coder edited by the director: coder parallel 1->2: 7 of 18 coding attempts failed (39%) — two copies race on each card, at least one succeeds ~85% of the time (board #41/#43/#47 premarket_div_macd_cross failed twice before succeeding; scorer: coder 18 runs, 11 coded, 7 failed)
- 2026-12-27 00:20Z coder parallel 2 -> 1 (human): the director's change REVERTED. The ~85% assumed the two copies fail independently; the failures it cites were one card failing the same way (a misspelled name, going round one question, the output cap), so two copies of one task fail together. Two copies also take both agent slots for every code try. The cause is now caught by plain code (scripts/turn_checks.py: name typos, output cap).
