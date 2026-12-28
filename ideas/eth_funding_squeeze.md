# Idea card

- **Rule (ONE sentence):** When ETHUSDT's 24-hour rolling average funding rate (read from ETHUSDT_1h_funding.csv) falls more than one standard deviation below its 30-day rolling median 24-hour average, buy ETHUSDT at the open of the next hour; sell at the open 24 hours later.

- **Rule name:** eth_funding_squeeze

- **Shape:** snap-back

- **Who is forced to trade:** Short sellers are paying the funding rate to hold their positions. When funding turns deeply negative, shorts are bleeding money on every 8-hour settlement. The forced buyer is the short position that can no longer afford the funding cost and must close by buying back ETH. CoinGlass reports funding rates on ETH futures and shows liquidation data reflecting these settlement flows (e.g., $13.72M in 24h liquidations where shorts captured 70% of liquidation proceeds, indicating heavy short-side stress).

- **Data that tests it:** ETHUSDT_1h_funding.csv (funding rate per bar), ETHUSDT_1h.csv (price bars for entry/exit)

- **Sources:** https://www.coinglass.com/currencies/ETH/futures (CoinGlass: ETH futures funding rate, open interest, and liquidation data); https://finance.yahoo.com/markets/crypto/articles/ethereum-etfs-just-posted-24-170029071.html (Yahoo Finance: context on how ETF flows and derivatives positioning affect ETH price)

- **Caveats:** This rule assumes the standard crypto 8-hour funding settlement cycle. The one-standard-deviation threshold is meant to catch the tail-end of funding stress, not moderate negative readings. ETH price around $1,591 with extreme fear sentiment (index 17 on Coinglass) suggests the market may already be crowded short. The rule tests on hourly bars but the signal itself uses a 24h rolling average so the signal is static for 24 hours.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested