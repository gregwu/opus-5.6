# Why the ideas fail: rejection study

Generated 2026-12-27 05:02 PT by scripts/rejection_study.py from 43 ideas' practice trade lists (80883 trades). Practice period only; no exam data. Measured, not forecast.

## Findings

- 0 of 43 ideas clear t > 3 even with NO costs (0 at the desk's 0.20%): the ideas have no edge before costs; cheaper costs would not rescue them.
- 13 of 43 make money before costs; 3 make more than the 0.20% round trip. Median idea: -0.032% per trade before costs, median hold 64 min.
- gappers: 15 ideas traded only 2644 distinct symbol-days (median 6 ideas on the same one): they are one sample tested many ways, so another idea on the same events adds little.
- liquid: 23 ideas traded only 11976 distinct symbol-days (median 3 ideas on the same one): they are one sample tested many ways, so another idea on the same events adds little.
- Exit 'broker stop' ends 22204 trades (27%) at -2.85% after a median 6 min: stops that fire within minutes sit inside the normal noise of what is traded.
- Longs -0.042% (t -3.8), shorts +0.033% (t 0.4) per trade before costs.
- Best entry window: gappers 09:45-10:00 at +0.174% (t 1.2, 3372 trades) — still noise-level.
- Closest: lab_regime_chop_rsi_pullback (liquid) +0.286% before costs, t 2.97 with no costs, 0.90 after them, 468 trades.

## Ideas passing t > 3 at each round-trip cost

| cost | ideas passing |
|---|---|
| 0.00% | 0 |
| 0.05% | 0 |
| 0.10% | 0 |
| 0.20% | 0 |

## By universe (pooled trades, before costs)

| universe | trades | gross_pct | t_gross | win |
|---|---|---|---|---|
| SOXL | 1222 | -0.090 | -0.97 | 44% |
| gappers | 30474 | -0.027 | -0.72 | 32% |
| liquid | 49187 | -0.035 | -6.01 | 46% |

## Exit reasons (pooled)

| exit | trades | gross_pct | hold_median_min |
|---|---|---|---|
| mtf sell | 29209 | +0.37 | 31 |
| broker stop | 22204 | -2.85 | 6 |
| max hold | 18256 | +1.53 | 150 |
| take profit | 4644 | +4.53 | 15 |
| flat at close | 3338 | +0.56 | 309 |
| upper_bb_touch | 1832 | +0.68 | 13 |
| catastrophic_stop | 784 | -3.16 | 31 |
| upper_bb_macd_ha | 533 | +0.43 | 18 |
| uptrend_ema_cross | 77 | +0.49 | 219 |
| uptrend_ema_stretch | 6 | +5.51 | 6 |

## Entry time of day (pooled, before costs)

| universe | tod | trades | gross_pct | t_gross |
|---|---|---|---|---|
| SOXL | 09:30-09:35 | 139 | +0.221 | 0.59 |
| SOXL | 09:35-09:45 | 49 | -0.901 | -1.83 |
| SOXL | 09:45-10:00 | 74 | -0.250 | -0.64 |
| SOXL | 10:00-10:30 | 135 | +0.310 | 0.90 |
| SOXL | 10:30-11:30 | 197 | -0.296 | -1.26 |
| SOXL | 11:30-13:00 | 236 | -0.407 | -1.99 |
| SOXL | 13:00-15:00 | 253 | +0.078 | 0.45 |
| SOXL | 15:00-16:00 | 139 | +0.102 | 0.71 |
| gappers | 09:30-09:35 | 4847 | -0.050 | -0.37 |
| gappers | 09:35-09:45 | 3127 | +0.137 | 0.90 |
| gappers | 09:45-10:00 | 3372 | +0.174 | 1.24 |
| gappers | 10:00-10:30 | 3753 | -0.262 | -2.68 |
| gappers | 10:30-11:30 | 5321 | +0.005 | 0.07 |
| gappers | 11:30-13:00 | 5667 | -0.037 | -0.70 |
| gappers | 13:00-15:00 | 4359 | -0.094 | -1.79 |
| gappers | 15:00-16:00 | 28 | -0.645 | -2.26 |
| liquid | 09:30-09:35 | 4087 | +0.000 | 0.01 |
| liquid | 09:35-09:45 | 8750 | -0.064 | -4.28 |
| liquid | 09:45-10:00 | 4916 | -0.018 | -0.87 |
| liquid | 10:00-10:30 | 6484 | -0.012 | -0.70 |
| liquid | 10:30-11:30 | 9872 | -0.028 | -2.26 |
| liquid | 11:30-13:00 | 8686 | -0.038 | -3.40 |
| liquid | 13:00-15:00 | 5669 | -0.066 | -5.61 |
| liquid | 15:00-16:00 | 723 | -0.060 | -1.78 |

## By year (pooled, before costs)

| universe | year | trades | gross_pct | t_gross |
|---|---|---|---|---|
| SOXL | 2024 | 328 | -0.191 | -1.20 |
| SOXL | 2025 | 486 | -0.072 | -0.54 |
| SOXL | 2026 | 408 | -0.031 | -0.16 |
| gappers | 2024 | 7630 | -0.109 | -1.51 |
| gappers | 2025 | 12291 | +0.120 | 2.02 |
| gappers | 2026 | 10553 | -0.138 | -2.18 |
| liquid | 2024 | 14572 | -0.052 | -4.74 |
| liquid | 2025 | 18721 | -0.053 | -5.78 |
| liquid | 2026 | 15894 | +0.000 | 0.05 |

## Every idea (sorted by t with no costs)

| idea | universe | trades | gross_pct | net_pct | t@0.00% | t@0.05% | t@0.20% | t_day_gross | win | avg_win_pct | avg_loss_pct | hold_median_min | top_exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lab_regime_chop_rsi_pullback | liquid | 468 | +0.286 | +0.086 | 2.97 | 2.45 | 0.90 | 3.00 | 50% | +1.72 | -1.12 | 125 | mtf sell 75% |
| lab_idea_anti_extension_mean_entry | liquid | 1764 | +0.060 | -0.140 | 1.79 | 0.30 | -4.16 | 0.51 | 41% | +1.45 | -0.90 | 128 | max hold 41% |
| lab_regime_chop_pctb_pullback | liquid | 839 | +0.100 | -0.100 | 1.66 | 0.84 | -1.65 | 2.76 | 48% | +1.25 | -0.94 | 94 | mtf sell 74% |
| lab_idea_ema50_loss_trend_break_short | gappers | 121 | +0.668 | +0.468 | 1.57 | 1.45 | 1.10 | 1.29 | 45% | +5.21 | -3.12 | 8 | broker stop 45% |
| lab_idea_daily_fan_rsi_reset_long | gappers | 55 | +1.197 | +0.997 | 1.33 | 1.28 | 1.11 | 1.33 | 33% | +9.41 | -2.80 | 2 | broker stop 69% |
| lab_idea_gap_cap_flush_reclaim_5m | gappers | 436 | +0.115 | -0.085 | 1.04 | 0.59 | -0.77 | 1.16 | 41% | +2.61 | -1.59 | 28 | broker stop 51% |
| lab_idea_fan_spread_shallow_dip_long | gappers | 1644 | +0.045 | -0.155 | 0.48 | -0.05 | -1.64 | 1.71 | 31% | +5.10 | -2.18 | 15 | broker stop 66% |
| lab_fade_below_open_1m | gappers | 1888 | +0.121 | -0.079 | 0.47 | 0.27 | -0.30 | 1.24 | 35% | +13.01 | -6.79 | 84 | broker stop 59% |
| lab_idea_spread_exhaustion_mean_revert_s | gappers | 1705 | +0.040 | -0.160 | 0.32 | -0.08 | -1.28 | 3.04 | 41% | +5.70 | -3.89 | 15 | broker stop 53% |
| lab_fade_first_red_5m_imp | gappers | 1507 | +0.079 | -0.121 | 0.30 | 0.11 | -0.45 | 1.78 | 32% | +12.47 | -5.71 | 52 | broker stop 64% |
| lab_idea_no_daily_trend_hod_sweep_short | gappers | 445 | +0.042 | -0.158 | 0.19 | -0.04 | -0.73 | 1.02 | 39% | +5.20 | -3.30 | 7 | broker stop 60% |
| lab_mtf_trend_pullback | SOXL | 154 | +0.043 | -0.157 | 0.18 | -0.03 | -0.64 | 2.16 | 41% | +2.71 | -1.81 | 64 | mtf sell 52% |
| lab_no_break_no_entry | gappers | 7006 | +0.004 | -0.196 | 0.05 | -0.57 | -2.41 | 0.12 | 32% | +4.43 | -2.05 | 8 | mtf sell 46% |
| lab_gap_first_pullback_imp | gappers | 1997 | -0.003 | -0.203 | -0.04 | -0.69 | -2.61 | -1.01 | 32% | +3.80 | -1.77 | 3 | broker stop 55% |
| lab_idea_rc_no_chase_first_pullback | liquid | 592 | -0.005 | -0.205 | -0.13 | -1.32 | -4.87 | 0.70 | 39% | +0.96 | -0.61 | 90 | mtf sell 47% |
| lab_idea_rc_orb_upper_band_break | liquid | 2450 | -0.005 | -0.205 | -0.17 | -1.91 | -7.14 | -2.44 | 43% | +1.18 | -0.91 | 175 | max hold 48% |
| lab_idea_orb_rvol_band_push | liquid | 993 | -0.008 | -0.208 | -0.22 | -1.65 | -5.94 | -1.31 | 38% | +1.08 | -0.69 | 50 | mtf sell 70% |
| lab_mtf_sweep_reversal | SOXL | 41 | -0.085 | -0.285 | -0.24 | -0.38 | -0.81 | -0.18 | 37% | +2.41 | -1.52 | 45 | mtf sell 63% |
| lab_fade_band_rejection_5m | gappers | 2185 | -0.044 | -0.244 | -0.24 | -0.52 | -1.34 | 1.46 | 29% | +10.56 | -4.38 | 21 | broker stop 68% |
| lab_idea_capitulation_bounce_scalp_1m | liquid | 749 | -0.007 | -0.207 | -0.25 | -2.08 | -7.59 | 0.76 | 54% | +0.52 | -0.63 | 16 | mtf sell 58% |
| lab_fade_first_red_5m | gappers | 1393 | -0.080 | -0.280 | -0.30 | -0.49 | -1.05 | 1.20 | 29% | +12.86 | -5.26 | 31 | broker stop 68% |
| lab_mtf_pctb_pullback | SOXL | 321 | -0.057 | -0.257 | -0.33 | -0.62 | -1.48 | 2.68 | 39% | +2.86 | -1.92 | 65 | mtf sell 48% |
| lab_idea_four_hour_momo_midline_ride | liquid | 609 | -0.030 | -0.230 | -0.38 | -1.01 | -2.89 | -0.07 | 44% | +1.58 | -1.28 | 389 | flat at close 56% |
| lab_idea_rc_day2_rvol_continuation | liquid | 410 | -0.037 | -0.237 | -0.49 | -1.14 | -3.12 | -1.06 | 44% | +1.23 | -1.05 | 220 | max hold 45% |
| lab_mtf_rsi_pullback | SOXL | 243 | -0.150 | -0.350 | -0.73 | -0.98 | -1.71 | 1.91 | 37% | +3.21 | -2.16 | 67 | mtf sell 42% |
| lab_gap_first_pullback | gappers | 7419 | -0.027 | -0.227 | -0.74 | -2.12 | -6.29 | -2.90 | 31% | +3.39 | -1.56 | 4 | broker stop 45% |
| ha_reversal | SOXL | 463 | -0.127 | -0.327 | -0.77 | -1.07 | -1.98 | -0.55 | 52% | +2.21 | -2.62 | 195 | flat at close 59% |
| lab_idea_quiet_flag_low_rvol_5m | liquid | 6064 | -0.014 | -0.214 | -0.89 | -4.02 | -13.39 | -7.63 | 50% | +0.94 | -0.98 | 150 | max hold 54% |
| lab_ha_live | liquid | 4483 | -0.032 | -0.232 | -0.96 | -2.48 | -7.04 | 3.60 | 63% | +1.20 | -2.09 | 29 | upper_bb_touch 41% |
| lab_mtf_rsi_pullback_imp | liquid | 2775 | -0.045 | -0.245 | -1.50 | -3.15 | -8.09 | 4.17 | 44% | +1.21 | -1.02 | 110 | mtf sell 69% |
| lab_idea_rvol_band_walk_breakout | liquid | 1774 | -0.047 | -0.247 | -1.55 | -3.21 | -8.16 | -3.78 | 41% | +1.11 | -0.86 | 175 | mtf sell 51% |
| lab_idea_post_fade_open_reclaim_15m | gappers | 222 | -0.392 | -0.592 | -1.81 | -2.04 | -2.73 | -1.16 | 27% | +4.64 | -2.21 | 14 | broker stop 71% |
| lab_idea_mtf_strength_window_volume | liquid | 3257 | -0.037 | -0.237 | -1.86 | -4.36 | -11.86 | -3.16 | 40% | +1.04 | -0.75 | 100 | mtf sell 47% |
| lab_idea_rc_bull_flag_rvol_5m | liquid | 926 | -0.077 | -0.277 | -2.24 | -3.71 | -8.10 | -1.64 | 33% | +0.95 | -0.58 | 44 | mtf sell 75% |
| lab_idea_daily_trend_hourly_pctb_5m_swee | liquid | 2262 | -0.060 | -0.260 | -2.46 | -4.50 | -10.62 | 3.11 | 55% | +0.73 | -1.01 | 70 | mtf sell 71% |
| lab_idea_mtf_momentum_cascade | liquid | 385 | -0.186 | -0.386 | -2.48 | -3.15 | -5.15 | -1.92 | 36% | +1.36 | -1.06 | 195 | mtf sell 47% |
| lab_idea_micro_dip_in_strong_30m | liquid | 3767 | -0.040 | -0.240 | -2.63 | -5.91 | -15.75 | -2.43 | 50% | +0.70 | -0.79 | 105 | max hold 42% |
| lab_idea_daily_trend_hourly_volume_5m_re | liquid | 2679 | -0.066 | -0.266 | -3.15 | -5.56 | -12.77 | -1.96 | 36% | +0.88 | -0.61 | 70 | mtf sell 94% |
| lab_idea_flush_sweep_reclaim_5m | liquid | 1904 | -0.093 | -0.293 | -3.75 | -5.77 | -11.84 | 0.45 | 52% | +0.71 | -0.96 | 85 | mtf sell 42% |
| lab_gap_and_go_1m | gappers | 2451 | -0.430 | -0.630 | -3.77 | -4.21 | -5.52 | -3.57 | 26% | +4.98 | -2.38 | 5 | broker stop 55% |
| lab_idea_ema_dip_hourly_macd_up | liquid | 2689 | -0.081 | -0.281 | -4.01 | -6.50 | -13.96 | -0.63 | 50% | +0.79 | -0.94 | 90 | max hold 53% |
| lab_idea_rc_micro_pullback_1m | liquid | 3385 | -0.046 | -0.246 | -4.92 | -10.30 | -26.45 | -5.71 | 30% | +0.48 | -0.27 | 15 | mtf sell 90% |
| lab_idea_sweep_reclaim_volume_scalp | liquid | 3963 | -0.075 | -0.275 | -5.52 | -9.22 | -20.32 | -0.00 | 49% | +0.60 | -0.72 | 60 | max hold 68% |

## For the next ideas

- Answer a finding above with a REASON (who is forced to trade, and why that leaves money on the table).
- Not a parameter tweak of a rejected idea: those re-test the same events and only raise the luck bar.
- Every new idea is a trial: it must pass on its own, then the Skeptic, then the one exam run.
