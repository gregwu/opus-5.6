# Idea card

- **Rule (ONE sentence):** When SOXX's daily return (from SOXL_SOXX_1d.csv, read from the SOXX column) deviates by more than 1.5 times the 20-day rolling standard deviation of daily SOXX returns from the 20-day rolling mean daily return, trade in the opposite direction the next day: sell if the prior day was unusually positive, buy if unusually negative, and hold for one day (close at the next day's open).

- **Rule name:** soxx_daily_reversion

- **Shape:** snap-back

- **Who is forced to trade:** Risk-parity and volatility-targeting funds that rebalance their sector exposures when SOXX's daily move exceeds their risk budget. Momentum chasers who exhausted their capital on the large move and begin taking profits. Options market makers who delta-hedged the large underlying move and now reverse their hedges. SOXX is a cap-weighted index ETF with 30 holdings (iShares factsheet), so large moves in heavyweight names like NVDA can push the ETF well outside normal daily ranges, triggering mechanical rebalancing.

- **Data that tests it:** SOXL_SOXX_1d.csv (daily prices for SOXX in the SOXX column)

- **Sources:** https://www.ishares.com/us/products/239705/ishares-semiconductor-etf (iShares: SOXX factsheet — 30 holdings as of Dec 24 2026, NAV $141.69, YTD return 43.11%, 30-day SEC yield 0.21%); https://kalkine.com.au/news/technology/is-the-semiconductor-advance-from-december-16-2026-durable-across-sandisk-nasdaqsndk-intel-nasdaqintc-direxion-daily-semiconductor-bull-3x-shares-nysearcasoxl-advanced-micro-devices-nasdaqamd-and-ishares-semiconductor-etf-nasdaqsoxx (Kalkine: analysis of semiconductor sector momentum on Dec 16 2026, discussing durability of the advance across SOXL, SOXX, AMD, INTC); https://finance.yahoo.com/markets/stocks/articles/soxx-splitting-3-1-again-150548068.html (Yahoo Finance: SOXX 3-for-1 split on Nov 5 2026 — post-split returns must be adjusted)

- **Caveats:** The 1.5x multiplier is conservative; a 2.0x multiplier might reduce false signals but also reduce signal frequency. The Nov 5 2026 3-for-1 split must be handled when reading the data (prices should already be split-adjusted in the CSV, but this must be verified). The rule only triggers when the prior day move is truly extreme relative to recent volatility — quiet periods with a large absolute move but normal relative move will not trigger it. SOXX had a 43% YTD gain through Dec 24 2026, so long-term drift is positive and mean-reversion entries must account for secular trend.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested