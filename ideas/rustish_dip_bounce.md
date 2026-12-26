# Idea card

- **Rule (ONE sentence):** Buy at the next 09:30 open after a -5% close-to-close day in a liquid (>= $5, >= $1M/day), normal-volatility (ATR14 / close < 7%) stock in a downtrend (below a falling 50-day average); hold 5 trading days, no stop. Universe here: the S&P 500 members on that day.
- **Rule name:** rustish_dip_bounce
- **Shape:** not stated (imported)
- **Who is forced to trade:** not stated in rustish; its note: daily-data study 2026-10-29: normal-vol stocks rose after a -5% day, most in downtrends (+0.9% over 5 days from the next open)
- **Data that tests it:** S&P 500 daily panel, data/sp500_daily.csv
- **Sources:** rustish trading-platform/strategies/lab/dip_bounce.json (last changed 2026-10-30)
- **Caveats:** Settings from rustish: {"drop_pct": 0.05, "max_atr_pct": 0.07, "trend": "down", "min_price": 5.0, "min_dollar_volume": 1000000.0, "hold_days": 5, "stop_loss_pct": 0.0} Desk fills: decided at a daily close, held from that close to the next, 0.1% per side; rustish entries at the next open are approximated by the next close.
- **Exam-clean:** yes
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested
