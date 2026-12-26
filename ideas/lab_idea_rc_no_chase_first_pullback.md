# Idea card

- **Rule (ONE sentence):** Do-not-chase-extended rule: skip breakouts and instead buy the first shallow pullback that holds above its own 5m EMA50 while the hourly trend is up, triggered by RSI turning back up through 45 on rising volume. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_rc_no_chase_first_pullback.json)
- **Rule name:** lab_idea_rc_no_chase_first_pullback
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.myoptionsjournal.com/consistent-day-trading-strategy-warriortrading/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_rc_no_chase_first_pullback.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_rc_no_chase_first_pullback.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
