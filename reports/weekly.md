# Weekly re-score

Run: 2026-12-26 13:00 UTC · exam from 2026-11-01 · trials logged after this run: 109

| Rule | Data | Practice trades / t | Exam trades / t | Bar | Verdict |
|---|---|---|---|---|---|
| trend50 | `data/ETHUSDT_1h.csv` | 1399 / -1.63 | 86 / -0.56 | 3.00 | REJECT |
| snapback | `data/ETHUSDT_1h.csv` | 1510 / -3.36 | 136 / -1.28 | 3.00 | REJECT |
| trend50_funding | `data/ETHUSDT_1h_funding.csv` | 1259 / -2.35 | 44 / -1.92 | 3.00 | REJECT |
| soxx200 | `data/SOXL_SOXX_1d.csv` | 105 / 2.63 | 1 / -1.00 | 3.00 | REJECT |
| fast_drop | `data/minute` | 11 / -15.45 | 29 / -2.33 | 3.00 | REJECT |

## Gate

- trend50_funding vs trend50: **REJECTED** · RE-SCORE weekly gate: t=-1.92 vs bar 3.00 FAIL; gain t=-0.66 FAIL; DD 18.9% vs 19.7% PASS

## Unassigned

None.

## Next

No rule passed both periods. The paper loop keeps the demo rule.
