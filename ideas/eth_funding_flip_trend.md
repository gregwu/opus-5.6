# Idea card

- **Rule (ONE sentence):** Buy ETH on an hourly bar that closes above its 24-hour simple moving average when the 24-hour rolling funding rate turns from negative to positive (crosses above zero); hold for 12 hours and sell at the close of the 12th bar.
- **Rule name:** eth_funding_flip_trend
- **Shape:** trend (momentum following funding-rate regime change)
- **Who is forced to trade:** when funding flips from negative to positive, short-squeeze forces are triggered: shorts who accumulated during the negative-funding period are now bleeding as the price reverses and the funding obligation shifts against them. CoinGlass data shows balanced 24h liquidations at $3,437k long/short (50/50), meaning both sides are being flushed — a funding flip is the early signal that longs are winning the forced-trade battle and the trend is shifting up.
- **Data that tests it:** data/ETHUSDT_1h.csv for hourly close prices and 24h SMA; data/ETHUSDT_1h_funding.csv for rolling funding rates.
- **Sources:** https://www.coinglass.com/zh/currencies/ETH; https://coinmarketcap.com/currencies/ethereum/
- **Caveats:** The funding flip must be a regime change, not noise. If funding oscillates around zero for many bars, whipsaws will be frequent. The rule should only trigger after a sustained negative period (e.g. funding below zero for at least the previous 6 bars), and the flip must occur on a bar close — the entry decision must use only data before the bar. In a strong bear trend, the flip may be a dead-cat bounce.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested