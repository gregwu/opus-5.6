# Idea card

- **Rule (ONE sentence):** Opening-range-breakout proxy: wait for a completed 15m bar to close above its upper Bollinger band (a real range break, not a second-candle fakeout) and enter on the next 5m bar that still shows expanding volume and positive momentum. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_rc_orb_upper_band_break.json)
- **Rule name:** lab_idea_rc_orb_upper_band_break
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.youtube.com/watch?v=0PNVuLVvFuE
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_rc_orb_upper_band_break.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_rc_orb_upper_band_break.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
