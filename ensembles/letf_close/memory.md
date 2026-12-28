# Ensembles letf_close — Memory
## Turn 1 (2026-12-26): SOXL last-bar momentum hypothesis

- Hypothesis: SOXL's last 30-min bar continues the day's trend (LETF rebalance into close). REJECTED.
- corr(daily_ret, last_return) = -0.073 overall; Half A: -0.028, Half B: -0.136 (negative in both)
- Same sign: 47.7% overall (Half A: 46.3%, Half B: 48.4%) — last bar goes OPPOSITE the day's direction
- Momentum strategy: Half A mean=-0.144%, t=-3.70; Half B mean=-0.180%, t=-4.33 (after costs always negative)
- Contrarian strategy: Half A net=-0.056%, t=-0.60; Half B net=-0.020%, t=-0.23 (also fails costs)
- Every magnitude bucket tested (|daily_ret| >= 0.5%, 1%, 2%, 3%, 4%, 5%) fails in both halves
- Every quartile bucket fails in both halves
- No idea proposed: no pattern clears 0.2% costs in both halves
- Half B consistently worse than Half A; negative drift increased over time
- Web search failed to return relevant content on leveraged ETF rebalancing mechanics (returned dictionary defs)
## Turn 2 (2026-12-26): Reversal signal found - last_bar_down_snap
- Single pattern survived both halves: LAST<=-0.3% LONG next day (reversal, NOT momentum)
- Half A (2024-04-01..2025-06-30): n=108, gross=1.21%, net=1.01%, t_gross=1.77, t_net=1.48, wins=60.2%
- Half B (2025-07-01..2026-10-31): n=124, gross=1.44%, net=1.24%, t_gross=1.97, t_net=1.70, wins=62.9%
- corr(last_ret, next_full_ret) = -0.1040 overall → last bar negative predicts next day positive
- All momentum strategies (betting last bar direction predicts next day SAME direction) failed in both halves
- Contrarian strategies: only LAST<=-0.3% threshold clears costs; thresholds 0.5%+ fail n>=100
- All other hypotheses rejected: range quartiles, bar11/bar12 reversal, day+last combos, volume filters
- One idea card produced: ideas/last_bar_down_snap.md (snap-back, not trend)
- Web search consistently returned dictionary defs, not finance sources — no external citations obtained