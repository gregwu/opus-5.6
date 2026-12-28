---
name: sp500_cross
owner: greg
status: open
lead: analyst
runs_per_day: none
total_runs: none
stop_after_rejects: none
focus: yes
---
QUESTION (greg, 2026-12-28): on S&P 500 daily data, which stocks, ranked across the index each day, beat the
equal-weight index over the next days or weeks, and does a long-only rule built on that beat it in BOTH halves?

FORCED FLOW to look for (find and cite research yourself, web; names to start from, check each claim):
  - anchoring at the 52-week high: buyers hesitate near it, so good news is priced slowly (George & Hwang 2004);
  - leverage-constrained buyers overpay for high-beta, high-volatility stocks, so low-volatility stocks earn more per
    unit of risk (Frazzini & Pedersen 2014, betting against beta; Ang, Hodrick, Xing & Zhang 2006);
  - lottery demand: the stocks with last month's biggest one-day jump are overbought (Bali, Cakici & Whitelaw 2011, MAX);
  - news days: a big overnight gap on heavy volume (an earnings-day proxy; the desk has no earnings dates) keeps
    drifting the same way (post-earnings drift, Bernard & Thomas 1989; high-volume return premium, Gervais, Kaniel &
    Mingelgrin 2001);
  - overnight vs intraday returns are traded by different clienteles; a stock's past overnight returns persist
    (Lou, Polk & Skouras 2019, "A tug of war").
A ranking with no such reason gets a weak prior. Most published anomalies shrink after publication and after costs
(McLean & Pontiff 2016; Novy-Marx & Velikov 2016): expect small effects.

DATA ON THE DESK: data/sp500_daily.csv (date, ticker, open, high, low, close, volume; 1999-01-04..2026-10-30 in your sandbox: practice rows only, the exam rows are kept out) and
data/sp500_members.csv (ticker, added: the date it joined the index). backtests/sweep.py panel(df, members()) turns them
into wide frames (one column per ticker: open, high, low, close, volume) plus `admitted` (True from the join date on).
SURVIVOR BIAS: the list is TODAY's members and the file has no delisted names, so every long-only rule looks too good,
worst in the early years. That is why everything is judged against the EQUAL-WEIGHT buy-and-hold of the same admitted
stocks, never against zero; say so in Caveats.
No sector, earnings, short-interest or fundamentals data: a card that needs them says 'needs new data: <what>' and waits.

HOW THE DESK SCORES A CARD (scripts/score_rule.py, panel mode): the rule returns a frame of 0/1 (long or flat; values
are clipped to 0..1, so no shorts), decided on the close of day t and held close t -> close t+1, equal weight across
the stocks held. No cost (greg, 2026-12-28). PASS = t > max(3, luck bar) on the whole practice history AND t of
(rule - equal weight) > 2 AND >= 100 entries; the scorer also reruns the rule on cut data and fails it if it peeks.

HALVES for your own measurements (fixed now): H1 1999-01-04..2012-12-31, H2 2013-01-01..2026-10-31. The exam starts
2026-11-01: never read a row from that date on (filter date < 2026-11-01 first, every script).

ONE STEP PER TURN: your context is small. Each turn takes the NEXT step below that memory.md does not mark done,
appends its numbers to a new note, and ends by writing in memory.md 'step N done' (or 'step N failed: why'). Never
start a second step in the same turn. Run work/ scripts, don't read them whole; print summary tables only.
  1. Benchmark: the equal-weight admitted book per half (CAGR, daily t, admitted count at the start and the end of
     each half). Every later number is against it.
  2. 52-week high: close / highest close of the last 252 days. Quintiles each month end (admitted stocks only), each
     held one month: per half, each quintile's monthly return minus equal weight (mean, t, months).
  3. Low volatility: standard deviation of the last 60 daily returns; same quintile table as step 2.
  4. MAX: the largest one-day return of the last 21 days; same quintile table.
  5. News-day drift: day t gap = open / prior close - 1 with volume >= 3x its 20-day average. For |gap| >= 3%, up vs
     down gaps: the return from close t to close t+5, t+10, t+20 minus equal weight over the same days (mean, t, count)
     per half. Note: the gap day's own return is NOT part of it (the rule can only buy at its close).
  6. Overnight momentum: sum of the last 21 days' overnight returns (open / prior close - 1); same quintile table.
  7. Pick at most TWO features that ranked monotonically and beat equal weight in BOTH halves; card ONE rule for each
     (long the best quintile, monthly or as in step 5), settings fixed in memory.md before the desk scores it. A card's
     Variants line may list at most 3 variants (each is one more trial).
  8. Combine the two only if both cards were scored and both beat equal weight in both halves; else stop and post the
     result to greg.
A quintile table that is not monotonic (Q1 < Q2 < ... or the reverse) is noise, however good its best quintile looks.

ALREADY TESTED, DO NOT REPEAT: 12-1 momentum (trials 24-25), RSI(2) dip (21-23), price vs SMA 50/100/200 (18-20),
weekly 5-day reversal in the top 100 and in all members (142-143), the month-end calendar (team month_end), index
additions (team index_adds), rustish's confluence and dip-bounce rules (85-90). Each failed against equal weight.

CARDS: Data that tests it: data/sp500_daily.csv. Agents cannot write reports/trials.csv: the desk logs each scored card.
