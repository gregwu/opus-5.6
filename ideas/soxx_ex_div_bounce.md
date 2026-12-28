# Idea card

- **Rule (ONE sentence):** Buy SOXX at the open of the next regular trading day after its ex-dividend date has passed and the close on ex-dividend day is at or below the open of that day (a down day on the ex-dividend date); hold until the close of the third regular trading day after the ex-dividend date, then sell.
- **Rule name:** soxx_ex_div_bounce
- **Shape:** snap-back
- **Who is forced to trade:** Short sellers who initiated positions ahead of the ex-dividend date (aiming to sell borrowed shares, pocket the dividend, and return shares cheaper) are forced to cover on the ex-dividend date or shortly after because their borrowed shares' dividend obligation must be paid. When the ex-dividend day closes weak, these shorts face mark-to-market losses from the overnight gap-down pricing and accelerate covering. Additionally, the iShares SOXX fund manager must rebalance the ETF's cash position after paying the dividend to the fund, creating mechanical buy pressure in the underlying holdings.
- **Data that tests it:** data/SOXL_SOXX_1d.csv (daily prices for SOXX), plus a separate dividend calendar listing the ex-dividend date. The ex-dividend date must be determined externally (e.g., Morningstar, Nasdaq, iShares factsheet) and joined to the daily bars by date.
- **Sources:** https://stockanalysis.com/etf/soxx/ (SOXX ex-dividend date Dec 15 2026, dividend $0.19809, pay date Dec 18 2026, SOXX price $141.76 Dec 24), https://www.morningstar.com/etfs/xnas/soxx/quote (SOXX fund details), https://www.ishares.com/us/products/239705/ishares-phlx-semiconductor-etf (iShares: SOXX factsheet, 30 holdings, NAV $141.69).
- **Caveats:** This rule fires on one specific day per year (the ex-dividend date) so sample size is extremely small — the annual ex-dividend window limits statistical power. The rule uses the ex-dividend date as a reference and fires on the NEXT trading day. If the ex-dividend day itself was down (close below open), the bounce is expected. Multiple years of ex-dividend data would be needed to build any statistical confidence. The SOXX 3-for-1 split on Nov 5 2026 means all pre-split prices must be adjusted.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested