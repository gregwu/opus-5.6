# Idea card

- **Rule (ONE sentence):** Buy SOXL at the open of each Regular Trading Day when the prior RTH close is below the 20-day simple moving average and the intraday move from the prior RTH close to the current open is a decline of at least 1.5%, and sell at the next RTH close.
- **Rule name:** soxl_open_reversal
- **Shape:** snap-back
- **Who is forced to trade:** Leveraged ETF rebalancing of SOXL (3x bull semiconductor ETF, Direxion). When the underlying semiconductor index drops sharply overnight, SOXL's daily reset amplifies the move. Authorized participants must hedge; when the index recovers the next day, forced buying by market makers who shorted the underlying during the drop creates a reversal at open. SOXL is concentrated in ~30 large-cap semis, so NVDA, AMD, AVGO moves dominate.
- **Data that tests it:** data/SOXL_1h_rth.csv or data/SOXL_SOXX_1d.csv
- **Sources:** https://www.coindesk.com/markets/2026/12/26/bitcoin-s-santa-rally-reputation-is-mostly-a-myth-an-11-year-review-finds (showing media-sentiment-driven reversals after geopolitical easing, analogous to sector moves), https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs
- **Caveats:** This targets overnight gap-reversals in a leveraged ETF, a form of forced-rebalancing snap-back. Does not apply to weekend bars with no trading. The rule uses only the prior close, prior 20-day MA, and the current open - all known BEFORE the bar opens.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested