# Desk manager

Updated 2026-12-27 18:26 PT · agent runs today 2/no cap · paused: no

Goal: Find an edge: ONE rule that passes practice (t above the luck bar, daily t > 2, at least 100 trades, no peeking, 0.1% per side), the Skeptic, and its single exam run on data from 2026-11-01 on. Reached: not yet (agents and their record: reports/agents.md)

## Blockers: need you (1)

- **resources**: desk held by scripts/resource_watch.py: memory stalls 15% of the last 10 s. It clears by itself when the machine recovers (logs/resources/ has the samples)

## Pipeline

| Idea | Stage | Data | Practice | Exam |
|---|---|---|---|---|
| bitmine_supply_squeeze | practice_reject | `data/ETHUSDT_1h.csv` | t=0.00, 0 trades | - |
| btc_coinbase_hack_snapback | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=-0.96, 70 trades | - |
| btc_etf_leads_eth | parked | `data/ETHUSDT_1h.csv` | t=0.00, 0 trades | - |
| btc_geopolitical_rally | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=0.00, 0 trades | - |
| coinbase_exploit_snapback | practice_reject | `data/ETHUSDT_1h.csv` | t=-0.31, 590 trades | - |
| credit_selloff_rebound | practice_reject | `data/SOXL_1h_rth.csv` | t=1.12, 20 trades | - |
| double_rsi | practice_reject | `data/SOXL_30m_rth.csv` | t=1.40, 252 trades | - |
| eth_btc_crash_tail_rebound | parked | `data/ETHUSDT_1h.csv` | t=0.00, 0 trades | - |
| eth_btc_dominance_snap | parked | `data/ETHUSDT_1h.csv` | t=0.00, 0 trades | - |
| eth_daily_oversold_reversal | practice_reject | `data/ETHUSDT_1h.csv` | t=-0.69, 103 trades | - |
| eth_etf_flow_follow | parked | `-` | - | - |
| eth_etf_flow_reversal | practice_reject | `data/ETHUSDT_1h.csv` | t=0.00, 0 trades | - |
| eth_etf_inflow_momentum | parked | `-` | - | - |
| eth_exchange_hack_snapback | parked | `data/ETHUSDT_1h.csv` | t=0.00, 0 trades | - |
| eth_extreme_fear_snap_back | new | `data/ETHUSDT_1h_funding.csv` | - | - |
| eth_extreme_fear_snapback | parked | `data/ETHUSDT_1h_funding.csv` | t=0.00, 0 trades | - |
| eth_funding_compression_snapback | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=-0.32, 231 trades | - |
| eth_funding_flip_trend | new | `data/ETHUSDT_1h_funding.csv` | - | - |
| eth_funding_momentum | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=-0.12, 524 trades | - |
| eth_funding_reversal | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=-1.84, 1351 trades | - |
| eth_funding_snapback | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=-0.63, 417 trades | - |
| eth_funding_squeeze | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=-0.14, 377 trades | - |
| eth_geo_rally_follow | parked | `data/ETHUSDT_1h.csv` | t=0.00, 0 trades | - |
| eth_geopolitical_momentum_breakout | practice_reject | `data/ETHUSDT_1h.csv` | t=0.19, 576 trades | - |
| eth_liquidity_vacuum_snap | practice_reject | `data/ETHUSDT_1h.csv` | t=1.19, 50 trades | - |
| eth_post_event_vacuum_snap | practice_reject | `data/ETHUSDT_1h.csv` | t=0.28, 4 trades | - |
| eth_post_hedge_unwind | practice_reject | `data/ETHUSDT_1h.csv` | t=0.86, 84 trades | - |
| eth_squeeze_snap | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=0.89, 4 trades | - |
| eth_volume_exhaustion | practice_reject | `data/ETHUSDT_1h.csv` | t=-1.42, 200 trades | - |
| eth_whale_stake_supply_shock | practice_reject | `data/ETHUSDT_1h.csv` | t=-0.07, 18 trades | - |
| funding_reset_bounce | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=-0.49, 78 trades | - |
| ha_reversal | practice_reject | `engine` | t=-1.98, 463 trades | - |
| lab_fade_band_rejection_5m | practice_reject | `engine` | t=-1.34, 2185 trades | - |
| lab_fade_below_open_1m | practice_reject | `engine` | t=-0.30, 1888 trades | - |
| lab_fade_first_red_5m | practice_reject | `engine` | t=-1.05, 1393 trades | - |
| lab_fade_first_red_5m_imp | practice_reject | `engine` | t=-0.45, 1507 trades | - |
| lab_gap_and_go_1m | practice_reject | `engine` | t=-5.52, 2451 trades | - |
| lab_gap_first_pullback | practice_reject | `engine` | t=-6.29, 7419 trades | - |
| lab_gap_first_pullback_imp | practice_reject | `engine` | t=-2.61, 1997 trades | - |
| lab_ha_live | practice_reject | `engine` | t=-7.04, 4483 trades | - |
| lab_idea_anti_extension_mean_entry | practice_reject | `engine` | t=-4.16, 1764 trades | - |
| lab_idea_capitulation_bounce_scalp_1m | practice_reject | `engine` | t=-7.59, 749 trades | - |
| lab_idea_daily_fan_rsi_reset_long | practice_reject | `engine` | t=1.11, 55 trades | - |
| lab_idea_daily_trend_hourly_pctb_5m_swee | practice_reject | `engine` | t=-10.62, 2262 trades | - |
| lab_idea_daily_trend_hourly_volume_5m_re | practice_reject | `engine` | t=-12.77, 2679 trades | - |
| lab_idea_ema50_loss_trend_break_short | practice_reject | `engine` | t=1.10, 121 trades | - |
| lab_idea_ema_dip_hourly_macd_up | practice_reject | `engine` | t=-13.96, 2689 trades | - |
| lab_idea_fan_spread_shallow_dip_long | practice_reject | `engine` | t=-1.64, 1644 trades | - |
| lab_idea_flush_sweep_reclaim_5m | practice_reject | `engine` | t=-11.84, 1904 trades | - |
| lab_idea_four_hour_momo_midline_ride | practice_reject | `engine` | t=-2.89, 609 trades | - |
| lab_idea_gap_cap_flush_reclaim_5m | practice_reject | `engine` | t=-0.77, 436 trades | - |
| lab_idea_micro_dip_in_strong_30m | practice_reject | `engine` | t=-15.75, 3767 trades | - |
| lab_idea_mtf_momentum_cascade | practice_reject | `engine` | t=-5.15, 385 trades | - |
| lab_idea_mtf_strength_window_volume | practice_reject | `engine` | t=-11.86, 3257 trades | - |
| lab_idea_no_daily_trend_hod_sweep_short | practice_reject | `engine` | t=-0.73, 445 trades | - |
| lab_idea_orb_rvol_band_push | practice_reject | `engine` | t=-5.94, 993 trades | - |
| lab_idea_post_fade_open_reclaim_15m | practice_reject | `engine` | t=-2.73, 222 trades | - |
| lab_idea_quiet_flag_low_rvol_5m | practice_reject | `engine` | t=-13.39, 6064 trades | - |
| lab_idea_rc_bull_flag_rvol_5m | practice_reject | `engine` | t=-8.10, 926 trades | - |
| lab_idea_rc_day2_rvol_continuation | practice_reject | `engine` | t=-3.12, 410 trades | - |
| lab_idea_rc_micro_pullback_1m | practice_reject | `engine` | t=-26.45, 3385 trades | - |
| lab_idea_rc_no_chase_first_pullback | practice_reject | `engine` | t=-4.87, 592 trades | - |
| lab_idea_rc_orb_upper_band_break | practice_reject | `engine` | t=-7.14, 2450 trades | - |
| lab_idea_rvol_band_walk_breakout | practice_reject | `engine` | t=-8.16, 1774 trades | - |
| lab_idea_spread_exhaustion_mean_revert_s | practice_reject | `engine` | t=-1.28, 1705 trades | - |
| lab_idea_sweep_reclaim_volume_scalp | practice_reject | `engine` | t=-20.32, 3963 trades | - |
| lab_mtf_pctb_pullback | practice_reject | `engine` | t=-1.48, 321 trades | - |
| lab_mtf_rsi_pullback | practice_reject | `engine` | t=-1.71, 243 trades | - |
| lab_mtf_rsi_pullback_imp | practice_reject | `engine` | t=-8.09, 2775 trades | - |
| lab_mtf_sweep_reversal | practice_reject | `engine` | t=-0.81, 41 trades | - |
| lab_mtf_trend_pullback | practice_reject | `engine` | t=-0.64, 154 trades | - |
| lab_no_break_no_entry | practice_reject | `engine` | t=-2.41, 7006 trades | - |
| lab_pivot_model_5m | practice_reject | `engine` | t=0.00, 0 trades | - |
| lab_regime_chop_pctb_pullback | practice_reject | `engine` | t=-1.65, 839 trades | - |
| lab_regime_chop_rsi_pullback | practice_reject | `engine` | t=0.90, 468 trades | - |
| liquidation_bounce | practice_reject | `data/ETHUSDT_1h_funding.csv` | t=0.83, 12 trades | - |
| premarket_div_macd_cross | practice_reject | `data/minute_sip` | t=-5.02, 1115 trades | - |
| rustish_confluence2 | practice_reject | `data/sp500_daily.csv` | t=-1.75, 165726 trades (excess t=-13.01) | - |
| rustish_confluence3 | practice_reject | `data/sp500_daily.csv` | t=-2.00, 189557 trades (excess t=-13.90) | - |
| rustish_dip_bounce | practice_reject | `data/sp500_daily.csv` | t=-0.28, 11900 trades (excess t=-3.76) | - |
| rustish_nested_confluence_mwd | practice_reject | `data/sp500_daily.csv` | t=-2.15, 201910 trades (excess t=-14.50) | - |
| soxl_ai_selloff_bounce | practice_reject | `data/SOXL_1h_rth.csv` | t=0.22, 138 trades | - |
| soxl_down_day_rebal | practice_reject | `data/SOXL_1h_rth.csv` | t=2.57, 344 trades | - |
| soxl_levy_decay_snap | practice_reject | `data/SOXL_1h_rth.csv` | t=-1.48, 203 trades | - |
| soxl_open_reversal | practice_reject | `data/SOXL_1h_rth.csv` | t=0.18, 189 trades | - |
| soxl_rebalance_momentum | practice_reject | `data/SOXL_1h_rth.csv` | t=0.00, 0 trades | - |
| soxl_relative_snap | practice_reject | `data/SOXL_SOXX_1d.csv` | t=1.97, 1101 trades | - |
| soxl_rth_gap_fill | practice_reject | `data/SOXL_1h_rth.csv` | t=-0.10, 396 trades | - |
| soxl_rth_momentum | practice_reject | `data/SOXL_1h_rth.csv` | t=-0.10, 265 trades | - |
| soxl_rth_opening_drive | practice_reject | `data/SOXL_1h_rth.csv` | t=0.11, 612 trades | - |
| soxl_sp500_corr_momentum | new | `data/sp500_daily.csv` | - | - |
| soxl_volume_snap | practice_reject | `data/SOXL_1h_rth.csv` | t=0.00, 0 trades | - |
| soxl_weekly_close_reversal | new | `data/SOXL_1h_rth.csv` | - | - |
| soxx_daily_reversion | practice_reject | `data/SOXL_SOXX_1d.csv` | t=1.05, 989 trades | - |
| soxx_ex_div_bounce | parked | `data/SOXL_SOXX_1d.csv` | t=0.00, 0 trades | - |

