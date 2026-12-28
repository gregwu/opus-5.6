# lessons.md : what went wrong

One line per lesson, written by the Coach after the nightly trade autopsy. Numbers, not feelings.
A lesson that wins 3 times as a challenger becomes a skill in `.claude/skills/`.

| Date | Lesson | Evidence | Times tested | Times won |
|---|---|---|---|---|
| – | *(empty)* | | | |
| 2026-12-23 | If a long entry has not moved at least +0.02x risk in the first 2 bars, set a hard stop at -0.03x risk (and symmetrically for shorts) — this trade never moved above entry (best_r=0.001), bled to worst_r=-0.047 and lost | pnl=-$2.55 best_r=+0.001 worst_r=-0.047 costs_r=0.0044 | 0 | 0 |
| 2026-12-28 | Once an open long has reached at least +0.05x risk in its favor, move the stop to entry (break-even) — this trade peaked at +0.097x risk and closed at -0.043x, giving back 0.140x risk (~$6.98 on $49.86 risked); testable: no trade with best_r>=+0.05 could close below 0 | pnl=-$2.14 best_r=+0.097 worst_r=-0.038 costs_r=0.0049 (11% of loss) | 0 | 0 |
