# Idea card

- **Rule (ONE sentence):** Buy SOXL on the first daily bar after the S&P 500 daily closes below its 50-day simple moving average when SOXL's daily price also closes below its own 50-day simple moving average (both indices confirmed); sell 5 trading days later at the close.
- **Rule name:** soxl_sp500_corr_momentum
- **Shape:** trend (momentum in same direction as the broad market)
- **Who is forced to trade:** SOXL is a 3x leveraged semiconductor ETF. When the S&P 500 breaks below its 50d MA and semiconductor stocks follow, index-fund rebalancing and risk-parity fund deleveraging force the sale of large-cap tech/semiconductor positions. The SPX data in data/sp500_daily.csv provides the broad-market signal. The 50d MA break is a well-known institutional risk-management trigger that forces systematic funds to reduce exposure, and the 3x leverage in SOXL amplifies these forced flows.
- **Data that tests it:** data/SOXL_SOXX_1d.csv for daily SOXL price and 50d SMA; data/sp500_daily.csv for SPX daily price and 50d SMA.
- **Sources:** https://www.tradingview.com/symbols/AMEX-SOXL/; https://finance.yahoo.com/quote/SOXL/; data/sp500_daily.csv reference
- **Caveats:** This rule exploits the high beta of SOXL relative to SPX. It assumes the SPX signal leads or coincides with the SOXL signal (which is plausible given the lag from 3x leverage recalibration at each bar close). Risk: a broad-market bounce may not be enough — individual semiconductor fundamentals (e.g. NVDA earnings, export controls) can override the SPX signal. Also, SOXL's daily reset means compounding decay erodes returns in choppy sideways markets, so the 5-day exit window is critical. The rule only trades in the same direction as SPX — no short side for now.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested