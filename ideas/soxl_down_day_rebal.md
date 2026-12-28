# Idea card

- **Rule (ONE sentence):** Buy SOXL at the RTH open after a prior RTH session where SOXL's close is below its open (a down session); sell at the next RTH open.
- **Rule name:** soxl_down_day_rebal
- **Shape:** snap-back
- **Who is forced to trade:** Direxion's daily rebalancing desk. As a 3x leveraged ETF, SOXL's fund manager must restore 3x daily exposure after each session. After a down session, the fund's value drops and the manager is mechanically forced to buy semiconductor stocks on the next session's open to bring the portfolio back to 3x target. This creates forced buying that pushes the price up. Additionally, options market makers who delta-hedged into the decline may need to buy at the open as new gamma is priced in.
- **Data that tests it:** data/SOXL_1h_rth.csv (RTH hours only, so open/close per session is identifiable) or data/SOXL_30m_rth.csv
- **Sources:** https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs, https://www.marketwatch.com/investing/fund/soxl, https://finance.yahoo.com/news/soxl-13-6-billion-fund-145735009.html, https://robinhood.com/us/en/stocks/SOXL/
- **Caveats:** This rule relies on the mechanical daily reset of a 3x leveraged ETF — a well-known structural feature specific to leveraged ETFs. However, decay from the 3x multiplier means the fund can still lose money in choppy markets even with forced rebalancing. The effect is strongest in volatile up/down oscillating markets and may not hold in a sustained downtrend. SOXL's NAV was $40.12 as of 12/23/2026 per Direxion. The options market prices a ±11.9% move by 2026-12-31, indicating elevated volatility is expected.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested