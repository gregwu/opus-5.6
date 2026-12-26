# Idea card

- **Rule (ONE sentence):** Bull-flag continuation: higher-timeframe uptrend intact, a volume surge on the 5m bar, and price reclaiming the upper half of its Bollinger range after a shallow pause, held with a 2:1 bracket. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_rc_bull_flag_rvol_5m.json)
- **Rule name:** lab_idea_rc_bull_flag_rvol_5m
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.warriortrading.com/bull-flag-trading/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_rc_bull_flag_rvol_5m.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_rc_bull_flag_rvol_5m.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
