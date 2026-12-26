# Idea card

- **Rule (ONE sentence):** In a daily uptrend with above-average hourly volume, buy the 5m close that breaks above the upper Bollinger band and ride it until price loses the upper half of the 15m bands. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_rvol_band_walk_breakout.json)
- **Rule name:** lab_idea_rvol_band_walk_breakout
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://arxum.com/bollinger-bands-strategy/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_rvol_band_walk_breakout.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_rvol_band_walk_breakout.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
