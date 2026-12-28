# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT at market on the hourly bar that closes when the Crypto Fear & Greed Index is at or below 20 and the ETH funding rate (8h, Binance) is negative; sell at market 48 hours later.
- **Rule name:** eth_extreme_fear_snapback
- **Shape:** snap-back
- **Who is forced to trade:** Over-leveraged short traders caught in a panic-driven downtrend are liquidated, forcing market buys that create a mean-reversion bounce. The Fear & Greed Index at extreme fear levels correlates with overcrowded short positions, while negative funding rates confirm shorts are paying longs, signaling the crowded side. A sharp reversion tends to follow as forced liquidations exhaust and stop-losses on shorts trigger.
- **Data that tests it:** data/demo_ETHUSDT_1h.csv or data/ETHUSDT_1h.csv for price bars, data/ETHUSDT_funding.csv for funding rates. Fear & Greed Index must be sourced externally each bar and joined as a lookup table.
- **Sources:** https://primexbt.com/news/crypto-fear-greed-index-rises-to-15-but-stays-in-extreme-fear/, https://primexbt.com/news/crypto-liquidation-cascades-have-wiped-out-19-billion-in-a-single-day-and-2026-k/, https://www.coinglass.com/currencies/ETH/futures, https://coinmarketcap.com/currencies/ethereum/
- **Caveats:** Fear & Greed Index is published daily by alternative.me — resolution to hourly requires interpolation or nearest-previous value. This has not been stress-tested against the 2026 liquidation cascade events that repeatedly wiped $B+. If the downtrend persists for weeks (Fear & Greed stuck below 20), the snap-back entry could suffer repeated losses. The lesson.md fast-stop rule (if no +0.02x move in 2 bars, stop at -0.03x) may apply.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested