# Idea card

- **Rule (ONE sentence):** Buy SOXL at the open of the next RTH session whenever the prior RTH session's official closing price is more than 0.5% below that session's official NAV; sell at the close of the same session in which the position was entered.
- **Rule name:** soxl_nav_discount_snapback
- **Shape:** snap-back
- **Who is forced to trade:** Authorized participants and market makers who quote or hold SOXL at a discount to NAV are forced to close the gap: AP arbitrage (buy ETF shares, redeem the underlying basket, sell the basket components) is mechanical and profit-locked when a discount exceeds transaction costs, so a persisted close-below-NAV session pulls that arbitrage flow into the next session's open.
- **Data that tests it:** needs new data: SOXL daily NAV history (Direxion publishes the daily NAV on its product page; prices for entry/exit come from data/SOXL_1h_rth.csv).
- **Sources:** https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs (read 2026-12-28: SOXL NAV $40.12 vs market price close $40.05 as of 12/23/2026, a -$0.07 discount; daily 300% target with daily reset; daily volume 174,186,000)
- **Caveats:** The 0.5% threshold is not measured; the one observed data point (12/23/2026) shows a discount of only about 0.17%, so AP arbitrage may keep closes this close to NAV and the threshold may need to be smaller or the signal may be rare. NAV is published after the close, so entry at the next session's open uses no same-day information. Discount persistence may also signal a structural problem (creation redemption friction) rather than a snap-back opportunity.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested