# Idea card

- **Rule (ONE sentence):** With the 4h MACD histogram positive and price in the upper half of the hourly bands, buy the 5m reclaim of the band midline and hold until the hourly histogram rolls negative. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_four_hour_momo_midline_ride.json)
- **Rule name:** lab_idea_four_hour_momo_midline_ride
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.schwab.com/learn/story/bollinger-bands-what-they-are-and-how-to-use-them
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_four_hour_momo_midline_ride.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_four_hour_momo_midline_ride.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
