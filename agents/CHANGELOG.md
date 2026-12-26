# Agent changes

Written by scripts/desk_agents.py when the Director changes an agent (old prompts: agents/history/).

- 2026-12-26 seed: analyst (ideas), coder (code), director (locked) written by the human
- 2026-12-26 02:27Z manager edited by the human: max_runs 3 -> 2 (matches vLLM --max-num-seqs 2)
- 2026-12-26 02:28Z shorts: the director's proposal (crashed run, never applied) DISCARDED by the human: evidence was t 0.4 (noise), the mechanism was backwards, and it copied the analyst with a short-only filter
- 2026-12-26 02:53Z manager.json max_runs 2 -> 1 (temporary, desk): parallel runs shared one Hermes container; letf_close turn 1 wrote into index_adds' sandbox
- 2026-12-26 02:55Z manager.json max_runs 1 -> 2 (human): Hermes file_tools now honors docker_persist_across_processes; a parallel probe got its own container
