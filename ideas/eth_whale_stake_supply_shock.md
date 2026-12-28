# Idea card

- **Rule (ONE sentence):** When ETHUSDT's hourly 24-hour rolling average volume exceeds 200% of its 72-hour rolling average volume AND the 24-hour price change is positive, buy ETHUSDT at the open of the next hourly bar and sell at the close of the 7th hourly bar after entry.
- **Rule name:** eth_whale_stake_supply_shock
- **Shape:** trend
- **Who is forced to trade:** When a large buyer (whale) purchases ETH on the open market and stakes it, the staked supply is removed from circulating float. In the immediate aftermath, the market must discover a new equilibrium with reduced available supply, creating sustained upward price pressure as remaining buyers compete for fewer liquid ETH. This is a one-sided forced dynamic: the whale is not selling into the buy pressure, and the staking lock-up prevents any sell-side response from that supply. The volume spike is the signal — a single large buyer moving the market at abnormal volume relative to recent norms. CoinGecko reported a whale swapping $300 million for ETH and staking 83% of the acquired ETH, illustrating this exact mechanic.
- **Data that tests it:** data/ETHUSDT_1h.csv (hourly price and volume bars). The 72-hour rolling average volume and 24-hour volume/price change are computed from prior bars only; entry is at the open of the next hourly bar after the signal.
- **Sources:** https://www.coingecko.com/en/coins/ethereum (CoinGecko: "Bitcoin Whale Swaps $300 Million for Ethereum, Staking 83% of Acquired ETH"), https://coinmarketcap.com/currencies/ethereum/ (ETH price data and volume metrics)
- **Caveats:** This rule targets supply-shock events signaled by volume spikes. The 200% threshold targets the kind of whale-sized order that removes meaningful circulating supply. The 7-hour hold window is designed to capture the initial supply-discovery phase; if the whale continues accumulating the rule should be re-fired. The staking lock-up period on Ethereum is 65536 epochs (~27 hours) minimum before unstaking, so the supply is removed for a meaningful period. If the whale sells the staked ETH after the lockup period, the rule's assumption breaks. Multiple whale events would be needed for statistical confidence.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested