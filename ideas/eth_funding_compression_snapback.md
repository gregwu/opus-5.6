# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT on the hourly bar whose timestamp is at or after 00:00 UTC when the 24-hour rolling average funding rate at that bar is below the 90-day rolling average funding rate and the 24-hour price change from the previous bar is negative; hold for 48 hours then sell.
- **Rule name:** eth_funding_compression_snapback
- **Shape:** snap-back
- **Who is forced to trade:** When funding is compressed below its baseline (current ETH funding 0.0037% vs. baseline 0.01% per CoinGlass) while open interest is rising and price is falling, the market is crowded short. A small price bounce triggers margin calls and forced buying as leveraged shorts are liquidated by exchanges.
- **Data that tests it:** data/ETHUSDT_1h.csv and data/ETHUSDT_1h_funding.csv
- **Sources:** https://www.coinglass.com/zh/currencies/ETH (funding rate 0.0037%, baseline 0.01%, open interest $19.74B with +1.31% new short OI, 24h liquidations $57.2M with 58% shorts liquidated, Fear & Greed index 14 "Extreme Fear"), https://www.coingecko.com/en/coins/ethereum (reports "Ethereum Surges Past $1,600 Amidst Whale Accumulation and Coinbase Withdrawals")
- **Caveats:** The 90-day rolling average funding rate uses only past data so is known before the signal bar. Fear & Greed index is at 14 (Extreme Fear) as of the data pull, which historically is a rare state and has preceded mean-reversion bounces, but this historical claim was not measured on the desk's data.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested