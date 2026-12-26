# Idea card

- **Rule (ONE sentence):** Enter only while the hourly RSI sits in a strong-but-not-extreme 55-70 window and a 5m bar prints a 2x volume expansion with positive MACD histogram. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_mtf_strength_window_volume.json)
- **Rule name:** lab_idea_mtf_strength_window_volume
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.tradewink.com/learn/what-is-relative-volume
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_mtf_strength_window_volume.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_mtf_strength_window_volume.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
