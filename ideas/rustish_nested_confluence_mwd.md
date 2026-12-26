# Idea card

- **Rule (ONE sentence):** Hold an S&P 500 stock while (m_pctb > 0.5 AND w_pctb > 0.5 AND w_mid_slope > 0.0 AND d_pctb > 0.5) on its daily bars (checked at each close), flat otherwise.
- **Rule name:** rustish_nested_confluence_mwd
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: Total return:2553.11% Win Rate:27.3% Trades:11 monthly regime + weekly agreement/slope + daily timing, all must align to go long
- **Data that tests it:** S&P 500 daily panel, data/sp500_daily.csv
- **Sources:** rustish trading-platform/strategies/buy/nested_confluence_mwd.json (last changed 2026-08-20)
- **Caveats:** Translated from a rustish rule tree; it has no exit of its own, so the position is held while the condition is true. Glossary: d_pctb = Bollinger %B (20 bars, 2 sd) of daily closes; m_pctb = Bollinger %B (20 buckets, 2 sd) of 21-day bucket closes ('monthly' = every 21st daily bar); w_mid_slope = change of the weekly band's middle line over one 5-day bucket (above 0 = rising); w_pctb = Bollinger %B (20 buckets, 2 sd) of 5-day bucket closes ('weekly' = every 5th daily bar). Desk fills: decided at a daily close, held from that close to the next, 0.1% per side; rustish entries at the next open are approximated by the next close. rustish's own note (Total return:2553.11% Win Rate:27.3% Trades:11 monthly regime + weekly agreement/slope + daily timing, all must align to) is an in-sample backtest, not evidence.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
