# Idea card

> Drafted 2026-12-25 from the rustish project's saved settings and code. Not coded yet unless the Rule name below is filled in.

- **Rule (ONE sentence):** On 15-minute bars, buy when price sits low in its Bollinger band (%B ≤ 0.4) at least 2.5% under the 50-period EMA, with wide bands, and the Heikin-Ashi/MACD trigger turns up within 3 bars; sell on the opposite trigger near the top of the band (%B ≥ 0.8) while in profit, or at a 2.5% stop.
- **Rule name:** (once coded)
- **Shape:** snap-back (with an up-trend entry variant)
- **Who is forced to trade:** *Hypothesis:* short-term sellers push price well under its trend average; momentum turning up marks their exhaustion.
- **Data that tests it:** 15-minute and 1-minute bars from the TimescaleDB `bars` table.
- **Sources:** rustish `strategies/ha_reversal_defaults.json`, `specs/natives/ha_reversal.json` (simplified here: the full spec has many more switches).
- **Caveats:** Many parameters were tuned in rustish on past data: the practice period is in-sample and only the exam is a fair test. Coding it faithfully needs the desk's backtester to handle Heikin-Ashi bars and several timeframes.
- **Trial #:** pending
- **Skeptic verdict:** pending
