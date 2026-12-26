# Idea card

- **Rule (ONE sentence):** Day-two continuation of a high-relative-volume session: require yesterday's daily bar to have traded well above its 20-day average volume in an uptrend, then enter on the first 5m MACD histogram cross up confirmed by a 30m uptrend. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_rc_day2_rvol_continuation.json)
- **Rule name:** lab_idea_rc_day2_rvol_continuation
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.warriortrading.com/momentum-day-trading-strategy/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_rc_day2_rvol_continuation.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_rc_day2_rvol_continuation.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
