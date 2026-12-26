# Idea card

- **Rule (ONE sentence):** Require a stacked bullish cascade (daily above EMA50, 4-hour MACD positive, hourly RSI strong) and enter on the 5-minute RSI reclaiming the midline, holding for a single session at most. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_mtf_momentum_cascade.json)
- **Rule name:** lab_idea_mtf_momentum_cascade
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://leveragededge.com/technical-strategies-leveraged-etfs/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_mtf_momentum_cascade.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_mtf_momentum_cascade.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
