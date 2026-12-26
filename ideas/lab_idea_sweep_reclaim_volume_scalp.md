# Idea card

- **Rule (ONE sentence):** Scalp the 5m liquidity sweep itself: a bar that takes out the prior 20 bars' low on heavy relative volume and closes back above it, held for a small fixed target and a one-hour time stop. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_sweep_reclaim_volume_scalp.json)
- **Rule name:** lab_idea_sweep_reclaim_volume_scalp
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: own idea
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_sweep_reclaim_volume_scalp.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_sweep_reclaim_volume_scalp.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
