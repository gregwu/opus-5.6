# Idea card

- **Rule (ONE sentence):** Enters on a 5-minute pullback where price is in a strong daily uptrend but hourly volume spikes to signal liquidity absorption before a 5-minute MACD crossover. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_daily_trend_hourly_volume_5m_re.json)
- **Rule name:** lab_idea_daily_trend_hourly_volume_5m_re
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.reddit.com/r/Daytrading/comments/11l5b5f/my_simple_profitable_day_trading_strategy_that_i/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_daily_trend_hourly_volume_5m_re.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_daily_trend_hourly_volume_5m_reversal.json (last changed 2026-11-04)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** no: changed on or after 2026-11-01, may be tuned on exam data
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
