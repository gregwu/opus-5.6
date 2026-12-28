# Idea card

- **Rule (ONE sentence):** On each RTH trading day, if SOXL's first RTH hour's absolute return exceeds the 5-day rolling average of the first RTH hour's absolute return, enter in the direction of the first hour's move at the close of the first RTH hour and hold through the next two RTH hours (sell at the close of the third RTH hour).

- **Rule name:** soxl_rth_opening_drive

- **Shape:** trend

- **Who is forced to trade:** Market makers adjusting their inventory after the overnight gap. CTAs and systematic funds that fire momentum signals on the first bar of RTH after the gap. Institutions executing large orders that spread execution across the first RTH hours. SOXL is a 3x daily leveraged ETF tracking the top 30 semiconductors (Direxion), and its daily reset means intraday moves compound. When the underlying semiconductor sector opens with a strong directional gap, the forced rebalancing of the 3x exposure amplifies the first-hour move and creates continuation pressure for the rest of the RTH session.

- **Data that tests it:** SOXL_1h_rth.csv (hourly RTH bars for SOXL — the first RTH hour and the next two hours are available)

- **Sources:** https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs (Direxion: SOXL factsheet — 3x daily leveraged ETF, market cap $15.3B as of Dec 26 2026); https://robinhood.com/us/en/stocks/SOXL/ (Robinhood: SOXL price range and market cap context); https://kalkine.com.au/news/technology/is-the-semiconductor-advance-from-december-16-2026-durable-across-sandisk-nasdaqsndk-intel-nasdaqintc-direxion-daily-semiconductor-bull-3x-shares-nysearcasoxl-advanced-micro-devices-nasdaqamd-and-ishares-semiconductor-etf-nasdaqsoxx (Kalkine: semiconductor sector momentum on Dec 16 2026)

- **Caveats:** This rule only applies on RTH days (the SOXL_1h_rth.csv file is appropriate). On non-RTH days the rule does nothing. The 5-day rolling average ensures the threshold adapts to changing volatility. The first hour of RTH often coincides with the largest intraday move in a 3x leveraged product because the underlying sector's overnight information gets priced in all at once. The three-hour holding period captures the continuation without exposing the trade to end-of-day reversal risk. The 3x leverage means drawdowns can be large — a single wrong call can wipe out multiple correct ones. Volatility decay (compounding of daily resets) is an inherent property of SOXL that makes multi-day holding periods unfavorable.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested