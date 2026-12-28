# Idea card

- **Rule (ONE sentence):** Buy SOXL at the close of the first regular-hours RTH bar after the prior regular-hours RTH session closed with the SOXL closing price at or above its 20-bar simple moving average on the 1-hour RTH chart, holding until the close of the third subsequent regular-hours RTH bar, then sell at market.
- **Rule name:** soxl_rth_momentum
- **Shape:** trend
- **Who is forced to trade:** Intraday leveraged ETF traders (SOXL is 3x daily) who chase momentum into the RTH open and rebalance daily, creating a delayed but persistent price drift. SOXL's 3x daily leverage means a one-day gap up in the underlying SOX index compounds into a larger next-day NAV adjustment that rebalancers and momentum flow must absorb. The Russell 2026 reconstitution effective Dec 1 created forced portfolio rebalancing by index funds tracking the SOX index, creating residual momentum flows through the remainder of Q4 2026.
- **Data that tests it:** data/SOXL_1h_rth.csv for regular-hours 1-hour bars. The 20-bar SMA is computed on the RTH-close prices from this file.
- **Sources:** https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2026-74, https://www.morganstanley.com/im/en-us/financial-advisor/insights/articles/2026-russell-reconstitution.html, https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs, https://finance.yahoo.com/quote/SOXL/
- **Caveats:** SOXL is a 3x daily-leveraged ETF, meaning decay accumulates over multi-day trends in choppy markets. The rule assumes RTH data in SOXL_1h_rth.csv is correctly delimited (9:30 AM - 4:00 PM ET). The Russell reconstitution effect is time-limited — momentum may dissipate after the initial forced buying settles. If semiconductor stocks gap down overnight (e.g., China tariff news as seen Oct 2025), the RTH open entry may be slippage-heavy.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested