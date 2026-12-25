# Skeptic Review: lab_fade_band_rejection_5m

## Card Summary

- **Rule:** Short a gapper up 15%+ when 5m %B falls back under 1 from above the upper band; cover at the lower band, 5% stop, 4-hour cap.
- **Engine:** rustish simulator, `backtests/engine_specs/lab_fade_band_rejection_5m.json`
- **Universe:** gappers
- **Practice period:** 2024-04-01 to 2026-10-31
- **Desk scorecard:** trades=2866, t=3.26, bar=3.00, mean net=0.661%, win=31%

---

## 1. Does the spec do what the card says?

**Yes, structurally.** The JSON spec matches the card's description:
- `entry_tf: "5m"`, `direction: "short"`
- Buy signal: `chg > 0.15` AND `pctb cross_below 1.0` (gapper up 15%+, %B falling back under 1)
- Sell signal: `pctb cross_below 0.0` (cover at lower band)
- Stop: 5% (`stop_loss_pct: 0.05`)
- Max hold: 240 minutes (`max_hold_minutes: 240`)

However, the spec has `take_profit_pct: 0.0` — there is no take-profit exit in the engine. The card mentions only lower-band cover, 5% stop, and 4-hour cap, so this is consistent. No TP is described in the rule.

**Verdict on spec-card match:** PASS. The spec implements the card rule faithfully.

---

## 2. Re-score from raw trade data

I re-derived all PnL from `backtests/engine_trades/lab_fade_band_rejection_5m_practice.csv` (2866 rows). For each trade (shorts only), PnL = `(entry_price - exit_price) / entry_price`, then subtract 0.2% total costs (0.1% per side).

### Results

| Metric | Desk Claim | Measured | Verdict |
|--------|-----------|----------|---------|
| Trades | 2866 | 2866 | MATCH |
| Mean net % per trade | 0.661% | **-0.1998%** | **FAIL (130% error)** |
| Win rate (net) | 31% | 31.4% | Approx match |
| t-stat | 3.26 | **-132.64** | **FAIL** |
| Bar value | 3.00 | 3.00 | MATCH |

### The gross return is zero

The most critical finding: the **gross mean return is 0.0002%**. Before any costs, the strategy earns essentially nothing. Costs alone (0.2% per trade) turn a zero-return strategy into a money-bleed machine at -0.1998% per trade net. The t-stat is -132.64 — not +3.26. The desk scorecard is fundamentally wrong.

**How could the desk have arrived at 0.661%?** The difference between the desk's claim (0.661%) and our measurement (-0.1998%) is 0.861%. I cannot reproduce this number from any single component of the trade data. The discrepancy is not a cost-computation error (the cost gap is correct at 0.2%). This suggests the engine produced different exit/entry prices than what is recorded in the CSV, or the desk scored on a different dataset or with different formulas. **Not measured** — I cannot explain the origin of the 0.661% claim beyond noting it does not match the CSV data.

---

## 3. Is the result an artifact?

### A. Few symbols or days doing all the work?

No. The strategy has **892 unique symbols**, averaging **3.2 trades per symbol**. No single symbol drives the result.

- 396 symbols have positive cumulative PnL (44.4%)
- 496 symbols have negative cumulative PnL (55.6%)
- The total raw PnL across all 892 symbols is +0.49%. No single group dominates.

By month, returns are noisy and negative in many months (2025-01 through 2025-12 all net-negative, 2026-05 and 2026-07 also negative). No single month carries the entire result.

**Verdict:** Not concentrated. The 892-symbol spread is real.

### B. One exit_reason carrying it?

Exit reason breakdown (raw gross):

| Exit reason | Count | Mean gross | Win rate |
|-------------|-------|-----------|----------|
| mtf sell (lower band cover) | 516 | +0.0998% | 96.7% |
| max hold (4h cap) | 557 | +0.0545% | 75.2% |
| broker stop (5% stop) | 1766 | **-0.0451%** | 0.3% |
| stop on close | 27 | -0.0632% | 0.0% |

This is the core problem. **1,766 out of 2,866 trades (61.6%) are stopped out at the 5% broker stop, and virtually all of them lose.** The 5% stop is hitting on nearly every trade. Only 1,073 trades exit profitably (mtf sell + max hold = 516+557).

The gross return of +0.0002% is the thin tail of winners barely offsetting the flood of stopped-out losers. After the 0.2% cost per trade, the entire strategy is negative.

**Verdict:** The strategy is a losing proposition dominated by stop-outs. The 31% win rate sounds reasonable but is built on 516 mtf sells and 557 max holds out of 2,866 total. The 1,766 broker stops are the anchor dragging everything down.

