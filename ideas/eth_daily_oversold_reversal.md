# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT on the hourly bar following any UTC day where the price drop exceeds 4%, and close after 48 hours.
- **Rule name:** eth_daily_oversold_reversal
- **Shape:** snap-back
- **Who is forced to trade:** Traders with leveraged long positions face margin calls after a 4%+ daily drop, forcing liquidations that create a wash-out. After the forced selling completes, the market typically bounces as the remaining buyers perceive value at the lower price. This is amplified in extreme fear environments. CoinGlass reports ETH Fear & Greed at 17 (Extreme Fear) as of 2026-12-24, and ETH is down 46.21% year-to-date — deep drawdowns in bear markets often see sharp snap-backs from overextended selling.
- **Data that tests it:** data/ETHUSDT_1h.csv (hourly bars, from which daily open/close can be computed)
- **Sources:** https://www.coinglass.com/currencies/ETH/futures, https://www.coinglass.com/zh/currencies/ETH
- **Caveats:** ETH is in a severe downtrend (down 46% YTD, down 40% over 90 days), so 'oversold' bounces may be small and short-lived rather than trend reversals. The 4% threshold may fire frequently during sharp selloffs, producing whipsaw losses. The 48-hour hold period is arbitrary — the scout did not measure optimal duration. No stop-loss is built into the rule; a trailing stop or fixed stop would need to be designed by the Quant.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested