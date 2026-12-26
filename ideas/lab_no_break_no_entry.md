# Idea card

- **Rule (ONE sentence):** No break, no entry (trading-platform/no_break_no_entry.md): after the 5m opening candle, with the 5m 9 EMA above the 20 EMA and no large topping wick on the last 5m candle, buy a 1m pullback that dips to VWAP or the 9 EMA and closes back above it, while within 3% of VWAP. Out when a 1m close loses VWAP; 3% stop, 60-minute max hold. (rustish mtf strategy, settings in backtests/engine_specs/lab_no_break_no_entry.json)
- **Rule name:** lab_no_break_no_entry
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: user's rule set from a small-cap trading video (no_break_no_entry.md), 2026-11-23; indicators vwap_dist/ema9_20/top_wick/mins_open/reclaim added to mtf for it
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_no_break_no_entry.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/no_break_no_entry.json (last changed 2026-11-23)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** no: changed on or after 2026-11-01, may be tuned on exam data
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