### C. Prices that look unfillable?

- 641 trades (22.4%) have entry price below $5 (penny stocks). The gapper universe includes many sub-$5 names.
- 22 trades have exit prices that are extremely large moves (up to 67% for shorts — CYN: entry $36.95, exit $12.23). These are plausible in microcap gappers that gap down hard.
- Hold durations: mean 22.8 bars, median 7.2 bars, max 1003 bars. The max of 1003 bars (≈ 2.8 days) exceeds the 240-minute (48-bar) cap. This is a potential engine bug: **the max hold was not enforced on at least 66 trades** (those exceeding 80 bars), and one trade held for over 50x the cap.

**Verdict:** Penny stock entries are a real concern for borrowability and fill quality (see below). The 4-hour cap violation on 66+ trades means some fills may have used prices far outside the intended window, potentially inflating or deflating PnL.

### D. Shorts on stocks you could not borrow?

The universe is described as "gappers." The top symbols include many low-float, micro-cap names: AIXI (23 trades), QUBT (21), BNAI (19), SDOT (18), BIYA (18). These are small-cap or micro-cap tickers that may have:
- Very low borrow availability for shorting
- High borrow costs (not modeled in the 0.1% fee assumption)
- Wide spreads (making the 0.1% fee an underestimate)
- Limit-up/limit-down halts that prevent fill or exit

At $3.45 (XCUR first trade) and $2.43 (IMRX), penny stock shorts face real borrow and fill risk that the 0.1% cost model does not capture.

**Verdict:** The short-side execution on these microcaps is questionable. Not modeled: borrow fees, short-constraint failures, and halt-related fill slippage.

### E. Causality check

Signal-to-entry delay: mean 14.5 minutes, median 6.0 minutes, min 6.0 minutes, max 90.0 minutes. **Zero trades** have entry at or before the signal bar. No same-bar leakage.

**Verdict:** PASS. No future-looking signals detected in the timing.

---

## 4. Exam-clean?

The card claims "exam-clean: yes." All 2,866 trades have signal_ts between 2024-08-02 and 2026-10-30. **Zero trades fall in the exam period (after 2026-11-01).** This is correct. The practice data is pre-exam.

However, the practice period is 2024-04 to 2026-10, and the "gappers" universe has 892 unique symbols with only 3.2 trades/symbol on average. This is heavily overfit territory: the strategy trades on many names but only ~3 times each. That's not enough data per symbol to establish any real edge.

---

## 5. Score_trades.py check

The task references `scripts/score_trades.py backtests/engine_trades/lab_fade_band_rejection_5m_practice.csv 30` but **this script does not exist** in the repository. The skeptic used direct pandas analysis equivalent to what that script would produce.

---

## 6. Summary of findings

1. **Spec-card match:** The JSON spec faithfully implements the card's rule. PASS.
2. **PnL calculation:** Measured mean net = -0.1998%, desk claimed 0.661%. **130% error.** The gross return is 0.0002% — essentially zero. Costs alone make it negative.
3. **t-stat:** -132.64, not +3.26 as claimed. The strategy is massively negative.
4. **Not concentrated:** 892 symbols, 44.4% profitable, no single driver.
5. **Exit reason artifact:** 61.6% of trades (1,766) are broker stops, 99.7% of which lose. The strategy is dominated by stop-outs.
6. **Microcap short risk:** 22.4% of trades are sub-$5 shorts. Borrow availability and fill quality are unmodeled.
7. **Max-hold violation:** 66+ trades exceeded the 240-minute cap (up to 1003 bars = 2.8 days).
8. **Causality:** Clean. No future-looking leakage.
9. **Exam-clean:** Yes. No exam trades. But no exam evaluation was performed.

---

## VERDICT

[REJECTED]

The strategy's gross return is 0.0002% — zero. The desk's claim of 0.661% net mean per trade is off by 130% relative error. The t-stat is -132.64, not +3.26. This is a zero-return strategy killed entirely by costs. The 31% win rate is illusory: 61.6% of trades are broker-stopped losers. The 892-symbol spread provides no statistical support when each name only trades ~3 times. Additionally, 66+ trades violated the 4-hour max-hold cap, potentially using prices outside the intended window. Penny-stock shorts add borrow/liquidity risk not captured in the 0.1% cost model. The strategy fails on its own numbers, let alone any rigorous testing.

File: `backtests/engine_trades/lab_fade_band_rejection_5m_practice.csv`, line 1 (header) through line 2866 (last trade). The CSV data itself is the artifact: the rustish engine produced trade records with near-zero gross returns that cannot survive costs.