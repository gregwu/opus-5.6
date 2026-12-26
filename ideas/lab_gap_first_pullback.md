# Idea card

- **Rule (ONE sentence):** First pullback: still up 10%+ and above the open, the 1m MACD histogram turning up after a dip; out on it turning down, 2% stop, 4% target, 60-minute max hold. (rustish mtf strategy, settings in backtests/engine_specs/lab_gap_first_pullback.json)
- **Rule name:** lab_gap_first_pullback
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: Ross Cameron style gap-and-go baseline
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_gap_first_pullback.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/gap_first_pullback.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
