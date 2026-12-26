# Idea card

- **Rule (ONE sentence):** Short a failed high-of-day breakout (5m bar takes out the prior 20 bars' high then closes back below it) only on gappers that came into the day below their daily EMA50, i.e. with no rising-MA structure underneath the pop, covering on a capitulation flush. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_no_daily_trend_hod_sweep_short.json)
- **Rule name:** lab_idea_no_daily_trend_hod_sweep_short
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.snappchart.app/blog/strategy-playbooks/vwap-momentum-trading-strategy
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_no_daily_trend_hod_sweep_short.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/idea_no_daily_trend_hod_sweep_short.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
