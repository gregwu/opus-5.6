# Idea card

- **Rule (ONE sentence):** The intraday pivot model on 5m: buy a decoded bottom with RSI(7) < 35, sell a decoded peak, 2% stop. (rustish rules strategy, settings in backtests/engine_specs/lab_pivot_model_5m.json)
- **Rule name:** lab_pivot_model_5m
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: pivot_search-soxl-v1
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_pivot_model_5m.json, universe SOXL
- **Sources:** rustish trading-platform/strategies/lab/pivot_model_5m.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe SOXL. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** no: uses a trained rustish model whose training data is not checked
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
