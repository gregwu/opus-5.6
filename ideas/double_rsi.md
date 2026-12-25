# Idea card

> Drafted 2026-12-25 from the rustish project's saved settings and code. Not coded yet unless the Rule name below is filled in.

- **Rule (ONE sentence):** Buy when RSI(14) crosses above RSI(50) on 30-minute bars (when the last daily bar's Bollinger %B is under 0.25) or 4-hour bars (otherwise); sell when RSI(14) is back under RSI(50) on the current %B's sell timeframe, from 4 hours (low %B) down to 30 minutes (%B above 1).
- **Rule name:** (once coded)
- **Shape:** trend
- **Who is forced to trade:** *Hypothesis (the rustish author's rule of thumb):* "easy buy, ride the trend, hard sell when %B is low; easy sell, hard buy when %B is high".
- **Data that tests it:** 1-minute bars from the TimescaleDB `bars` table, built into 30-minute, 1-hour, 2-hour and 4-hour bars; daily bars for %B.
- **Sources:** rustish `strategies/double_rsi.json`, `apps/server/src/double_rsi.rs`, `experiments/double_rsi` (where the defaults were swept).
- **Caveats:** The timeframe ladder was swept per ticker in rustish: the practice period is in-sample and only the exam is a fair test. Needs multi-timeframe support in the desk's backtester, with no-peek tests (a 4-hour signal may only use closed 4-hour bars).
- **Trial #:** pending
- **Skeptic verdict:** pending
