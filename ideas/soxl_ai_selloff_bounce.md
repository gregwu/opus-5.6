# Idea card

- **Rule (ONE sentence):** Buy SOXL at the open of the first regular trading day after any day where SOXL's close is at least 5 percent below its 10-day simple moving average; hold for 3 trading days and sell at the open.

- **Rule name:** soxl_ai_selloff_bounce

- **Shape:** snap-back

- **Who is forced to trade:** AI-related technology sell-offs in December 2026 drove semiconductor stocks lower, with SOXL down 3.20% on December 24 alone. NVIDIA's credit rating cut by S&P on December 22 triggered algorithmic risk-model sells. SOXL is a 3x daily-leveraged ETF that resets exposure every day — this daily reset amplifies both the drop and any subsequent bounce. When leveraged ETFs like SOXL are oversold to 5%+ below their 10-day average, passive rebalancers, risk-parity funds, and momentum quants are forced to reduce leveraged exposure, which then gets unwound on the bounce as the oversold condition corrects. This creates a mechanical snap-back in the days following the overshoot.

- **Data that tests it:** SOXL_1h_rth (regular trading hours 1-hour bars) or SOXL_SOXX_1d (daily bars for the 10-day SMA calculation and 5% deviation signal).

- **Sources:** https://finance.yahoo.com/quote/SOXL/ (Yahoo Finance SOXL: "Chip weakness linked to an AI-related technology sell-off drove semiconductor exposure lower, with SOXL down 3.20% in the latest completed session on December 24"; NAV $38.80 on 12/26/2026, 52-week range 24.61-302.00, $16.8B AUM); https://finance.yahoo.com/markets/live/stock-market-today-tuesday-december-22-dow-sp-500-nasdaq-chip-stocks-090406995.html (S&P Global Ratings cut NVIDIA's credit rating, chip stocks lower); https://www.coindesk.com/markets/2026/12/25/bitcoin-climbs-toward-usd50-000-as-oil-slides-and-tech-stocks-bounce (tech stocks bounced after the credit-selloff event).

- **Caveats:** SOXL is a 3x daily-leveraged ETF, so the 5% deviation from the 10-day SMA is on the leveraged ETF itself (not the underlying index). The daily compounding effect means the relationship between SOXL's price and the underlying semiconductor index is non-linear, and the 10-day SMA captures the leveraged path. The 3-day hold is designed to capture the typical mean-reversion window after a leveraged ETF overshoot. The AI-selloff context means this pattern may behave differently in tech-specific downturns versus broad market corrections.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested