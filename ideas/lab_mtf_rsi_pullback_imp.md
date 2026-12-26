# Idea card

- **Rule (ONE sentence):** 1h RSI under 35 (liquidity), 5m RSI crosses back above 30 (entry), out when the 5m MACD histogram turns down. | improved from mtf_rsi_pullback: stop_loss_pct down (rustish mtf strategy, settings in backtests/engine_specs/lab_mtf_rsi_pullback_imp.json)
- **Rule name:** lab_mtf_rsi_pullback_imp
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: stop_loss_pct down
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_mtf_rsi_pullback_imp.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/mtf_rsi_pullback-imp.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
