# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT at market when the 8-hour rolling average of the Binance ETHUSDT funding rate exceeds +0.0050%, sell at market 72 hours later; if funding rate turns negative before 72 hours, close early at the next bar close.
- **Rule name:** eth_funding_momentum
- **Shape:** trend
- **Who is forced to trade:** Long-biased perpetual-futures traders who are willing to pay positive funding to hold leveraged ETH positions, signaling strong bullish leverage accumulation. When the rolling funding average exceeds +0.0050%, it indicates a sustained crowd of longs paying shorts — this momentum in positioning tends to precede continued price strength as new long orders enter and short sellers cover. The mechanism works through forced cover: as price rises on leveraged long positioning, short positions face margin calls, forcing buy-to-cover orders that amplify the trend. Open interest of $20B+ in ETH perpetuals means funding rate signals represent genuine positioning pressure.
- **Data that tests it:** data/ETHUSDT_1h.csv for price bars, data/ETHUSDT_funding.csv for funding rates. The 8-hour rolling average is computed from consecutive 8-hour funding settlements on Binance.
- **Sources:** https://www.sharpe.ai/funding-rates/ethereum, https://www.coinglass.com/currencies/ETH/futures, https://coinmarketcap.com/currencies/ethereum/
- **Caveats:** High positive funding can also signal a crowded long trade vulnerable to a long-squeeze reversal if a catalyst (e.g., macro shock, exchange failure) appears. This rule would lose in a prolonged downtrend where shorts consistently pay funding but price keeps falling (funding becomes a lagging indicator of capitulation rather than continuation). The 72-hour hold window spans 9 funding settlements — funding rate behavior in the middle of the hold window is the key risk. Bitcoin dominance at 56% and rising means capital may be rotating out of altcoins into BTC, weakening this signal.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested