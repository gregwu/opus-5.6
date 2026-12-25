# Idea card

> Drafted 2026-12-25 from the rustish project's saved settings and code. Not coded yet unless the Rule name below is filled in.

- **Rule (ONE sentence):** On 15-minute bars, buy when price sits low in its Bollinger band (%B ≤ 0.4) at least 2.5% under the 50-period EMA, with wide bands, and the Heikin-Ashi/MACD trigger turns up within 3 bars; sell on the opposite trigger near the top of the band (%B ≥ 0.8) while in profit, or at a 2.5% stop.
- **Rule name:** (once coded)
- **Shape:** snap-back (with an up-trend entry variant)
- **Who is forced to trade:** *Hypothesis:* short-term sellers push price well under its trend average; momentum turning up marks their exhaustion.
- **Data that tests it:** rustish engine: backtests/engine_specs/ha_reversal.json, universe SOXL
- **Sources:** rustish `strategies/ha_reversal_defaults.json`, `specs/natives/ha_reversal.json` (simplified here: the full spec has many more switches).
- **Caveats:** Many parameters were tuned in rustish on past data: the practice period is in-sample and only the exam is a fair test. Run by rustish's own simulator (desk_export) instead of re-coding it: the spec is a frozen copy of rustish strategies/lab/ha_15m.json (HA reversal on 15m signals, the live trader's settings as of 2026-10-28, from the SOXL pivot search), on SOXL minute bars, IEX signals and SIP fills; the desk charges 0.1% per side and scores the trades. Practice 2024-04..2026-10 (only months in rustish's minute cache), exam from 2026-11-01.
- **Exam-clean:** yes (spec created 2026-10-28, explicit settings)
- **Trial #:** pending
- **Skeptic verdict:** pending
