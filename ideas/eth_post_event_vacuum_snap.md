# Idea card

- **Rule (ONE sentence):** If ETHUSDT's 1-hour price closes above its open by more than 3% on a bar that is a US holiday or falls between 17:00-23:59 UTC on a Friday, buy at the open of the next RTH session (Sunday 20:00 UTC or Monday 00:00 UTC Binance open) and sell at the close of the 5th bar after entry.

- **Rule name:** eth_post_event_vacuum_snap

- **Shape:** snap-back

- **Who is forced to trade:** The forced trader is the liquidity provider in the thin post-holiday window. When a geopolitical de-escalation or macro shock causes a sharp move outside regular trading hours (as CoinDesk reported BTC +5% on Christmas Day when "re-escalation" risk was ruled out), market makers who priced the event leave thin order books because risk models have not yet updated. As regular-session liquidity returns, the first buyers face a liquidity vacuum — CoinDesk reported Kaiko data showing "heavier trading and fewer orders near the market price" during this exact type of post-event move. The snap-back occurs because the initial event-driven move is followed by profit-taking from the event-movers and re-entry from institutional desks that were sidelined during the holiday/thin window.

- **Data that tests it:** data/ETHUSDT_1h.csv (hourly bars — the signal bar must be identified by timestamp: US holiday between 00:00-23:59 UTC on Dec 25, or Friday 17:00-23:59 UTC). The next-bar open after the signal bar is the entry.

- **Sources:** https://www.coindesk.com/markets/2026/12/26/bitcoin-s-santa-rally-reputation-is-mostly-a-myth-an-11-year-review-finds (Kaiko data shows: "this week's rebound came with heavier trading and fewer orders near the market price" — describes liquidity vacuum); https://www.coindesk.com/markets/2026/12/25/bitcoin-climbs-toward-usd50-000-as-oil-slides-and-tech-stocks-bounce (CoinDesk Dec 25: "Bitcoin rose almost 5% over 24 hours to reach its highest level in two weeks after President Trump ruled out attacks on Iran in the immediate future" — the exact post-event move type the rule targets); https://www.coindesk.com/markets/2026/12/24/bitcoin-coils-in-a-tight-triangle-after-its-plunge-from-usd60-000-here-s-what-happens-next (CoinDesk Dec 24: pre-event tight triangle showing the consolidation before the breakout)

- **Caveats:** This rule targets the specific post-geopolitical-de-escalation event move type documented by CoinDesk on Dec 25, 2026. The 3% threshold targets sharp event moves — not routine volatility. The US holiday filter (Christmas Day, Dec 25) captures the thin-liquidity window where market maker models have not re-priced. The Friday 17:00-23:59 UTC window captures pre-weekend positioning moves that often reverse on Monday open. The 5-bar hold captures the snap-back profit-taking phase. This rule may only fire rarely (during actual geopolitical events on holidays or Friday nights), creating low sample size. ETHUSDT on Binance trades 24/7 so the "RTH" reference is to the bar immediately following the thin window.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested