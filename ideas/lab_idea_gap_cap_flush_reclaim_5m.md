# Idea card

- **Rule (ONE sentence):** On modest gappers only, buy the first 5m liquidity sweep that takes out the prior 20 bars' low and closes back above it while still above intraday structure, then sell into the next push to the upper band. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_gap_cap_flush_reclaim_5m.json)
- **Rule name:** lab_idea_gap_cap_flush_reclaim_5m
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.snappchart.app/blog/strategy-playbooks/vwap-trading-strategy
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_gap_cap_flush_reclaim_5m.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/idea_gap_cap_flush_reclaim_5m.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
