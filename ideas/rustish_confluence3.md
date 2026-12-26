# Idea card

- **Rule (ONE sentence):** Hold an S&P 500 stock while (d_pctb > 0.5 AND w_mid_slope > 0.0) on its daily bars (checked at each close), flat otherwise.
- **Rule name:** rustish_confluence3
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: Total return:6648.76% Win rate:41.2% Trades:17 slope + daily timing
- **Data that tests it:** S&P 500 daily panel, data/sp500_daily.csv
- **Sources:** rustish trading-platform/strategies/buy/confluence3.json (last changed 2026-08-20)
- **Caveats:** Translated from a rustish rule tree; it has no exit of its own, so the position is held while the condition is true. Glossary: d_pctb = Bollinger %B (20 bars, 2 sd) of daily closes; w_mid_slope = change of the weekly band's middle line over one 5-day bucket (above 0 = rising). Desk fills: decided at a daily close, held from that close to the next, 0.1% per side; rustish entries at the next open are approximated by the next close. rustish's own note (Total return:6648.76% Win rate:41.2% Trades:17 slope + daily timing) is an in-sample backtest, not evidence.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
