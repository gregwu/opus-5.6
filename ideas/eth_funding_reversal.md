# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT on the first hourly bar after an 8-hour funding period where the funding rate is more negative than the trailing 72-hour average; sell after 12 hours.
- **Rule name:** eth_funding_reversal
- **Shape:** snap-back
- **Who is forced to trade:** Traders in under-collateralized long positions who receive margin calls when negative funding compounds their losses — the forced long liquidation (selling ETH to raise margin, then the forced covering of remaining longs) and the mechanical short covering as shorts take profits as funding turns neutral. CoinGlass shows funding at 0.0051% (5.6% annualized) on 2026-12-24, up from the prior period's 0.0039%, indicating a funding normalization from a potentially more negative state. ETH Fear & Greed at 17 (Extreme Fear) suggests a funding rate reversal opportunity exists when the market is deeply oversold.
- **Data that tests it:** data/ETHUSDT_1h.csv (price bars), data/ETHUSDT_funding.csv or data/ETHUSDT_funding_raw.csv (8-hour funding rate data)
- **Sources:** https://www.coinglass.com/currencies/ETH/futures, https://www.coinglass.com/zh/currencies/ETH, https://www.coinperps.com/ethereum-perpetual-futures
- **Caveats:** Negative funding is relatively rare in crypto bull markets — it is most extreme during sharp selloffs. The rule is most effective when the market is in a clear downtrend with negative funding, then starts to stabilize. ETH Fear & Greed at 17 (Extreme Fear) as of 2026-12-24 provides the kind of oversold environment where negative funding snap-back should be strongest. The 8-hour funding window on Binance means the signal is relatively coarse — funding rate normalization can be slow.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested