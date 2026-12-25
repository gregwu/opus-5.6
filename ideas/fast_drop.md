# Idea card

> Drafted 2026-12-25 from the rustish project's saved settings and code. Not coded yet unless the Rule name below is filled in.

- **Rule (ONE sentence):** Between 9:30 and 12:00 ET, buy after a red 1-minute bar with volume at least 4× the 20-bar average whose low touches the lower Bollinger band (20, 2), that makes a new low of the day, closes 2.5%+ under the day's high and 1%+ under the close 30 minutes earlier, with RSI(14) under 30 and the close under the 2-hour "gold" band; sell 60 minutes later, or at a stop 0.3% under the signal bar's low.
- **Rule name:** `fast_drop`
- **Shape:** snap-back
- **Who is forced to trade:** *Hypothesis (rustish's working idea):* stop-loss, margin and market-sell sweeps flush a liquid stock through its lower band on heavy volume; once the forced selling is done, price tends to bounce within the hour.
- **Data that tests it:** 1-minute bars from the TimescaleDB `bars` table (available from Aug–Oct 2026 for liquid names), the 20 most liquid tickers by October 2026 median dollar volume.
- **Sources:** rustish `strategies/fast_drop_defaults.json`; `apps/server/src/fast_drop_daily.rs` (`drop_stats`, `Strategy::passes`).
- **Caveats:** The settings were tuned in rustish on past data, so the practice period is in-sample and the trial log cannot count those variants: only the exam is a fair test. The desk buys at the NEXT bar's open (rustish: the signal bar's close), charges 0.1% per side (rustish: 0–3 bps), uses a 20-bar volume average (the stored bars mix IEX-only and full-tape volume day to day), and exits after 60 minutes (rustish's live version exits on a Bollinger-band touch).
- **Trial #:** 17; practice-only variants 31, 32, 33, 34 (2026-12-25, SIP 1m 2022..2026-10, all REJECT: the original fires 91% before 09:45; without the opening minutes ~70 trades in 2.5+ years, none positive after costs). Exam-clean: no for any variant (the exam was spent in 17).
- **Skeptic verdict:** not yet reviewed; the Quant found 28 of 40 signals are the 09:30 opening bar (auction volume) and most trades stop out on the next bar (trial 17 notes)
