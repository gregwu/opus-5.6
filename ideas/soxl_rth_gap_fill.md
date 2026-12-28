# Idea card

- **Rule (ONE sentence):** When SOXL opens Regular Trading Hours (RTH) higher than its previous close by more than 0.5% of the previous close price, buy at the RTH open and sell at the close of the last RTH hour; when lower by more than 0.5%, sell short.
- **Rule name:** soxl_rth_gap_fill
- **Shape:** snap-back
- **Who is forced to trade:** SOXL is a 3x daily-reset leveraged ETF tracking the PHLX Semiconductor Sector Index (SOX). When the underlying cash market closes and the semiconductor sector is up or down sharply, SOXL's pre-market order flow overshoots on the open because leveraged ETF traders chase the previous day's or overnight move. The daily reset mechanism means the leverage compounds only for one day, so the overshoot tends to partially fill within the same RTH session.
- **Data that tests it:** data/SOXL_1h_rth.csv
- **Sources:** https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs (SOXL product page — NAV, index tracking details, daily reset structure), https://www.tradingview.com/symbols/AMEX-SOXL/ (SOXL chart and structure info), https://x.com/ValueWithDavid/status/2136459519630729285 (Wells Fargo expects semiconductor industry to grow 42% in 2027 — context for sector strength)
- **Caveats:** SOXL's daily reset means it only tracks one day's 3x return — it does not maintain leverage across days. The 0.5% threshold on the open gap may need tuning by the Coach. The rule assumes the previous close price is available in SOXL_1h_rth.csv (typically the prior session's close). The data file is RTH-only so it only captures US market hours. Semiconductor sector concentration (NVDA dominates SOX weight) means the gap is often driven by a single name.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested