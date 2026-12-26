# Idea card

- **Rule (ONE sentence):** In a daily uptrend, buy the first 5-minute bar that pushes through the upper Bollinger band on at least double average volume, riding the expansion rather than fading it. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_orb_rvol_band_push.json)
- **Rule name:** lab_idea_orb_rvol_band_push
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.edgeful.com/blog/posts/5-minute-opening-range-breakout-es-strategy
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_orb_rvol_band_push.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_orb_rvol_band_push.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
