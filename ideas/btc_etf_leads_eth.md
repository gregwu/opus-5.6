# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT at the open of the first hourly bar on a business day (Mon-Fri, 00:00-23:00 UTC) when the prior calendar day's BTC US spot ETF net inflow exceeds $200 million AND the prior day's ETH US spot ETF net flow is below $5 million or is negative; sell at the open of the 24th bar after the signal.

- **Rule name:** btc_etf_leads_eth

- **Shape:** trend

- **Who is forced to trade:** Bitcoin ETF Authorized Participants must deliver BTC on the day the creation event is confirmed — they sell BTC on the spot market. Meanwhile, ETH ETF Authorized Participants have not yet received inflow orders (the ETH ETF inflow signal is weak or negative), so no ETH buying force exists. Within the next 24 hours, the ETF arbitrage chain propagates: BTC ETF market makers hedge their BTC delivery obligation by selling BTC, which lowers BTC price slightly and makes ETH relatively cheaper in the ETH/BTC pair. ETH ETF creation flows then follow (as they did on Dec 24 when BTC ETF saw $281.7M inflow but ETH ETF only saw $36.4M concentrated in Grayscale), and ETH ETF market makers must buy ETH on the spot. This delayed forced buying drives ETH up on the signal bar and continues into the next bars as the ETF creation settlement lags.

- **Data that tests it:** needs new data: daily BTC US spot ETF net inflow data and daily ETH US spot ETF net inflow data (e.g. from Coinglass ETF tab or Farside Investors). ETHUSDT 1h price bars (ETHUSDT_1h.csv) for the entry and exit bars.

- **Sources:** https://www.kucoin.com/news/flash/bitcoin-etf-sees-281-7m-inflows-ethereum-etf-gains-36-4m-on-dec-24 (BTC ETF $281.7M inflow on Dec 24 — IBIT $135.7M + FBTC $140.8M; ETH ETF only $36.4M from Grayscale); https://www.coinglass.com/currencies/ETH/etf (Coinglass ETF tab showing daily ETH ETF net inflow/outflow); https://finance.yahoo.com/markets/crypto/articles/ethereum-hits-2-week-high-095945093.html (Ethereum hit 2-week high as ETF inflows returned)

- **Caveats:** This rule requires new data — daily ETF flow records for both BTC and ETH. The $200M BTC inflow threshold targets extreme single-day inflow events (like Dec 24) rather than routine flows. The $5M ETH inflow filter captures the moment when BTC inflow materially outpaces ETH inflow, creating the cross-asset opportunity. The 24-hour hold window captures the period when ETH ETF creation flows catch up. Business-day filter is needed because ETF flows only publish on business days. The rule does not fire on weekends or US holidays.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested