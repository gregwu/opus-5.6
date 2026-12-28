# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT when the 24-hour rolling sum of net exchange outflows (as measured by daily or 12-hour intervals of net withdrawal volume from major exchanges) is positive and exceeds the 30-day rolling average of that sum by two standard deviations; sell after 72 hours at the open.

- **Rule name:** bitmine_supply_squeeze

- **Shape:** trend

- **Who is forced to trade:** Large entities accumulating ETH and removing it from exchanges (like BitMine's 6.1M ETH accumulation, representing 5% of total supply, with 85% staked) reduce the circulating supply available for trading. When supply on exchanges drops sharply relative to recent history, buyers who want to acquire ETH must bid up the price to find sellers — this is a supply-squeeze mechanic, not a demand surge. The forced buyer is any trader or fund needing to fill an order book that encounters thinner exchange order books.

- **Data that tests it:** ETHUSDT 1h (price bars) — the rule's signal uses exchange flow data which is NOT currently available in data/FILES.txt. The rule needs: needs new data: exchange inflow/outflow data for ETH (e.g., from CoinGlass, CryptoQuant, or similar). The price side of the rule uses ETHUSDT 1h bars for the entry bar's close, the rolling calculations, and the 72-hour hold.

- **Sources:** https://www.tradingview.com/symbols/ETHUSD/ (TradingView, key facts: "BitMine accumulated more than 6.1 million ETH, about 5% of total supply, and placed around 85% of its reserve in staking."); https://www.coingecko.com/en/coins/ethereum (CoinGecko: "Ethereum Surges Past $1,600 Amidst Whale Accumulation and Coinbase Withdrawals", 9 sources cited).

- **Caveats:** This rule requires new data that is not currently available in the desk's data directory. The idea is based on a real observed event (BitMine's accumulation) but the exact timing and magnitude of the supply squeeze cannot be tested without exchange flow data. The 2-standard-deviation threshold is intended to catch extreme supply-removal events similar to BitMine's. The 72-hour hold reflects the typical duration for a supply shock to propagate through price.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested