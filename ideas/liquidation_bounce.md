# Idea card

- **Rule (ONE sentence):** Buy at the open of the bar immediately after any 1-hour bar in ETHUSDT where the bar's drop is at least 5 percent of its open and the bar's volume is at least 2.5× the 24-bar rolling average volume; sell 6 hours later at the open of the 6th bar after the signal.
- **Rule name:** liquidation_bounce
- **Shape:** snap-back
- **Who is forced to trade:** Liquidation engines on Binance close leveraged long positions automatically when mark price hits maintenance margins, creating a cascade of forced market sells on heavy volume; once the forced sellers are exhausted the price bounces sharply (Dec 5-6 ETH: -6.01% on 35.3B volume, next day +7.64%).
- **Data that tests it:** ETHUSDT 1h (Binance hourly klines) + ETHUSDT 1h_funding (to check crowding pre-event, optional filter).
- **Sources:** https://traderssecondbrain.com/guides/crypto-liquidation-statistics (biggest liquidation day of 2026 was Dec 4 at $3.67B); Yahoo Finance ETH-USD history (Dec 5 low $1,245.52 on volume 35.36B, Dec 6 close $1,431.27 from $1,327.89 open — a 7.6% bounce in one day); CoinGlass ETH page (24h liquidations $48.45M, shorts 64%).
- **Caveats:** The 5% drop threshold is high but necessary — normal 1-hour moves rarely hit 5%. A lower threshold may capture noise. The rule should be tested without peeking: the 24-bar volume average uses only closed bars before the signal bar.
- **Trial #:** not tested
- **Practice:** not tested
- **Exam (after 2026-11-01):** not tested
- **Skeptic verdict:** not tested