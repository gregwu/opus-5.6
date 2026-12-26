# Idea card

- **Rule (ONE sentence):** Trades long only when the daily trend is positive, price is in the lower half of the hourly Bollinger Band, and a 5-minute low sweep occurs to catch liquidity. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_daily_trend_hourly_pctb_5m_swee.json)
- **Rule name:** lab_idea_daily_trend_hourly_pctb_5m_swee
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: own idea
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_daily_trend_hourly_pctb_5m_swee.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_daily_trend_hourly_pctb_5m_sweep.json (last changed 2026-11-04)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** no: changed on or after 2026-11-01, may be tuned on exam data
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
