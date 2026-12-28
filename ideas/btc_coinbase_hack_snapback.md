# Idea card

- **Rule (ONE sentence):** Buy ETHUSDT at the open of the first 1-hour bar after any 1-hour bar where the bar's volume is at least 5x the 48-bar rolling average volume AND the bar's price drop is at least 2 percent; sell 24 hours later at the open of the 24th bar after the signal bar.

- **Rule name:** btc_coinbase_hack_snapback

- **Shape:** snap-back

- **Who is forced to trade:** When a major exchange hack is reported (Coinbase exploited for $80 million on Dec 25, 2026 via a deposit-processing bug, attacker took USDC and cbBTC), panic selling hits crypto markets. However, once the market realizes the hack did not affect exchange solvency or customer funds (Coinbase confirmed customer funds unaffected), forced sellers exit their panic positions while short-sellers who front-ran the news cover. This creates a mechanical snap-back as the false-supply-shock fear dissipates. ETHUSDT on Binance is the most liquid venue for this flow and typically sees the sharpest volume spikes during panic bars.

- **Data that tests it:** ETHUSDT 1h (Binance hourly klines for entry bar detection via volume + price drop), ETHUSDT_1h_funding (to confirm funding conditions were not already extremely skewed pre-signal, optional filter).

- **Sources:** https://www.coindesk.com/business/2026/12/25/coinbase-exploited-for-usd80-million (CoinDesk, Dec 25, 2026: "Coinbase exploited for more than $80 million through deposit-processing bug ... An attacker found a bug at the crypto exchange, and helped themselves to USDC and cbBTC. Customer funds were unaffected"); https://www.coindesk.com/ (CoinDesk homepage, Dec 25, 2026 — shows BTC at $48,777 and ETH at $1,554 on the day of the report).

- **Caveats:** This is an event-pattern rule: the 5x volume + 2% drop threshold is calibrated to catch the panic bar that follows major exchange hack news. The specific hack event on Dec 25, 2026 is the motivating example, but the rule targets the pattern, not that specific date. The 24-hour hold window targets the typical snap-back after panic dissipates. Customer-funds-unaffected confirmations are key: if a hack does affect solvency, this snap-back may not occur. The rule may fire on non-hack panic events too (e.g., liquidation cascades), which is both a feature and a limitation.

- **Trial #:** not tested

- **Practice:** not tested

- **Exam (after 2026-11-01):** not tested

- **Skeptic verdict:** not tested