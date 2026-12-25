# Idea card

> Card written after the fact on 2026-12-25 from the rule's docstring and `reports/trials.csv`; the original Scout notes were not saved. Unrecorded reasons are marked *hypothesis*.

- **Rule (ONE sentence):** Hold SOXL while SOXX closed above its 200-day simple average; hold cash otherwise.
- **Rule name:** `soxx200`
- **Shape:** trend (regime filter)
- **Who is forced to trade:** *Hypothesis:* a 3x leveraged ETF loses value to daily rebalancing in falling, choppy markets; holding it only while the unleveraged sector trends up avoids the worst of that decay.
- **Data that tests it:** SOXL + SOXX daily (yfinance, adjusted), 2010-03-11 → 2026-12-21.
- **Sources:** not recorded (proposed during the SOXL research cycle on 2026-12-23)
- **Trial #:** 11, 16 (rescore of 11)
- **Practice:** t=2.63 · 105 trades · REJECT, bar 3.00 (trial 16)
- **Exam (after 2026-11-01):** t=-1.00 · 1 trade (the exit cost on 2026-11-02; in cash all 35 exam days) · REJECT (trial 16)
- **Skeptic verdict:** REJECTED: most of the return comes from being in the market 74% of the time; a constant 74% exposure scores t≈3.18 (Skeptic check, 2026-12-23, not a logged trial)
