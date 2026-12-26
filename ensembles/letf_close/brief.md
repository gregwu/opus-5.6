---
name: letf_close
owner: greg
status: closed
lead: analyst
runs_per_day: 4
total_runs: 20
stop_after_rejects: 3
---
QUESTION: does SOXL's last half hour keep moving the way the day has moved, because leveraged ETFs must rebalance into
the close, and is that move big enough to pay 0.2% round-trip costs?

FORCED FLOW: a 3x ETF must buy after its index rises during the day and sell after it falls, to reset its leverage, and
does most of it near the close. Research on leveraged-ETF rebalancing and on intraday momentum (the first half hour
predicting the last) describes this. Find and cite it yourself (web).

DATA ON THE DESK: data/SOXL_30m_rth.csv (UTC bar starts, 13 regular-hours bars a day, 2022-03 on; in your sandbox it
stops before 2026-11-01). The last bar of a day is the 15:30-16:00 ET bar. Early-close days (13:00 ET) have fewer bars:
detect them, don't assume 13.

MEASURE FIRST: the last bar's return by the size and sign of the day's move up to 15:30, in both halves of the practice
period, against 0.2% costs. Only big days can pay; say how many there are. If no bucket clears costs in both halves,
write that in memory and propose nothing.

NOT TRIED BEFORE on this desk (soxx200 was a daily trend rule; double_rsi a multi-timeframe RSI rule).
