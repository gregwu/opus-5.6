# Idea card

- **Rule (ONE sentence):** Short the gapper the first time price closes through its 15m EMA50 on real volume, treating a pullback that reaches past the fast mean all the way through the slow mean as a trend change rather than a dip, and cover if the EMA50 is reclaimed. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_ema50_loss_trend_break_short.json)
- **Rule name:** lab_idea_ema50_loss_trend_break_short
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://collinseow.com/moving-averages/
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_ema50_loss_trend_break_short.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/idea_ema50_loss_trend_break_short.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
