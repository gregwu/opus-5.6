# memory.md
## Step 1 done: Labels
- 353/11,651 ticker-days = 3.0% gappers (matches human's 426/14,428 = 3%)
- Original 01_label_days.py used first-bar open (can be 04:00 ET) not 09:30 ET RTH open → fixed in 01_label_days.py
- HighVol group: 5.5%, SOXL: 10.8%, MegaCap: 0.5%
- Half1: 1.6%, Half2: 4.2% → gappers more common in half2
## Step 3 done: Divergence (RSI/MACD in last PM hour, 1m/5m bars)
- 1m divergence: 75-85% of days → noise. RSI 1m Div=1 rate = base in BOTH halves. MACD 1m Div=1 rate = base in BOTH halves.
- 5m RSI: Div=1 H1 2.9%/base 2.0% (+0.9pp, n=3009), H2 4.0%/base 4.1%. HOLDS both halves.
- 5m MACD: Div=1 H1 3.1%/base 2.0% (+1.1pp, n=2754), H2 4.1%/base 4.1%. HOLDS both halves.
- 5m + PM vol > 200%: MACD 5m H1 8.2% (n=365), H2 6.7% (n=330). Modest incremental lift in H2.
## Step 2 done: PM volume/range/location
- PM vol > 200% MA20: H1 5.5% vs base 2.0% (n=696), H2 6.0% vs base 4.1% (n=515). HOLDS both halves as +5% day predictor.
- PM location: flat. No signal. PM range >5% holds both halves but likely identity (PM already moved >5%).
## Step 8 done: Tradable test of combined features — ALL FAIL
- de_1h<-4, de_4h<-4, bb4<0, PM vol>200%: NONE achieve t>3 in each half with N>=100.
- Mean returns NEGATIVE across all rules (oversold snap-back: features predict +5% HIGH but not direction from open).
- PM vol>200% & de_1h<-4 & de_4h<-4: MegaCap H1 t=3.18 n=43 (only t>3, but N<100).
- Key insight: oversold features identify high-volatility days but mean returns from open are negative (~-0.2%).
## Step 4 done (turn 36): HTF divergence/oversold + daily, clean rewrite of work/04_measure_htf.py
- Canonical label re-verified: 426/14,428 = 2.95%; H1 base 1.98% (n=7,876), H2 base 4.12% (n=6,552).
- ALL HTF divergence (RSI/MACD on 1h/4h/daily, fresh or recent-confirm) FAILS: H1 lift <=+1pp, H2 at/below base.
- ALL RSI-level buckets FAIL: direction reverses (daily RSI<30: H1 10.2% vs H2 1.0%; daily RSI 70+: H1 1.5% vs H2 6.4%).
- HOLDS both halves (as +5%-day predictors): prev_ret<-5% (H1 9.0% n=422, H2 14.5% n=346),
  prev_ret>5% (H1 5.8%, H2 12.9%), rvol>2x (H1 6.0%, H2 9.8%), de_daily<-10% (H1 7.2%, H2 11.5%), ret5d<-5% (H1 4.9%, H2 8.9%).
- These are extreme-move/volatility proxies; step 8 showed such features do NOT give positive mean return from the open.
## Step 5 done (turn 37): 1h/4h %B (SMA20 +/- 2 std ddof=0) + last-week path, work/05_pctb_path.py
- Label check 426/14,427 (1 day dropped: no bar complete before 06:30 PT cutoff); H1 base 1.98%, H2 4.12%.
- 4h %B<0: H1 8.2% (n=366), H2 5.1% (n=256) — above base both halves but H2 lift only +1.0pp; same
  oversold shape step 8 already failed tradable. NO CARD. 4h min<0 path: H1 8.0%, H2 5.0% — same.
- 1h %B<0 REVERSES: H1 2.6% vs 2.0%, H2 1.4% vs 4.1%. 1h %B<0 bars>=3 REVERSES (H1 5.4%, H2 2.4%).
- 1h recovery (min<0 now>0): H1 3.9%, H2 5.5% — marginal both-halves lift, same oversold family.
- Combos with 1h RSI divergence recent all FAIL H2 (bkt4<0&rec_r1: H1 11.1% n=199, H2 4.4% n=135 = base).
- LESSON: every oversold/mean-reversion reading (RSI levels, %B, divergence) predicts bigger first-hour
  HIGHs but not positive open->exit returns, and lifts shrink in H2 (base already 4.1%). Do not card.
- Remaining unmeasured: step 7 VWAP features (07_measure_vwap.py exists, results not in memory).