# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT at the open of the first hourly bar of the next UTC day when the prior calendar day had a positive US spot ETH ETF net inflow AND ETHUSDT closed that day below its open; sell at the open 48 hours later.
- **Rule name:** eth_etf_absorption_divergence
- **Shape:** snap-back
- **Who is forced to trade:** Authorized participants on creation days are forced buyers: when ETF share demand exceeds supply, APs must buy ETH on the spot market to mint new shares regardless of intraday direction. A day of positive ETF flows combined with a falling close means that mechanical creation buying absorbed the day's selling pressure; the sellers are exhausted against a constant flow bid, and the price is the side that gives.
- **Data that tests it:** needs new data: daily US spot ETH ETF net inflow records (e.g. CoinGlass ETF tab or Farside/SoSoValue); price side from data/ETHUSDT_1h.csv.
- **Sources:** https://news.google.com/rss/search?q=Ethereum+ETH+liquidation+OR+funding+OR+ETF&hl=en-US&gl=US&ceid=US:en (feed read 2026-12-28; items: FXStreet "Ethereum Price Forecast: ETH correction extends below $1,500 despite spot ETF inflows", 22 Dec 2026; TradingNEWS "ETH-USD ($1,477) $1,698 Upside Target on Third ETF Inflow and Bitmine Buying Halt", 22 Dec 2026; CoinGlass "Ethereum On-Chain | ETH Exchange Balance & Whale Transfers", 24 Dec 2026)
- **Caveats:** This is the mirror of the existing eth_etf_flow_follow card (which buys on inflow regardless of price direction): here the divergence (flow up, price down) is the signal, and the bet is that absorbed selling reverses. ETF flow data only publishes after the day ends, so entry is next day 00:00 UTC at the earliest. Whether absorption actually precedes reversion is not measured on this desk's data. Low-frequency signal (depends on flow calendar).
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested