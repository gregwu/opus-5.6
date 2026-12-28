# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT at the open of the first 1-hour bar after any day where Bitcoin's daily close is above its daily open AND Bitcoin's daily gain is at least 3 percent following a prior 7-day period where Bitcoin's total decline was at least 15 percent; sell 48 hours later at the open of the 48th bar.

- **Rule name:** btc_geopolitical_rally

- **Shape:** snap-back

- **Who is forced to trade:** Geopolitical de-escalation news (e.g., Trump ruled out attacks on Iran on Dec 25, 2026, which triggered a broad risk-asset rally with Bitcoin up almost 5% in 24 hours and crypto following) flows first into BTC then into ETH. Traders who shorted risk assets or covered risk shorts during the geopolitical spike are forced to re-establish long exposure in crypto once the threat de-escalates. Short-covering and risk-on reallocation create a forced bid. ETH trails BTC's bounce but follows on the next bars as cross-asset momentum flows rotate from Bitcoin into Ethereum.

- **Data that tests it:** ETHUSDT 1h (price bars for entry/exit timing), ETHUSDT_funding (to confirm funding wasn't already extremely positive pre-signal, optional filter), needs new data: BTCUSDT 1h or daily price bars to calculate the BTC geometric signal. If BTCUSDT data is not available, the rule says: needs new data: BTCUSDT daily price data to detect geopolitical-bounce conditions on Bitcoin.

- **Sources:** https://www.coindesk.com/markets/2026/12/25/bitcoin-climbs-toward-usd50-000-as-oil-slides-and-tech-stocks-bounce (CoinDesk, Dec 25, 2026: "Bitcoin rose almost 5% over 24 hours to reach its highest level in two weeks after President Trump ruled out attacks on Iran in the immediate future"); https://www.coindesk.com/markets/2026/12/24/bitcoin-coils-in-a-tight-triangle-after-its-plunge-from-usd60-000-here-s-what-happens-next (CoinDesk, Dec 24, 2026: "Bitcoin coils in a 'tight triangle' after its plunge from $60,000" — BTC dropped ~20% from ~$60k to ~$48k); https://finance.yahoo.com/quote/BTC-USD/ (BTC 52-week range 40,863.93 - 97,860.60, current ~$49k); https://finance.yahoo.com/quote/SOXL/ (tech stocks bounced alongside crypto on Dec 25 after AI-selloff).

- **Caveats:** This rule requires Bitcoin price data which may not be in the desk's data directory. ETH may not perfectly mirror BTC's cross-asset rally — cross-asset flows depend on ETH/BTC ratio dynamics. The 48-hour hold captures the initial re-risking wave; it may not capture follow-through if the geopolitical rally extends. The 15% drop over 7 days and 3% daily gain thresholds aim to catch the specific pattern of a geopolitical selloff followed by de-escalation, not just any crypto bounce. The rule is event-specific: it targets the macro-risk-on repositioning after fear events.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested