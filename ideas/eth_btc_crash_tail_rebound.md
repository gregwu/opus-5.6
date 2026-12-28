# Idea card

- **Rule (ONE sentence):** When BTCUSDT's 24-hour rolling price change exceeds -10% on the hourly chart and ETHUSDT's 24-hour rolling price change is worse than BTC's by more than 5 percentage points (i.e. ETH underperformed BTC on a sharp drawdown), buy ETHUSDT at the open of the next hourly bar; sell at the open 24 hours later.
- **Rule name:** eth_btc_crash_tail_rebound
- **Shape:** snap-back
- **Who is forced to trade:** Leveraged long positions in ETH get liquidated harder than BTC when both crash because ETH is more volatile and often carries higher leverage multiples. When BTC stabilises after its -10%+ drawdown the forced liquidation cascade in ETH is exhausted and the remaining ETH longs are under-sold relative to BTC, creating a short-to-mid term mean-reversion. Cross-exchange market makers who hedge ETH/BTC pairs must also unwind their short ETH exposure once the pair ratio recovers.
- **Data that tests it:** data/ETHUSDT_1h.csv -- the BTC price data must be joined to the same hourly bars; if the ETHUSDT file does not contain a BTC price column, needs new data: BTCUSDT hourly price data merged to the ETHUSDT_1h.csv bars by timestamp.
- **Sources:** https://www.coindesk.com/markets/2026/12/24/bitcoin-coils-in-a-tight-triangle-after-its-plunge-from-usd60-000-here-s-what-happens-next (BTC's plunge from $60k to ~$50k and tight triangle formation), https://www.coindesk.com/markets/2026/12/26/bitcoin-s-santa-rally-reputation-is-mostly-a-myth-an-11-year-review-finds (BTC rebound with heavier trading and fewer orders near market price, indicating liquidity vacuum), https://www.coingecko.com/en/coins/ethereum (ETH price $1,597, whale swap of $300M for ETH), https://news.bitcoin.com/ (BTC ~$49,936, ETH ~$1,598).
- **Caveats:** The rule is conditional on having BTC price data on the same bars as ETHUSDT_1h.csv. If BTC data is not present, it needs new data. The -10% threshold targets the kind of drawdown seen in late December when BTC fell from $60k to $50k. The 24-hour hold window is designed to capture the ETH/BTC pair mean-reversion. This rule would not fire in slow grinds down -- only in sharp crashes where forced liquidations create the tail-rebound.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested