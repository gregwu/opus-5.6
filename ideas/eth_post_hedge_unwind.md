# Idea card

- **Rule (ONE sentence):** After any ETH hourly bar whose absolute price range (high minus low divided by open) exceeds 5 percent, buy at the close of that bar and sell at the close 24 hours later.

- **Rule name:** eth_post_hedge_unwind

- **Shape:** snap-back

- **Who is forced to trade:** A 5%+ single-hour swing on ETH is almost always caused by a cascade of forced liquidations (over-leveraged longs or shorts getting wiped) or by a large options-market-maker delta-hedge unwind (e.g. the $10.6B Deribit expiry that forced BTC from $60K to $35K and back). Once the cascade finishes, the forced sellers are exhausted and the market-maker hedges have been rebalanced, creating a mechanical snap-back as the liquidation pressure dissipates. Market makers who profited from the wide spread re-stabilize price on the opposite side.

- **Data that tests it:** ETHUSDT_1h (hourly ETH/USDT bars with high/low/open/close)

- **Sources:** https://www.coindesk.com/markets/2026/12/23/bitcoin-traders-cling-to-hedges-down-to-usd35-000-as-usd10-6-billion-expiry-nears (Deribit options positioning forced hedging; BTC dropped to $35,000 with traders clinging to hedges down to that level as $10.6 billion expiry nearred); https://www.coindesk.com/markets/2026/12/26/bitcoin-s-santa-rally-reputation-is-mostly-a-myth-an-11-year-review-finds (Kaiko data: the rebound came with heavier trading and fewer orders near the market price, indicating a liquidity vacuum typical of post-liquidation price action); https://finance.yahoo.com/quote/BTC-USD/ (BTC: 24H +1.13%, 1M -16.54%, YTD -43.69%, showing the severe Q4 drawdown that generated repeated liquidation cascades)

- **Caveats:** A 5% hourly swing is extremely rare on ETH and may produce very few or zero signals on the available data. If the data is demo data with limited volatility, the rule may never fire. The 5% threshold was chosen to be conservative enough to capture only true cascade events (liquidations/options expiry) rather than normal volatility. ETH correlation with BTC during crypto-wide moves means the same forced-liquidation dynamics apply, but ETH's lower liquidity can make the snap-back more or less pronounced than BTC's.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested