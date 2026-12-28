# Idea card

- **Rule (ONE sentence):** Buy SOXL at the open of the next RTH session when the prior session's SOXS share volume was at least 50% of that session's SOXL share volume; sell at the close of the same RTH session in which the position was entered.
- **Rule name:** soxs_crowded_short_ratio
- **Shape:** snap-back
- **Who is forced to trade:** Holders of SOXS (the -3x inverse fund) and its market makers. Heavy SOXS turnover means short exposure is crowded; SOXS must rebalance daily to -300%, so rising shorts and their hedging create mechanical buy-SOXL-equivalent... precisely: on down days SOXS dealers hedge by buying the underlying index, and when the short book is large any stabilization forces covering/buying pressure on the semiconductor names SOXL tracks. A high SOXS/SOXL volume ratio marks sessions where that inverse-side flow is largest.
- **Data that tests it:** needs new data: daily SOXS share volume and price history (Direxion publishes daily volume per fund; SOXL side available from data/SOXL_1h_rth.csv).
- **Sources:** https://www.direxion.com/product/daily-semiconductor-bull-bear-3x-etfs (read 2026-12-28: as of 12/23/2026 SOXL daily volume 174,186,000 shares vs SOXS 91,981,000 shares — a ~53% ratio on that observed day; both funds rebalance daily to +/-300% of the NYSE Semiconductor Index)
- **Caveats:** The 50% threshold is anchored to a single observed day (12/23/2026, ~53%) and is not measured as predictive; it may be routine rather than extreme. The ratio is computed from volumes published after the close, so entry is next RTH open. Causality is assumed (crowded short -> snap-back), not measured. Requires a new SOXS volume history file to backtest.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested