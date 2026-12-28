# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT at the open of the next hourly bar when BTC's 24-hour rolling price change exceeds +5% and ETH's 24-hour rolling price change is below BTC's by more than 15 percentage points (BTC outperformance gap); sell at the open of the 24th bar after the signal.

- **Rule name:** eth_btc_dominance_snap

- **Shape:** snap-back

- **Who is forced to trade:** When BTC rallies sharply and ETH lags dramatically, capital rotates first into BTC (the safe crypto bet) and then flows into ETH once the BTC move stabilizes — traders who missed the initial BTC rally reposition into the underperforming altcoin. This is the classic crypto risk-on sequence: BTC leads, ETH follows with a delay. Forced buyers include arbitrageurs who catch the ETH/BTC ratio at extreme lows and mean-reversion funds that target the pair. The rule capitalizes on the mechanical rotation flow rather than any fundamental catalyst for ETH itself. BTC dominance at 56% and rising (per CoinGlass) during the BTC rally phase means ETH is being sold relative to BTC, creating the divergence that the rule exploits.

- **Data that tests it:** data/ETHUSDT_1h.csv (hourly price bars — both ETH and BTC/USD prices are available; the BTC/USD reference price is used to compute BTC's price change relative to ETH's price change on the same bar). Note: if the ETHUSDT file does not contain a BTC price column, this rule needs new data: BTC/USD hourly price data joined to ETHUSDT_1h.csv bars.

- **Sources:** https://www.coinglass.com/zh/currencies/ETH (BTC dominance 56% and rising, 24h liquidations $57.2M with 58% shorts liquidated, Fear & Greed index 14 — showing BTC-led market structure), https://coinmarketcap.com/currencies/ethereum/ (ETH price context during the BTC rally period), https://www.coindesk.com/markets/2026/12/25/bitcoin-climbs-toward-usd50-000-as-oil-slides-and-tech-stocks-bounce (CoinDesk Dec 25: BTC climbed toward $50k on geopolitical de-escalation — the kind of BTC-led rally the rule targets), https://www.coindesk.com/markets/2026/12/24/bitcoin-coils-in-a-tight-triangle-after-its-plunge-from-usd60-000-here-s-what-happens-next (CoinDesk Dec 24: BTC's $60k plunge and recovery — showing the kind of volatile BTC moves that create ETH underperformance)

- **Caveats:** This rule requires BTC price data in the ETHUSDT data file. If the file only contains ETH/USDT and not a BTC column, the rule needs new data: joined BTC/USD + ETHUSDT hourly data. The 5% BTC rally threshold targets significant BTC moves where capital flight from altcoins is pronounced. The 15pp underperformance threshold targets the tail end of the divergence — by the time this fires, ETH has been left behind for 24 hours and the snap-back pressure is highest. The 24-hour hold window captures the typical rotation back into ETH. This rule may fire during both the BTC recovery leg and the BTC peak leg of a cycle, but the snap-back should occur regardless of the BTC trend direction because it targets the cross-asset flow gap, not BTC's absolute direction.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested