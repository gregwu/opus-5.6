# Idea card

- **Rule (ONE sentence):** Never chase: require price to sit within 2% of its intraday EMA50 with momentum still positive, and reject multi-day exhaustion gaps by capping yesterday's daily move. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_anti_extension_mean_entry.json)
- **Rule name:** lab_idea_anti_extension_mean_entry
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.smallcaplab.com/research
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_anti_extension_mean_entry.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_anti_extension_mean_entry.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