## Waiting for data (9, parked: not blockers)

- **btc_etf_leads_eth**: the coded rule never fired on data/ETHUSDT_1h.csv: its trigger needs data the desk doesn't have (wants: needs new data: daily BTC US spot ETF net inflow data and daily ETH US spot ETF net inflow data (e.g. from Coinglass ETF)
- **eth_btc_crash_tail_rebound**: the coded rule never fired on data/ETHUSDT_1h.csv: its trigger needs data the desk doesn't have (wants: data/ETHUSDT_1h.csv -- the BTC price data must be joined to the same hourly bars; if the ETHUSDT file does not contain a)
- **eth_btc_dominance_snap**: the coded rule never fired on data/ETHUSDT_1h.csv: its trigger needs data the desk doesn't have (wants: data/ETHUSDT_1h.csv (hourly price bars — both ETH and BTC/USD prices are available; the BTC/USD reference price is used )
- **eth_etf_flow_follow**: its data is not on the desk (wants: needs new data: daily US spot ETH ETF net inflow/outflow records (e.g. from Coinglass/CoinGlass ETF tab or similar aggre)
- **eth_etf_inflow_momentum**: its data is not on the desk (wants: needs new data: daily ETH ETF net inflow/outflow data (Bloomberg, Farside Investors, or issuer filings for Grayscale, Bl)
- **eth_exchange_hack_snapback**: the coded rule never fired on data/ETHUSDT_1h.csv: its trigger needs data the desk doesn't have (wants: needs new data: exchange hack event markers (date, exchange name, loss amount, customer-safety status) joined to ETHUSDT)
- **eth_extreme_fear_snapback**: the coded rule never fired on data/ETHUSDT_1h_funding.csv: its trigger needs data the desk doesn't have (wants: data/demo_ETHUSDT_1h.csv or data/ETHUSDT_1h.csv for price bars, data/ETHUSDT_funding.csv for funding rates. Fear & Greed)
- **eth_geo_rally_follow**: the coded rule never fired on data/ETHUSDT_1h.csv: its trigger needs data the desk doesn't have (wants: data/ETHUSDT_1h.csv with a joined BTC price column (or needs new data: BTCUSDT hourly price data merged with ETHUSDT_1h.)
- **soxx_ex_div_bounce**: the coded rule never fired on data/SOXL_SOXX_1d.csv: its trigger needs data the desk doesn't have (wants: data/SOXL_SOXX_1d.csv (daily prices for SOXX), plus a separate dividend calendar listing the ex-dividend date. The ex-di)

## Recent events

- 2026-12-27 18:26:48 PT soxl_relative_snap: MANAGER practice on data/SOXL_SOXX_1d.csv: practice trades=1101 t=1.97 bar=3.00 -> practice_reject
- 2026-12-27 18:26:47 PT eth_funding_flip_trend: quant started on slot 1
- 2026-12-27 18:26:47 PT eth_extreme_fear_snap_back: quant started on slot 0
- 2026-12-27 13:06:32 PT soxl_relative_snap: code try 1 (won by coder): coder: applied ['backtests/agent_rules/soxl_relative_snap.py'] -> coded
- 2026-12-27 13:05:50 PT soxl_sp500_corr_momentum: added from soxl_sp500_corr_momentum.md
- 2026-12-27 13:05:50 PT eth_funding_flip_trend: added from eth_funding_flip_trend.md
- 2026-12-27 13:05:50 PT eth_extreme_fear_snap_back: added from eth_extreme_fear_snap_back.md
- 2026-12-27 13:05:50 PT weekly scout: exit 0, new cards: eth_extreme_fear_snap_back, eth_funding_flip_trend, soxl_sp500_corr_momentum (logs/scout_idle.log)
- 2026-12-27 12:59:32 PT eth_post_hedge_unwind: MANAGER practice on data/ETHUSDT_1h.csv: practice trades=84 t=0.86 bar=3.00 -> practice_reject
- 2026-12-27 12:59:31 PT soxl_relative_snap: quant started on slot 0
- 2026-12-27 12:59:31 PT eth_post_hedge_unwind: code try 1 (won by coder): coder: applied ['backtests/agent_rules/eth_post_hedge_unwind.py'] -> coded
- 2026-12-27 12:57:55 PT eth_post_hedge_unwind: quant started on slot 0
- 2026-12-27 12:57:55 PT premarket_movers: monitor review of ensemble premarket_movers turn 34: applied nothing
- 2026-12-27 12:56:12 PT soxl_weekly_close_reversal: added from soxl_weekly_close_reversal.md
- 2026-12-27 12:56:12 PT soxl_relative_snap: added from soxl_relative_snap.md
- 2026-12-27 12:56:12 PT eth_post_hedge_unwind: added from eth_post_hedge_unwind.md
- 2026-12-27 12:56:12 PT weekly scout: scout started on slot 1
- 2026-12-27 12:56:12 PT weekly scout: exit 0, new cards: eth_post_hedge_unwind, soxl_relative_snap, soxl_weekly_close_reversal (logs/scout_idle.log)
- 2026-12-27 12:39:38 PT weekly scout: scout started on slot 1
- 2026-12-27 12:39:38 PT eth_post_event_vacuum_snap: MANAGER practice on data/ETHUSDT_1h.csv: practice trades=4 t=0.28 bar=3.00 -> practice_reject
