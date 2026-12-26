# Idea card

- **Rule (ONE sentence):** Daily uptrend, a 1h sweep of the prior 20 bars' low (liquidity grab), 5m MACD histogram turning up. (rustish mtf strategy, settings in backtests/engine_specs/lab_mtf_sweep_reversal.json)
- **Rule name:** lab_mtf_sweep_reversal
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: pivot_search-soxl-v1: mtf 1d ema50 1h sweep 5m macd^ out macdv
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_mtf_sweep_reversal.json, universe SOXL
- **Sources:** rustish trading-platform/strategies/lab/mtf_sweep_reversal.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe SOXL. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
