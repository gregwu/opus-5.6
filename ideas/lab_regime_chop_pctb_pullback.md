# Idea card

- **Rule (ONE sentence):** mtf_pctb_pullback on chop days only (SPY regime), flat in up and down regimes. (rustish regime_switch strategy, settings in backtests/engine_specs/lab_regime_chop_pctb_pullback.json)
- **Rule name:** lab_regime_chop_pctb_pullback
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: picked from the liquid folds' per-regime scores (chop-calm +0.55% / +0.25%)
- **Data that tests it:** rustish engine: backtests/engine_specs/lab_regime_chop_pctb_pullback.json, universe liquid
- **Sources:** rustish trading-platform/strategies/lab/regime_chop_pctb_pullback.json (last changed 2026-10-28)
- **Caveats:** Run as-is by rustish's simulator (desk_export): its entries, exits, stops and fills; the desk then charges 0.1% per side on every trade and scores the trade list. Universe liquid. Minute bars start 2024-04, so practice is 2024-04 to 2026-10.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
