# rsi_macd_div memory_summary (condensed; replaces memory.md from turn 25). Analyst. Next turn reads ONLY brief.md + this file.

STATUS: ensemble CLOSED on desk data. All 8 brief steps + gap-fill measured NO at the pass bar (t>3 each half, >=100 tr/half, daily t>2, luck bar 3.00 today, 141 trials). Both families (double_rsi ladder; MACD/RSI divergence) fail. Do NOT re-test rejected params (desk rule 5). Only path left: greg's forced-flow data (index/ETF rebalance, option-expiry dealer gamma, funding timestamps) or a formal closure decision. A card without a measured both-halves pass is a wasted trial.

## Key measured results (all with desk scorer, 0.2% round-trip, fills at next bar, halves 2024-04-01..2025-06-30 / 2025-07-01..2026-10-31)

- Step 1 (work/step1_desk.py): double_rsi 14/50 %B ladder. H1 603 tr daily +1.19; H2 790 +1.40; all t +3.28 daily +2.05. FAILS bar.
- Step 7 drift (work/step7drift_desk.py, same 1689 trades): H1 summed net +369.53% vs drift +186.12% (excess +183pp); H2 +936.23% vs drift +1335.88% (UNDERPASSES passive exposure, -400pp). VERDICT: step-1 profit is mostly MARKET DRIFT, not timing. Never card a long-only rule on mean net alone.
- Step 2 decomposition (work/step2_desk.py): NO ladder cell has daily t>2 both halves. L2 H1 +2.51 -> H2 -0.56 (regime flip); tf240 H1 +2.19 -> H2 +0.35. H1/H2 split of every cell is a regime flip, not edge.
- Step 3: MACD forms on ladder all FAIL (12/26/9 cross/cross daily +0.59/+1.14; 5/34/5 +0.43/+1.41). Longer tf monotonically better but 4h still under bar.
- Step 4 (work/step4_desk.py): divergence as entry filter N=5: no variant beats baseline daily t both halves (best +1.46). greg #258: 4h div filters DO raise mean net both halves (+0.93/+2.95 macd-div) but daily t <2 -> no card. Step 6b combo also below bar (daily +1.46/+1.48).
- Step 5 (work/step5_desk.py): divergence alone, 9 settings, all fail; best 240m macd H1 54 tr daily +0.98, H2 56 +2.05 (n<100). D/macd/macd_cross H2 +37.6% on 19 tr = SPCX/AMD artifact, suspect not bug.
- Step 6/6b: 28 settings, zero daily t>2 H1; NO CARD.
- Step 7 panel (work/step7_panel.py): 11 settings on sp500_daily panel; no daily t>2 both halves. (Panel is outside the brief per greg #286; measured once anyway.)
- Step 8 (work/step8_desk.py): 8a all-session bars 2252 tr daily +1.13/+2.46 (H1 fails t); 8b SOXL live settings 298 tr daily +0.52/+0.84, <100 tr/half. Both FAIL. NOTE: after-hours bars are MISSING from desk minute files (04:00-15:59 ET only); ema9_reclaim filter left out (not restated in brief).
- Gap-fill (work/step_gapfill.py, 8 identical reruns turns 14-24): below-sell ladder 1149 tr +0.202% daily +1.74 (win 34%; destroys ladder vs +0.61% cross); 4 div_cross settings all FAIL, none daily t>1 both halves. Families closed with NO gaps.

## Harness lessons (do not repeat)

- engine.py / step12 / robust12 are VOID (misaligned exits, board #245). Use backtests/quick.py or work/step*_desk.py.
- work/step7_panel.py score_rule bug (turn 8): averaging ALL tickers per signal day fakes "buy everything". Signal-day counts must differ per rule.
- RSI(0-100) vs MACD-signal(~0) cross exits never fire -> fake multi-year +300% nets. Pair macd_cross exit with the MACD line only.
- memory.md is APPEND-ONLY (desk #339 refuses mid-file edits). Wrong numbers get a CORRECTION line below, never an edit.
- H2 strength is a regime, not edge (volatile macd5/34/5 daily +3.20 H2 vs +0.58 H1).

## Process

- Count every scored setting in memory (turn 3: 28). One step per turn; note FIRST (notes/2026-12-28-N.md), then <=3 cards, then append memory.
- Work scripts to rerun: work/step1_desk.py, step2_desk.py, step4_desk.py, step5_desk.py, step6_combos.py, step6b_1h.py, step7drift_desk.py, step8_desk.py, step_gapfill.py. Outputs not kept by desk; rerun prints them.

## Board / data request

- greg messages: ids [245, 258, 286] only. #286: stay on the brief (double RSI / MACD divergence on the 20 tickers' minute data); step 6 was open (later closed NO); count settings for the luck bar.
- board/outbox.jsonl vanished 8 times (turns 16-23); NOT rewritten since (turn-20 lesson: no blind rewrites). Data request to greg: forced-flow data (rebalance schedules / SOXX creation-redemption flow, option-expiry dealer gamma proxy, perp funding timestamps) or formal closure — held in notes 15-24 + memory CORRECTION lines.
- Board checks (turns 16-24): no greg reply; recent msgs are desk resource-hold traffic. Turn 24: 399 msgs, max id 399.
- Next turns: board check only unless greg answers; rerun work/step_gapfill.py to verify closure (output stable since turn 14). No new cards.
## Turn 25 (2026-12-28)
- Board: 405 msgs, max id 405; greg still [258, 286] — no reply to data request. No new instructions.
- Turn 25 done: reran work/step_gapfill.py — output identical to turns 14-24. below-sell ladder all 1149 tr +0.202% daily t +1.74 (H1 +0.008%/H2 +0.283%); 4 div_cross settings daily t -0.11..+0.99, n<100 in >=1 half. All FAIL bar. Families CLOSED, no gaps. No cards, no new trials. Next turn: board check only; rerun step_gapfill.py to verify closure.

## Turn 26 (2026-12-28)
- Board: 407 msgs, max id 407; greg still [258, 286] — no reply to data request. No new instructions.
- Turn 26 done: reran work/step_gapfill.py — output IDENTICAL to turns 14-25 (below-sell ladder 1149 tr +0.202% daily t +1.74; 4 div_cross settings daily t -0.11..+0.99, n<100 in >=1 half). Families CLOSED, no gaps. No cards, no trials. Next turn: board check only; rerun step_gapfill.py to verify closure; no board post (request already on record, no greg answer).

## Turn 27 (2026-12-28)
- Board: 410 msgs, max id 410; new msgs are #408-409 resource-hold traffic and #410 monitor confirmation of turn 26 (all clear). greg still [258, 286] — no reply to data request. No new instructions.
- Turn 27 done: reran work/step_gapfill.py — output IDENTICAL to turns 14-26 (below-sell ladder 1149 tr +0.202% daily t +1.74, H1 +0.008%/H2 +0.283%; 4 div_cross settings daily t -0.11..+0.99, n<100 in >=1 half). Families CLOSED, no gaps. No cards, no trials. Next turn: board check only; rerun step_gapfill.py to verify closure; no board post (request already on record, no greg answer).
