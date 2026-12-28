# sp500_cross memory (turn 1)

- Step 1 done: benchmark = equal-weight admitted book, no cost, exam lock date<2026-11-01.
  H1 1999-01-04..2012-12-31: CAGR 9.27%, daily t 1.93, admitted 158->290. H2 2013-01-01..2026-10-31: CAGR 13.64%, daily t 3.11, admitted 291->497. (work/bench.py)
- Halves used (brief-fixed): H1 1999-2012, H2 2013..2026-10-31. Harness text's 2024-04..2025-06 / 2025-07..2026-10 halves noted but brief wins.
- Survivor bias: today's members only, no delistings; judge everything vs equal-weight admitted book, not zero.
- Data: 502 member tickers, 299,695 daily rows, 1999-01-04..2026-12-24 (filter <2026-11-01).
- Rejection study: 0/43 ideas clear t>3 even gross; best lab_regime_chop_rsi_pullback t 2.97. Expect small effects.
- Not allowed: parameter tweaks/filters of rejected ideas (12-1 mom, RSI(2), SMA 50/100/200, 5d reversal, month-end, index adds, rustish confluence/dip-bounce).
- Next step: step 2, 52-week-high quintiles (close/rolling 252 max), monthly rank, excess vs equal weight per half.
- Step 2 done (turn 2, re-stated): 52-week-high quintiles, Q1 (deep drawdown) beats EW both halves (+64.2 H1, +37.9 H2 bp/mo), best t 1.94/1.73 < 3, H2 not monotonic, opposite George-Hwang. No card. (work/q52.py)
- CORRECTION (turn 3): data line above "299,695 daily rows" is wrong; measured wc -l data/sp500_daily.csv = 2,996,968 lines (2,996,967 data rows). df.date.max() = 2026-10-30; NO rows after 2026-10-30 on this desk ("1999-01-04..2026-12-24" was brief text, not measured).
- Step 3 done: low-volatility quintiles (std of last 60 daily returns, monthly rank, hold 1 month, excess vs EW). H1 Q5 +55.2 bp/mo t 1.54; H2 Q5 +57.1 bp/mo t 2.37. Q1 lags (H1 -43.0, H2 -25.7). Both halves same direction: HIGH-vol beats EW (opposite of Frazzini-Pedersen / Ang et al.). Best t 2.37 < 3, H2 not monotonic (Q3->Q4 slight reversal). No card from step 3. (work/q60vol.py)
- Next step: step 4, MAX quintiles (largest one-day return of last 21 days), monthly rank, excess vs EW per half.