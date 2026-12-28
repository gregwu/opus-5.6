# Idea card

- **Rule (ONE sentence):** Sell ETHUSDT when the 24-hour price change exceeds the 90th percentile of the last 336 hours of 24-hour changes (two-week lookback) and the 4-hour volume is above 1.5x the 48-hour average volume, and close the position 48 hours after entry.
- **Rule name:** eth_volume_exhaustion
- **Shape:** snap-back
- **Who is forced to trade:** Late buyers chasing a momentum spike who get trapped when the move exhausts. High volume at extreme price moves is a hallmark of capitulation / exhaustion where the last wave of momentum traders piles in. Market makers who sold into the strength must hedge back. Options expiry events (e.g. the $10.6B Dec expiry on Deribit) can amplify this as hedging unwinds.
- **Data that tests it:** data/ETHUSDT_1h.csv (for price and volume to compute the 24-hour change and volume metrics)
- **Sources:** https://www.coindesk.com/markets/2026/12/26/bitcoin-s-santa-rally-reputation-is-mostly-a-myth-an-11-year-review-finds (showing "heavier trading and fewer orders near the market price" during rebounds - illiquid moves that exhaust), https://www.coindesk.com/markets/2026/12/23/bitcoin-traders-cling-to-hedges-down-to-usd35-000-as-usd10-6-billion-expiry-nears (showing options expiry as a catalyst for forced positioning)
- **Caveats:** The 90th percentile and volume ratio use data strictly before the signal bar. The rule is for shorting the exhaustion of up-moves; a symmetric long version for down-moves is a different idea. ETH at ~$1,586 with BTC recovering from $35K to $50K shows these big moves happen.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested