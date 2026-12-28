# Idea card

- **Rule (ONE sentence):** Buy ETH on an hourly bar that closes below its 200-hour simple moving average when the CoinGlass Fear & Greed index for ETH is at or below 20 (Extreme Fear); sell exactly 48 hours later.
- **Rule name:** eth_extreme_fear_snap_back
- **Shape:** snap-back (mean-reversion from oversold panic)
- **Who is forced to trade:** panic retail sellers are forced to liquidate long positions when leverage hits liquidation thresholds; the balanced 50/50 long/short liquidation split on CoinGlass ($3,437k 24h) shows equal flush on both sides — when price is far below the 200h MA and fear is extreme, the forced selling is exhausted and price snaps back.
- **Data that tests it:** data/ETHUSDT_1h.csv for price and 200h MA; data/ETHUSDT_1h_funding.csv for funding rate; data/ETHUSDT_funding_raw.csv. Fear & Greed data: needs new data: ETH Fear & Greed index time series (CoinGlass source: coinglass.com/currencies/ETH/indicators).
- **Sources:** https://www.coinglass.com/zh/currencies/ETH; https://coinmarketcap.com/currencies/ethereum/; https://www.coingecko.com/en/coins/ethereum; https://www.coindesk.com/price/ethereum
- **Caveats:** This is a contrarian snap-back rule. It works only in a broader downtrend when the 200h MA is above price — the rule filters for that. A flat 200h MA means no trend to revert from. The Extreme Fear reading is a snapshot; the rule tests whether the reading at bar close predicts the next 48h. Also, funding at 7.4% annualized is slightly positive, suggesting longs still pay shorts — if funding spikes negative during panic, the snap-back thesis weakens.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested