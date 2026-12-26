# Idea card

- **Rule (ONE sentence):** While hourly MACD momentum is positive and price is above the daily EMA50, buy 5-minute dips that stretch below the 5-minute EMA50 and exit on a fixed profit target or time, not on a momentum cross. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_ema_dip_hourly_macd_up.json)
- **Rule name:** lab_idea_ema_dip_hourly_macd_up
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.netpicks.com/macd-50ema-strategy/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_ema_dip_hourly_macd_up.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/idea_ema_dip_hourly_macd_up.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
