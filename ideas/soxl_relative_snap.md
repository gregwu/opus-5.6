# Idea card

- **Rule (ONE sentence):** When SOXL's daily close underperforms SOXX's daily close by more than 2 percent on the same day (using their daily returns from the combined daily file), buy at the open of the next trading day and sell at the open two days later.

- **Rule name:** soxl_relative_snap

- **Shape:** snap-back

- **Who is forced to trade:** SOXL is a 3x daily-reset leveraged ETF while SOXX is an unleveraged, capped-weight semiconductor ETF. On days with extreme intraday volatility (e.g. the S&P NVDA credit rating cut on Dec 22 that triggered algorithmic risk-model sells), SOXL's 3x leverage magnifies the daily return far beyond what SOXX moves. Relative-value funds and pairs traders who are long SOXX and short SOXL are forced to unwind their position when the daily spread exceeds their tolerance band, creating a mechanical mean-reversion trade. Additionally, SOXL's daily reset mechanism means the 3x exposure only compounds for one day, so the next day's return is independent of the prior day's leverage state, making the overreaction likely to partially reverse.

- **Data that tests it:** SOXL_SOXX_1d (daily bars for both SOXL and SOXX on the same file, enabling same-day return comparison)

- **Sources:** https://finance.yahoo.com/quote/SOXL/ (SOXL: 3x daily-leveraged, $16.8B AUM, NAV $38.80 on 12/26/2026, YTD -7.70% daily total return); https://finance.yahoo.com/quote/SOXX/ (SOXX: unleveraged, capped-weight, $38.02B AUM, NAV $141.69 on 12/26/2026, YTD +41.68%, PE 24.50); https://finance.yahoo.com/markets/live/stock-market-today-tuesday-december-22-dow-sp-500-nasdaq-chip-stocks-090406995.html (S&P Global Ratings cut NVIDIA's credit rating, triggering algorithmic risk-model sells across chip stocks); https://finance.yahoo.com/markets/stocks/articles/soxx-splitting-3-1-again-150548068.html (SOXX capped-weight structure beat NVDA-heavy SMH in 2026, confirming that capped vs uncapped weighting creates relative performance divergence)

- **Caveats:** The rule captures the relative underperformance of SOXL vs SOXX on a single day, not the absolute direction of either asset. SOXL's 3x daily reset means the leverage is independent each day, so the next day's return is not mechanically correlated with the prior day's — this is the edge. The 2% underperformance threshold is chosen to capture only the most extreme daily divergences (e.g. the NVDA credit cut day). The hold period of 2 days allows time for the relative-value pressure to unwind but is short enough to avoid exposure to broader market moves. This rule requires SOXL_SOXX_1d to exist with aligned dates; any missing dates on one side could create look-ahead bias.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested