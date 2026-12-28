# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT when its hourly close rises at least 3% above the prior bar's close AND the Binance 8-hour rolling funding rate is below -0.01%, hold for 12 hours or until funding turns positive, whichever is first.
- **Rule name:** eth_squeeze_snap
- **Shape:** snap-back (short-squeeze follow-through)
- **Who is forced to trade:** Short sellers who were liquidated during the spike are forced to buy back; market makers who hedged short must unwind; late longs chase momentum.
- **Data that tests it:** data/ETHUSDT_1h.csv for price bars, data/ETHUSDT_1h_funding.csv for funding rates
- **Sources:** https://tnfx.co/ether-leads-crypto-rebound-short-squeeze-sec-december-2026/ (ETH +10.62% on Dec 18 via short squeeze), https://www.kucoin.com/news/flash/bitcoin-etf-sees-281-7m-inflows-ethereum-etf-gains-36-4m-on-dec-24 (ETF flow context), https://coinmarketcap.com/ (market structure context)
- **Caveats:** The Dec 18 squeeze was +10.62%, much larger than the 3% trigger. A tighter trigger captures weaker squeezes but may have less forced-feeding. 3% is a reasonable floor for "liquidation event" without being the extreme case.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested