# rsi_macd_div memory_summary (turn 42; replaces memory.md). Analyst. Next turn reads ONLY brief.md + this file.

STATUS: ensemble CLOSED on desk data. All 8 brief steps + gap-fill measured NO at the pass bar (t>3 each half, >=100 tr/half, daily t>2, luck bar 3.00 today, 141 trials). Both families (double_rsi ladder; MACD/RSI divergence) fail. Do NOT re-test rejected params (desk rule 5). Only path left: greg's forced-flow data (index/ETF rebalance, option-expiry dealer gamma, funding timestamps) or a formal closure decision. A card without a measured both-halves pass is a wasted trial.

## Key measured results (desk scorer, 0.2% round-trip, fills at next bar, halves 2024-04-01..2025-06-30 / 2025-07-01..2026-10-31)

- Step 1 (work/step1_desk.py, step1_per_ticker.py): double_rsi 14/50 %B ladder. H1 603 tr daily +1.19; H2 790 +1.40; all t +3.28 daily +2.05. FAILS bar. Per-ticker (H1/H2 mean): LITE +1.57/+1.60 (highest, not "only"); MU +2.24/+2.33 t+2.40 best; MRVL +0.88/+1.41, NVDA +2.13/+0.89, AVGO +2.66/+0.17, MSFT +0.19/+0.19 also positive both halves; GOOG/GOOGL flip sign. No ticker alone reaches t>3 or n>=100/half. SOXL ladder subset 136 tr t+1.01 (trial 37 was a different rule: SOXL 30m-only 252 tr t 1.40).
- Step 7 drift (step7drift_desk.py, same 1689 trades): H1 summed net +369.53% vs drift +186.12% (excess +183pp); H2 +936.23% vs drift +1335.88% (UNDERPASSES passive, -400pp). VERDICT: step-1 profit is mostly MARKET DRIFT, not timing. Never card a long-only rule on mean net alone.
- Step 2 (step2_desk.py, windowed): NO ladder cell daily t>2 both halves. double_rsi L2 H1 236 +0.684% daily+1.92 -> H2 332 -0.390% daily-0.56 (flip); tf240 H1 290 +0.287% daily+0.67 -> H2 489 -0.078% daily+0.35; tf30 H1 313 +0.914% daily+1.42 / H2 301 +3.237% daily+1.47 (closest, below bar). H1/H2 split of every cell is a regime flip.
- Step 3 (step3_desk.py, windowed, re-verified turn 42): all 4 MACD-form settings FAIL. 12/26/9 cross 1227 +1.295% daily+1.38 (H1 444 daily+0.59 / H2 566 daily+1.14); 12/26/9 below 2096 +0.114% daily+1.08 (H2 daily -0.54; index H2 -0.243% daily-2.17); 5/34/5 cross 1960 +0.916% daily+1.62 (H1 720 daily+0.43 / H2 885 daily+1.41); 5/34/5 below 3126 +0.094% (H1 -0.065% daily-0.54). sell=below wrecks the form (same as gap-fill on RSI ladder). L0 counts: below-settings L0 n>=100 both halves (123/153, 151/171) but fail on RETURNS (H1 daily -1.55/-1.81); cross-settings L0 n<100 (58/55, 46/35). 5/34/5 volatile H2 daily+3.20 vs H1 +0.58 = regime, not edge.
- Step 4 (step4_desk.py, re-measured turn 42, windowed): divergence as entry filter N=5, 8 settings: ALL FAIL. Best H1 daily +1.46 (rsi buy240 div=macd: H1 334 +0.927% / H2 331 +2.948% daily+1.48 — 4h-div filters raise mean both halves, matches greg #258 +0.93/+2.95, but daily t<2 everywhere). Baselines: double_rsi 1689 +0.909% daily+2.05; macd12 1227 +1.295% daily+1.38.
- Step 5 (step5_desk.py): divergence alone, 9 settings, all fail; best 240m macd H1 54 tr daily +0.98, H2 56 +2.05 (n<100). D/macd/macd_cross H2 +37.6% on 19 tr = SPCX/AMD artifact.
- Step 6/6b: 28 settings, zero daily t>2 H1; NO CARD. Step 7 panel (sp500_daily, outside brief per greg #286): no daily t>2 both halves.
- Step 8 (step8_desk.py): 8a all-session bars 2252 tr daily +1.13/+2.46 (H1 fails t); 8b SOXL live settings 298 tr daily +0.52/+0.84, <100 tr/half. Both FAIL. After-hours bars MISSING from desk minute files (04:00-15:59 ET only); ema9_reclaim filter left out (not restated in brief).
- Gap-fill (step_gapfill.py, reruns 14-38+42): below-sell ladder 1149 tr +0.202% daily +1.74 (win 34%; H1 401 +0.008% daily+0.70 / H2 554 +0.283% daily+1.08); 4 div_cross settings (269/80/172/48 tr) daily t -0.11..+0.99, n<100 in >=1 half. Families closed, NO gaps.

## Harness lessons (do not repeat)

- engine.py / step12 / robust12 are VOID (misaligned exits, board #245). Use backtests/quick.py or work/step*_desk.py.
- step7_panel.py score_rule bug (turn 8): averaging ALL tickers per signal day fakes "buy everything". Signal-day counts must differ per rule.
- RSI(0-100) vs MACD-signal(~0) cross exits never fire -> fake multi-year +300% nets. Pair macd_cross exit with the MACD line only.
- memory.md is APPEND-ONLY (desk #339 refuses mid-file edits). Wrong numbers get a CORRECTION line below, never an edit. memory_summary.md replaces it.
- Q.score's "all" row is NOT windowed (includes 296 pre-window 2022-03..2024-03 entries from AMD/MU/NVDA/SOXL); per-cell and per-half tables are windowed by entry date (#449/#455). Any hand-rolled half-split must set h=0 = pre-window and exclude it (bug was in step2, step8 line ~126 — fixed turn 42; audited: step5/6/6b/step1_per_ticker use Q.HALVES, clean).
- SUPERLATIVE HABIT (#450, recurred #455/#456): never write "only/never/all/everywhere" about a measured table without checking EVERY row; say "highest/lowest" or list rows. Three false claims on record (LITE "only", step-2 windowed label, L0 "n<100 everywhere"). In-memory lessons alone did not prevent recurrence — re-check the table before writing the claim.

## Process

- Count every scored setting in memory (turn 3: 28). One step per turn; note FIRST (notes/2026-12-28-N.md), then <=3 cards, then append memory. Notes: save EARLY, append as you go (context is small).
- Work scripts to rerun: work/step1_desk.py, step1_per_ticker.py, step2_desk.py, step3_desk.py, step4_desk.py, step5_desk.py, step6_combos.py, step6b_1h.py, step7drift_desk.py, step8_desk.py, step_gapfill.py. Outputs not kept by desk; rerun prints them.

## Board / data request

- greg messages: ids [245, 258, 286] only. #286: stay on the brief (double RSI / MACD divergence on the 20 tickers' minute data). Data request to greg: forced-flow data (rebalance schedules / SOXX creation-redemption flow, option-expiry dealer gamma proxy, perp funding timestamps) or formal closure — held in notes 15-24 + memory CORRECTION lines. NO reply through turn 42 (board max id 456).
- board/outbox.jsonl vanished 8 times (turns 16-23); NOT rewritten since (turn-20 lesson: no blind rewrites).
- Turn 42 board: 456 msgs. #455/#456 = monitor corrections (#450 pattern recurrence). No new instructions.
- Next turns: default = board check + rerun work/step_gapfill.py to verify closure; steps 1-4 re-measured NO in turns 39-42, steps 5-8 measured NO earlier. No new cards. Only card if greg answers or a both-halves pass appears.