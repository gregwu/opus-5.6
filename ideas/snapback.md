# Idea card

> Card written after the fact on 2026-12-25 from the rule's docstring and `reports/trials.csv`; the original Scout notes were not saved. Unrecorded reasons are marked *hypothesis*.

- **Rule (ONE sentence):** Buy when the hourly close is more than 1.5 standard deviations below its 24-hour mean; stay flat otherwise.
- **Rule name:** `snapback`
- **Shape:** snap-back
- **Who is forced to trade:** *Hypothesis:* liquidated or panicking sellers overshoot on sharp drops, and price tends to revert once they are done.
- **Data that tests it:** ETHUSDT 1h (Binance, 2024-09-01 → 2026-12-23).
- **Sources:** not recorded
- **Trial #:** 2 (demo data), 4 (demo gate vs trend50), 7, 13 (rescore of 7)
- **Practice:** t=-3.36 · trades not recorded · REJECT (trial 13)
- **Exam (after 2026-11-01):** t=-1.28 · 136 position changes · REJECT (trial 13)
- **Skeptic verdict:** not recorded (failed the backtest bar first)
