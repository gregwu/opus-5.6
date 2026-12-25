# Weekly review

Data: `data/demo_ETHUSDT_1h.csv` (simulated demo data if the name starts with demo_)
Exam from: 2026-11-01 · trials logged before this run: 0
Bandit: this week, work on: exits

## Rules on the exam

| Rule | Trades | t-stat | Luck bar | Verdict |
|---|---|---|---|---|
| trend50 | 146 | 1.45 | 3.00 | REJECT |
| snapback | 268 | -8.48 | 3.00 | REJECT |
| trend50_funding | 148 | 3.77 | 3.00 | PASS |

## Champion vs challengers

| Challenger | t | bar | gain t | DD chall / champ | Result |
|---|---|---|---|---|---|
| snapback | -8.48 | 3.00 | -6.18 | 69.3% / 13.9% | REJECTED |
| trend50_funding | 3.77 | 3.00 | 4.21 | 10.5% / 13.9% | PROMOTED |

The first honest run will reject almost everything. That's not a broken desk.
That's every bad strategy you'll never lose money on.
