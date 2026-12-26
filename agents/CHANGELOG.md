# Agent changes

Written by scripts/desk_agents.py when the Director changes an agent (old prompts: agents/history/).

- 2026-12-26 seed: analyst (ideas), coder (code), director (locked) written by the human
- 2026-12-26 02:27Z manager edited by the human: max_runs 3 -> 2 (matches vLLM --max-num-seqs 2)
- 2026-12-26 02:28Z shorts: the director's proposal (crashed run, never applied) DISCARDED by the human: evidence was t 0.4 (noise), the mechanism was backwards, and it copied the analyst with a short-only filter
