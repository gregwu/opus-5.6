# Idea card

- **Rule (ONE sentence):** Buy at the open of the bar immediately after any daily bar in SOXL where the bar's drop is at least 4 percent of its open and volume exceeds the 10-day rolling average; sell 3 trading days later at the open.
- **Rule name:** credit_selloff_rebound
- **Shape:** snap-back
- **Who is forced to trade:** S&P Global Ratings cut NVIDIA's credit rating on Dec 22, 2026, triggering algorithmic risk-model sells across semiconductor stocks; SOXL's 3x leveraged daily compounding amplifies the move, and after the forced selling by credit-driven quants subsides, a multi-day mean-reversion bounce occurs.
- **Data that tests it:** SOXL_1h_rth (regular trading hours) or SOXL_SOXX_1d (daily bar for signal).
- **Sources:** https://finance.yahoo.com/markets/live/stock-market-today-tuesday-december-22-dow-sp-500-nasdaq-chip-stocks-090406995.html ("Dow, S&P 500, Nasdaq slip as Nvidia leads chip stocks lower ... Nvidia shares fell further on Tuesday after S&P Global Ratings ..."); Yahoo Finance SOXL page (NAV $40.12 on 12/23/2026).
- **Caveats:** Credit downgrades are rare events — the test set may have very few signals. The SOXL 3x daily compounding means the bounce may be asymmetric: a 4% single-day drop in SOXL is roughly a 1.3% drop in the underlying index, so the trigger is meaningful for the ETF. The rule uses daily data, so the entry/exit are on RTH only.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested