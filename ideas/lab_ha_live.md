# Idea card

- **Rule (ONE sentence):** HA reversal with the live trader's settings (the paper bot's strategy). (rustish ha_reversal strategy, settings in backtests/engine_specs/lab_ha_live.json)
- **Rule name:** lab_ha_live
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: live trader config
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_ha_live.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/ha_live.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** no: no settings of its own: rustish uses the live trader's current settings, which may be tuned after the exam date
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
