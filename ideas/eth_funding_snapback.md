# Idea card

- **Rule (ONE sentence):** When the ETH 8-hour funding rate turns negative (short traders pay long traders), buy ETHUSDT at the open of the next hourly bar and sell 24 hours later regardless of price.
- **Rule name:** eth_funding_snapback
- **Shape:** snap-back
- **Who is forced to trade:** Short traders who are bleeding funding payments are forced to close positions; when funding flips positive again the covering rally compounds. Additionally, liquidation cascades on over-leveraged shorts (recent 24h liquidations were 69% shorts per CoinGlass) accelerate the snap-back.
- **Data that tests it:** data/ETHUSDT_1h.csv and data/ETHUSDT_funding.csv
- **Sources:** https://www.coinglass.com/currencies/ETH/futures (funding rate, open interest, liquidation breakdown), https://finance.yahoo.com/markets/crypto/articles/ethereum-eth-weekly-forecast-high-151740000.html (ETH macro backdrop, PCE inflation, Fed rate hike pricing)
- **Caveats:** Funding rate is reported on CoinGlass aggregated across 30+ exchanges, not Binance-only; values may differ from the exchange's own funding file. The rule assumes funding data in ETHUSDT_funding.csv aligns closely enough. Negative funding episodes in bear markets (ETH down 67.7% from ATH) may not snap back reliably — the desk's exam period will test this.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested