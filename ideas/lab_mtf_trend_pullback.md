# Idea card

- **Rule (ONE sentence):** Daily close above EMA50 (trend), 1h %B under 0.2 (liquidity), 5m %B back above 0 (entry), out on 5m MACD down. (rustish mtf strategy, settings in backtests/engine_specs/lab_mtf_trend_pullback.json)
- **Rule name:** lab_mtf_trend_pullback
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: pivot_search-soxl-v1: mtf 1d ema50 1h pctb<.2 5m pctb^0 out macdv
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_mtf_trend_pullback.json, universe SOXL
- **Sources:** rustish trading-platform/strategies/lab/mtf_trend_pullback.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe SOXL. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
