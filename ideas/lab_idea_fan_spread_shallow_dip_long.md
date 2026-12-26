# Idea card

- **Rule (ONE sentence):** Long a gapper only when the fast and slow intraday EMA structure is stacked and widely spread (15m price well above its EMA50 while 1h is also above), and the pullback stayed shallow (RSI never left the 45+ zone) before price reclaims the upper Bollinger half. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_fan_spread_shallow_dip_long.json)
- **Rule name:** lab_idea_fan_spread_shallow_dip_long
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://forexforstarters.com/indicators/moving-averages/ema-20-50-200/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_fan_spread_shallow_dip_long.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/idea_fan_spread_shallow_dip_long.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
