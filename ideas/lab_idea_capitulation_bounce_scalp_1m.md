# Idea card

- **Rule (ONE sentence):** A short-leash scalp of the capitulation flush: a 1m sweep of the prior 20 bars' low on 4x relative volume after price has already given back part of the gap, with a tight stop and a small fixed target. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_capitulation_bounce_scalp_1m.json)
- **Rule name:** lab_idea_capitulation_bounce_scalp_1m
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: own idea
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_capitulation_bounce_scalp_1m.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_capitulation_bounce_scalp_1m.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
