# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT on the next hourly bar when the prior calendar day's US spot ETH ETF net inflow (summed across all US spot ETH ETFs) is positive and exceeds $10 million; close the position exactly 24 hours later regardless of price.
- **Rule name:** eth_etf_flow_follow
- **Shape:** trend
- **Who is forced to trade:** Authorized Participants creating ETF shares must deliver ETH to the fund on the spot market; large creation flows force mechanical buying that propagates into the next bars.
- **Data that tests it:** needs new data: daily US spot ETH ETF net inflow/outflow records (e.g. from Coinglass/CoinGlass ETF tab or similar aggregator)
- **Sources:** https://www.coinglass.com/zh/currencies/ETH (shows +$36.4M ETF net inflow on 2026-12-24), https://www.coingecko.com/en/coins/ethereum (reports whale accumulation and Coinbase withdrawals as price catalyst)
- **Caveats:** ETF flow data is only available after the day ends (typically overnight), so the earliest signal bar is the next day's 00:00 UTC. This rule ignores days with no flow data (ETFs only publish on business days).
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested