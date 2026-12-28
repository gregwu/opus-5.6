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