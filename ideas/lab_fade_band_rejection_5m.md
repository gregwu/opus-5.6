# Idea card

- **Rule (ONE sentence):** Short a gapper up 15%+ when 5m %B falls back under 1 from above the upper band; cover at the lower band, 5% stop, 4-hour cap. (rustish mtf strategy, settings in backtests/engine_specs/lab_fade_band_rejection_5m.json)
- **Rule name:** lab_fade_band_rejection_5m
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: gapper fade baseline (short)
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_fade_band_rejection_5m.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/fade_band_rejection_5m.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
