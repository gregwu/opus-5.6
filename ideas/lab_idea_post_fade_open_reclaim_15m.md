# Idea card

- **Rule (ONE sentence):** Skip the open entirely and buy only after the typical fade has happened: price below the session open, recovering through the middle Bollinger band on 15m, with the open itself as the profit target. (rustish mtf strategy, settings in backtests/engine_specs/lab_idea_post_fade_open_reclaim_15m.json)
- **Rule name:** lab_idea_post_fade_open_reclaim_15m
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: https://www.tradezella.com/blog/gap-and-go-strategy
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_idea_post_fade_open_reclaim_15m.json, universe gappers
- **Sources:** rustish trading-platform/strategies/lab/idea_post_fade_open_reclaim_15m.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe gappers. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
