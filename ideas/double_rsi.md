# Idea card

> Drafted 2026-12-25 from the rustish project's saved settings and code. Not coded yet unless the Rule name below is filled in.

- **Rule (ONE sentence):** Buy when RSI(14) crosses above RSI(50) on 30-minute bars (when the last daily bar's Bollinger %B is under 0.25) or 4-hour bars (otherwise); sell when RSI(14) is back under RSI(50) on the current %B's sell timeframe, from 4 hours (low %B) down to 30 minutes (%B above 1).
- **Rule name:** (once coded)
- **Shape:** trend
- **Who is forced to trade:** *Hypothesis (the rustish author's rule of thumb):* "easy buy, ride the trend, hard sell when %B is low; easy sell, hard buy when %B is high".
- **Data that tests it:** SOXL regular-hours 30-minute bars, data/SOXL_30m_rth.csv (resample to 1h, 2h and 4h; each day's last 30-minute close is its daily close for the daily %B)
- **Sources:** rustish `strategies/double_rsi.json`, `apps/server/src/double_rsi.rs`, `experiments/double_rsi` (where the defaults were swept).
- **Caveats:** The timeframe ladder was swept per ticker in rustish: the practice period is in-sample and only the exam is a fair test. Multi-timeframe: 1h/2h/4h bars are built from the 30-minute bars and a signal may only use CLOSED bars of each timeframe (the 4-hour value is known at the close of its last 30-minute bar, never earlier); the daily %B uses closed days only (yesterday's %B during today). Ticker: SOXL (rustish swept it per ticker; SOXL is the desk's intraday symbol). Data built by scripts/build_rth_bars.py from rustish's SIP minute cache: closes match data/SOXL_1h_rth.csv, volumes are SIP minute sums (lower than that file's).
- **Trial #:** pending
- **Skeptic verdict:** pending
