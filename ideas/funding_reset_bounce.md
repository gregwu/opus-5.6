# Idea card

- **Rule (ONE sentence):** Buy at the open of the first 1-hour bar after ETHUSDT's funding rate has been negative for 12 consecutive hours, with the bar's close above its 15-bar simple moving average; sell 12 hours later at the open.
- **Rule name:** funding_reset_bounce
- **Shape:** snap-back
- **Who is forced to trade:** When funding stays negative for many consecutive hours, short traders pay the funding fee each 8-hour reset cycle; after 12+ hours the accumulated funding cost forces a portion of shorts to close (cover), creating a short squeeze that pushes price up. This is distinct from the liquidation_bounce rule — it targets the forced-covering from funding payments, not liquidation cascades.
- **Data that tests it:** ETHUSDT 1h (Binance hourly klines) + ETHUSDT 1h_funding (funding rate per 8h epoch, can be interpolated to 1h bars).
- **Sources:** https://www.coinglass.com/zh/currencies/ETH (current funding rate −0.0006%, annualized −0.7%, "shorts pay longs"); Binance funding mechanism (funding resets every 8 hours; persistent negative funding accumulates costs for shorts).
- **Caveats:** The funding rate data is published per 8-hour epoch; the 12-hour consecutive negative check means waiting for at least 2 full funding epochs to be negative plus 1 hour to bridge. The 15-bar SMA close-above condition filters for entries where price is already starting to recover (not buying a falling knife). This rule is specifically about funding-driven forced covering, not general mean reversion.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested