# Idea card

- **Rule (ONE sentence):** Buy SOXL at the open of the next RTH session when the prior RTH session's 1-hour-bar absolute return exceeds 2% (a volatile day) AND the price at the close of the last RTH hour is below the open of the first RTH hour (negative daily return despite the large absolute move); sell at the open of the next RTH session.

- **Rule name:** soxl_levy_decay_snap

- **Shape:** snap-back

- **Who is forced to trade:** SOXL is a 3x daily-leveraged ETF. On a volatile day with a large absolute return but negative net direction, the daily reset causes compounded decay — the NAV loses value even if the underlying index was only moderately down because the 3x multiplier amplifies both the morning sell-off and the afternoon recovery in opposite directions. On the next day, the leveraged ETF's reset creates a mechanical "reset to 3x" that bids up from the depressed base, and long-position investors who see the oversold level add. Forced buyers are the index rebalancer who must restore 3x exposure from the depleted NAV and momentum traders who interpret the extreme intraday swing as a capitulation event.

- **Data that tests it:** data/SOXL_1h_rth.csv (RTH hourly bars — first RTH hour open and last RTH hour close are available)

- **Sources:** https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs (SOXL: 300% daily target, daily reset, NAV $40.12 Dec 23 2026 with +5.02% single-day NAV change showing compounding), https://finance.yahoo.com/markets/stocks/articles/nvidia-down-24-9-2026-075323994.html (NVDA down 24.9% in 2026 despite 103% revenue growth — sector volatility context), https://robinhood.com/us/en/stocks/SOXL/ (SOXL at $38.36 Dec 27 2026, 52-week high $302, 52-week low $24.61 — showing extreme range where decay is material), https://finance.yahoo.com/quote/SOXL/ (SOXL total return -11.22% past year, 1Y price return -3.96% — decay drag evidence)

- **Caveats:** This rule only fires on RTH days (the SOXL_1h_rth.csv file is appropriate). The 2% absolute return filter targets days where decay is material — a 2% daily move in a 3x ETF means the underlying moved ~0.67%, but the compounding effect over a volatile day (up then down or down then up) is significant. The rule captures the next-day reset bid, not a general mean reversion. The hold window is one full RTH session to avoid exposing the trade to multi-day decay. If the volatile day is part of a sustained downtrend (like SOXL's path from $302 to $24.61), the next-day snap-back may be weak or absent — the rule is a counter-trend trade that assumes the volatile day exhausted sellers.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested