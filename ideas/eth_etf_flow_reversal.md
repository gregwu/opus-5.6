# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT when the cumulative net outflow of spot Ethereum ETFs reverses — i.e., the sum of the previous 5 trading days' ETF outflows is negative and the current day's net flow turns positive — hold for 5 trading days, then exit.
- **Rule name:** eth_etf_flow_reversal
- **Shape:** trend (flow reversal trend)
- **Who is forced to trade:** ETF market makers who have been selling ETH to satisfy redemptions must now buy back when inflows resume; Grayscale ETHE holders who have been rolling out of ETHE stop the selling pressure; arbitrageurs front-run the flow reversal.
- **Data that tests it:** data/ETHUSDT_1h.csv for price; ETF flow data is qualitative — rule captures the mechanical signal of a 5-day outflow streak followed by a positive day, which maps to market-maker re-hedging
- **Sources:** https://www.tradingview.com/news/binance_news:47877ed1a094b:0-spot-ethereum-etfs-record-155-million-net-outflow-for-14th-consecutive-day/ (14 consecutive days of $155M outflows on Dec 3), https://www.kucoin.com/news/flash/bitcoin-etf-sees-281-7m-inflows-ethereum-etf-gains-36-4m-on-dec-24 (Dec 24: $36.4M inflow, all Grayscale — first positive in days), https://finance.yahoo.com/markets/crypto/articles/ethereum-hits-2-week-high-095945093.html (Ethereum hits 2-week high as ETF inflows return)
- **Caveats:** ETF flow data is external — the rule tests the price response to the flow reversal event without requiring flow data in the backtest. The 5-day streak captures the majority of outflow periods; 14-day streaks (like the one ending Dec 24) are also valid. The 5-day hold window covers the typical time for flow-driven re-hedging to complete.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested