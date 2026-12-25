# Idea card

> Card written after the fact on 2026-12-25 from the rule's docstring and `reports/trials.csv`; the original Scout notes were not saved. Unrecorded reasons are marked *hypothesis*.

- **Rule (ONE sentence):** Follow trend50, but stay flat while the funding rate is in its top 2% of the past 720 hours, or was there in the last 12 hours.
- **Rule name:** `trend50_funding`
- **Shape:** trend, with a crowding filter
- **Who is forced to trade:** Crowded leveraged longs paying extreme funding: when the move stalls they are liquidated or close, and price drops with them.
- **Data that tests it:** ETHUSDT 1h + Binance funding archive (funding published through 2026-11; December not yet available).
- **Sources:** The Coach's funding lesson, `.claude/skills/funding-filter/SKILL.md` ("crowded buyers got flushed").
- **Trial #:** 3 (demo, PASS), 5 (demo gate, PROMOTED), 8, 9 (gate), 14 (rescore of 8), 15 (gate rescore)
- **Practice:** t=-2.35 · trades not recorded · REJECT (trial 14)
- **Exam (after 2026-11-01):** t=-1.92 · 44 position changes · REJECT (trial 14); gate vs trend50 REJECTED (trial 15)
- **Skeptic verdict:** not recorded; real data overturned the demo PASS
