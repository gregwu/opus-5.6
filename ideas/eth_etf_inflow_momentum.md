# Idea card

- **Rule (ONE sentence):** On any day an ETH spot or futures ETF shows a net inflow exceeding $10 million, buy ETHUSDT at the open of the next hourly bar after the inflow date and sell 72 hours later regardless of price.
- **Rule name:** eth_etf_inflow_momentum
- **Shape:** trend
- **Who is forced to trade:** ETF creation agents (arbitrageurs) must mechanically buy underlying ETH from the market to mint new shares when there is net inflow, creating sustained buy pressure over the following hours. Similarly, outflows force mechanical selling.
- **Data that tests it:** needs new data: daily ETH ETF net inflow/outflow data (Bloomberg, Farside Investors, or issuer filings for Grayscale, BlackRock iShares, Franklin, Wise, etc.)
- **Sources:** https://www.coinglass.com/currencies/ETH/etf (ETF net inflow page — shows +$36.4M inflow on 2026-12-24), https://www.coinglass.com/currencies/ETH/futures (broader ETH futures market context including $20.44B open interest)
- **Caveats:** ETF flow data is not currently in data/FILES.txt. ETH ETFs launched in the US in early 2024; the desk must obtain daily net flow data to test this. The $36.4M inflow on 2026-12-24 is one data point — the rule requires a multi-period test. Multiple ETFs contribute; aggregating across all US-listed ETH ETFs is ideal. The 72-hour hold window is arbitrary and will be the Coach's tuning parameter.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested