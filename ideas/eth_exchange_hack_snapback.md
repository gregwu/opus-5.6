# Idea card

- **Rule (ONE sentence):** After a publicly reported hack of a major crypto exchange (loss exceeding $50 million in USDC or cbBTC), if the affected exchange confirms within 48 hours that customer funds are safe and will cover all losses, buy ETHUSDT at the open of the next hourly bar after the confirmation; sell at the open 72 hours later.
- **Rule name:** eth_exchange_hack_snapback
- **Shape:** snap-back
- **Who is forced to trade:** Algorithmic risk models that reduce crypto portfolio exposure on exchange-hack news unwind their crypto shorts once the specific counterparty-risk event is contained (exchange covers losses, customer funds safe). Market makers who pull liquidity on hack news re-add it once the event is resolved. The attacker's automated sell-off of stolen assets (USDC, cbBTC) creates initial sell pressure across crypto; when the attacker's activity is traced, frozen by the exchange, or exhausted, the forced selling stops and the price recovers.
- **Data that tests it:** needs new data: exchange hack event markers (date, exchange name, loss amount, customer-safety status) joined to ETHUSDT_1h.csv bars by timestamp. No existing file contains hack-event annotations.
- **Sources:** https://www.coindesk.com/business/2026/12/25/coinbase-exploited-for-usd80-million (Coinbase exploited for more than $80 million through deposit-processing bug on Dec 25 2026, attacker stole USDC and cbBTC, customer funds unaffected, company covered losses), https://www.coindesk.com/ (general crypto market data during event window), https://news.bitcoin.com/ (broader crypto market context: BTC ~$49,936, ETH ~$1,598 on Dec 25-27).
- **Caveats:** This rule requires an external event file — hack announcements and exchange responses must be sourced and time-stamped, then joined to the ETH hourly bars. Only one such event (Coinbase, Dec 25 2026) has been identified in the research window so far; the rule will need a longer history of hack events to be meaningfully tested. The 48-hour confirmation window is the key filter — if the exchange does not confirm safety within that window, the rule does not fire. The 72-hour hold captures the typical unwind of forced selling.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested