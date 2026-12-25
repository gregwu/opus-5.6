# Idea card

> Card written after the fact on 2026-12-25 from the rule's docstring and `reports/trials.csv`; the original Scout notes were not saved. Unrecorded reasons are marked *hypothesis*.

- **Rule (ONE sentence):** Buy when the hourly close is above its 50-hour average; stay flat otherwise.
- **Rule name:** `trend50`
- **Shape:** trend
- **Who is forced to trade:** *Hypothesis:* slow-moving buyers and stop-driven sellers keep pushing price in the direction of a move after it starts.
- **Data that tests it:** ETHUSDT 1h (Binance, 2024-09-01 → 2026-12-23); SOXL 1h regular session in the paper loop.
- **Sources:** The desk's original example rule (see the rule's docstring); nothing else recorded.
- **Trial #:** 1 (demo data), 6, 12 (rescore of 6); 10 = paper loop on SOXL
- **Practice:** t=-1.63 · trades not recorded · REJECT (trial 12)
- **Exam (after 2026-11-01):** t=-0.83 · 84 position changes · REJECT (trial 12)
- **Skeptic verdict:** not recorded (failed the backtest bar first)
