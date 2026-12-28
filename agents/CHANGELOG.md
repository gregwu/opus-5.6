# Agent changes

Written by scripts/desk_agents.py when the Director changes an agent (old prompts: agents/history/).

- 2026-12-26 seed: analyst (ideas), coder (code), director (locked) written by the human
- 2026-12-26 02:27Z manager edited by the human: max_runs 3 -> 2 (matches vLLM --max-num-seqs 2)
- 2026-12-26 02:28Z shorts: the director's proposal (crashed run, never applied) DISCARDED by the human: evidence was t 0.4 (noise), the mechanism was backwards, and it copied the analyst with a short-only filter
- 2026-12-26 02:53Z manager.json max_runs 2 -> 1 (temporary, desk): parallel runs shared one Hermes container; letf_close turn 1 wrote into index_adds' sandbox
- 2026-12-26 02:55Z manager.json max_runs 1 -> 2 (human): Hermes file_tools now honors docker_persist_across_processes; a parallel probe got its own container
- 2026-12-27 00:11Z coder edited by the director: coder parallel 1->2: 7 of 18 coding attempts failed (39%) — two copies race on each card, at least one succeeds ~85% of the time (board #41/#43/#47 premarket_div_macd_cross failed twice before succeeding; scorer: coder 18 runs, 11 coded, 7 failed)
- 2026-12-27 00:20Z coder parallel 2 -> 1 (human): the director's change REVERTED. The ~85% assumed the two copies fail independently; the failures it cites were one card failing the same way (a misspelled name, going round one question, the output cap), so two copies of one task fail together. Two copies also take both agent slots for every code try. The cause is now caught by plain code (scripts/turn_checks.py: name typos, output cap).
- 2026-12-28 02:46Z forcedflow created by the director: new ideas agent on desk-data forced flows: the desk's two closest practice results are SOXL mechanics (trials.csv #11 soxx200 t=2.63/105 trades; #130 soxl_down_day_rebal t=2.57/344 trades) while 9 cards sit parked on data the desk does not have (reports/manager.md) — nobody owns this mechanism.
