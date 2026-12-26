# Idea card

- **Rule (ONE sentence):** Short a 20%+ gapper on its first 5m bar below the open; cover when 5m RSI drops under 30, 6% stop, 5-hour cap. | improved from fade_first_red_5m: stop_loss_pct up; buy.0.value down (rustish mtf strategy, settings in backtests/engine_specs/lab_fade_first_red_5m_imp.json)
- **Rule name:** lab_fade_first_red_5m_imp
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: stop_loss_pct up; buy.0.value down
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_fade_first_red_5m_imp.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/fade_first_red_5m-imp.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
