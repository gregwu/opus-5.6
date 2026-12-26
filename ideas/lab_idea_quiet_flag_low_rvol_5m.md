# Idea card

- **Rule (ONE sentence):** Buy the volume-contraction flag instead of the volume spike: price parked in the upper Bollinger half with relative volume below average, and exit into overbought strength rather than waiting for a breakdown. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_quiet_flag_low_rvol_5m.json)
- **Rule name:** lab_idea_quiet_flag_low_rvol_5m
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://dev.to/felixwang007/everyone-says-volume-confirms-a-gap-up-19-million-a-share-stock-days-say-the-opposite-2gpb
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_quiet_flag_low_rvol_5m.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_quiet_flag_low_rvol_5m.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
