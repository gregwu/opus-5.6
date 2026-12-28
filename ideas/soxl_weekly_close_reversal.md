# Idea card

- **Rule (ONE sentence):** Buy SOXL at the open of the first RTH day after any RTH Friday where SOXL's close is at least 5 percent below the previous RTH Friday's close; sell at the open of the third RTH day after the signal.

- **Rule name:** soxl_weekly_close_reversal

- **Shape:** snap-back

- **Who is forced to trade:** When SOXL (a 3x daily-reset leveraged ETF) drops >5% in a week, short-covering bears are forced to cover as the weekly decline overshoots fair value. The daily reset mechanism means SOXL's 3x leverage compounds daily, so a week with mixed intraday action can still produce a large weekly close-to-close drop that exceeds the underlying index's weekly return. Passive rebalancers and risk-parity funds holding SOXL as a leveraged sleeve get forced to trim when the weekly drawdown breaches their position-sizing limits. Short sellers covering weekly positions face their own mechanical covering pressure.

- **Data that tests it:** SOXL_1h_rth (RTH hourly bars — the weekly comparison requires identifying RTH Fridays by timestamp)

- **Sources:** https://www.tradingview.com/symbols/AMEX-SOXL/ (SOXL: 5-day change -8.97%, 1 month +3.46%, 3 months -74.02%, 52-week range 24.61-302.00, $15.81B AUM, closed at 38.77 on Dec 24 down 3.20%); https://finance.yahoo.com/quote/SOXL/ (AI-led sell-off across technology ETFs drove SOXL lower; NAV $38.80 on 12/26/2026, 3x daily-leveraged structure); https://www.coindesk.com/markets/2026/12/25/bitcoin-climbs-toward-usd50-000-as-oil-slides-and-tech-stocks-bounce (tech stocks bounced back after credit-selloff event)

- **Caveats:** SOXL's 3x daily reset makes the weekly close-to-weekly-close calculation path-dependent and non-linear relative to the underlying SOX index. The 5% threshold is inspired by the -8.97% weekly move seen in Dec 24 but may need tuning. The data file is RTH-only so week boundaries are determined by RTH timestamps. NVDA's outsized weight in the SOX index means the weekly drop is often driven by one name.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested