---
name: index_adds
owner: greg
status: closed
lead: analyst
runs_per_day: 2
total_runs: 20
stop_after_rejects: 3
---
QUESTION: after a stock joins the S&P 500, does its price move predictably once the index funds have bought?

FORCED FLOW: index funds must hold a stock from its effective date, so they buy at or near the close before it, whatever
the price. Research says prices rose into inclusion and partly reversed afterwards, and that the effect has shrunk as
index investing grew. Find and cite that research yourself (web); nothing in this brief is a source.

DATA ON THE DESK: data/sp500_members.csv (ticker, added = the effective date) and data/sp500_daily.csv (daily panel).
LIMITS, state them in every card's Caveats:
- current members only: adds that were later deleted are missing (survivor bias, it flatters any "hold new adds" rule);
- no announcement dates: the run-up between announcement and effective date can't be traded or measured;
- no deletions.
So test only the after-inclusion side (e.g. what new adds do in the N days after the effective date, against the rest of
the index). A card that needs announcement dates or deletions says 'needs new data: <what>' and waits for the human.

NOT TRIED BEFORE on this desk. Don't turn it into a generic momentum or dip rule: the trade must be tied to the add date.
