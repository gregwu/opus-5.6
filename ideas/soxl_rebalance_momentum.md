# Idea card

- **Rule (ONE sentence):** Buy SOXL on the next regular trading session open when the prior session's RTH close was up more than 3% versus the prior session's RTH open; sell at the next RTH close.
- **Rule name:** soxl_rebalance_momentum
- **Shape:** trend
- **Who is forced to trade:** SOXL is a 3x daily leveraged ETF on the NYSE Semiconductor Index (Direxion). After a big positive session, the fund's AUM grows and the manager must buy more underlying semiconductor securities to restore the 3x daily exposure target; this creates mechanical follow-through buying.
- **Data that tests it:** data/SOXL_1h_rth.csv (RTH hourly bars provide RTH open/close)
- **Sources:** https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs (structure: daily 300% target, must rebalance daily; SOXL on NYSE Semiconductor Index), https://www.tradingview.com/symbols/AMEX-SOXL/ (SOXL tracks top 30 US-listed semiconductor names)
- **Caveats:** The 3x daily leverage means this rule captures the rebalance effect only for single-day moves; on subsequent days the compounding effect can reverse if the underlying index diverges. The 3% threshold is chosen to filter out normal daily noise and target days where leveraged fund rebalancing is material.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested