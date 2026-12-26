# Idea card

- **Rule (ONE sentence):** Long only gappers already in an established daily uptrend with a wide daily EMA50 spread and a positive 4h MACD histogram, entered on a 15m RSI reset back up through 50 so the trade buys the shallow pullback rather than the open. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_daily_fan_rsi_reset_long.json)
- **Rule name:** lab_idea_daily_fan_rsi_reset_long
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.mexc.com/learn/article/advanced-us-stock-moving-average-system-how-to-judge-trend-structure-with-ma20-ma50-and-ma200/1
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_daily_fan_rsi_reset_long.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/idea_daily_fan_rsi_reset_long.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
