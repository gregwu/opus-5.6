---
name: month_end
owner: greg
status: closed
lead: analyst
runs_per_day: 4
total_runs: 20
stop_after_rejects: 3
---
QUESTION: do S&P 500 stocks move predictably around month ends and month starts, because some money must move on a
calendar?

FORCED FLOWS: payroll contributions into retirement plans arrive around the turn of the month; balanced funds and
pensions rebalance at month and quarter ends, selling what rose; index and fund flows bunch on known dates. These are
scheduled, not chosen. Find and cite research on turn-of-month effects and month-end rebalancing yourself (web).

DATA ON THE DESK: data/sp500_daily.csv (daily panel; the rule gets wide frames, one column per ticker, plus admitted).
LIMIT: there is no bond data, so "rebalance when stocks beat bonds this month" can't be built: a card for it says
'needs new data: a daily Treasury or bond-index series' and waits for the human. The panel is survivor-biased (today's
members), state that in Caveats.

TEST IDEAS ONLY IF TIED TO THE CALENDAR: e.g. the last N and first M trading days of a month, quarter ends versus other
month ends, the month's winners versus losers into the month end. Don't drift into generic momentum or reversal rules.

NOT TRIED BEFORE on this desk.
