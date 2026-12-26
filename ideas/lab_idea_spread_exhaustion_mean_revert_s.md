# Idea card

- **Rule (ONE sentence):** Short an overextended gapper whose 5m price has stretched more than 6% above its own EMA50 once momentum rolls (RSI crosses back down through 70), covering when price returns to within 1% of that fast mean. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_spread_exhaustion_mean_revert_s.json)
- **Rule name:** lab_idea_spread_exhaustion_mean_revert_s
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.daytradingprofitcalculator.com/education/gap-up-pattern
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_spread_exhaustion_mean_revert_s.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/idea_spread_exhaustion_mean_revert_short.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
