# Idea card

- **Rule (ONE sentence):** Buy SOXL at the open of the next RTH session after a prior RTH session whose total volume falls below 40% of the 10-session rolling average of RTH daily volume; sell at the close of the following RTH session.

- **Rule name:** soxl_volume_snap

- **Shape:** snap-back

- **Who is forced to trade:** When volume collapses below 40% of average, the prevailing trend has exhausted — there are no more sellers (in a downtrend) or buyers (in an uptrend) willing to trade at current prices. This volume drought typically precedes a sharp reversal because the lack of participation means the market is one-sided and fragile; a single informed buyer or seller can reverse the price. Mechanical buyers enter when price stabilizes: SOXL's daily reset mechanism rebalances the 3x exposure from the depleted NAV, and systematic long-only semiconductor funds may rebalance back into undervalued names after the low-volume capitulation.

- **Data that tests it:** data/SOXL_1h_rth.csv (RTH hourly bars — daily volume is the sum of the hourly bars' volumes, rolling average computed over the prior 10 RTH sessions)

- **Sources:** https://robinhood.com/us/en/stocks/SOXL/ (SOXL average daily volume 239.19M, actual volume 114.50M on Dec 27 2026 — roughly half average, confirming the low-volume environment; SOXL price $38.36 at that time), https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs (SOXL: 300% daily target, daily reset — the daily reset mechanism that provides mechanical rebalancing on the next session)

- **Caveats:** A 40% threshold is chosen to capture extreme volume droughts (like the 47.9% of average on Dec 27 2026) rather than moderately thin days. The rule only fires on RTH days using the SOXL_1h_rth.csv file. The 10-session rolling average adapts to changing typical volume levels. The 2-session hold captures the immediate snap-back without exposing the trade to the resumption of the underlying trend. In a strong sustained downtrend (like SOXL's descent from $302 to the $24-40 range), volume droughts may recur without a lasting reversal — this is a short-term mean-reversion trade that should be evaluated in the context of the broader trend.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested