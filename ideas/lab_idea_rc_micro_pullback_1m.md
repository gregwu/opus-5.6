# Idea card

- **Rule (ONE sentence):** Micro pullback on the 1-minute chart: a 1-3 bar pause inside an established 15m uptrend, entered on a high-relative-volume bar pushing back to new range highs, with a tight stop and a short hold. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_rc_micro_pullback_1m.json)
- **Rule name:** lab_idea_rc_micro_pullback_1m
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.warriortrading.com/pull-back-trading-strategy/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_rc_micro_pullback_1m.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_rc_micro_pullback_1m.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
