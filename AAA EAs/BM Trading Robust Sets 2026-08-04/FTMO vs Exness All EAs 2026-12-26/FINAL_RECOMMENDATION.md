# Final recommendation (2026-12-27) - FTMO prices only

All numbers: profile EAs backtested natively on FTMO's own M1 prices (read-only export, FTMO commission, package EX5 + inputs as installed),
combined with weekend flat (native_streams.py), FTMO 1-Step $100k guarded sim (Best Profile Search sim.py, NEW_US2), fee $463, payout every 30 days at 90%,
new challenge after any loss, every weekday start 2022-01-03 -> 2025-12-15 (FTMO Nasdaq history starts 2021-09). In-sample backtest, not a forecast.

## Use: Steady 12, 0.5% risk in BOTH phases, FTMO 1-Step guard BAT, on every FTMO account
| (FTMO prices) | Steady 12 0.5% | Current 12 0.5% | Current 12 funded 0.3% |
|---|---|---|---|
| Pass <= 30 / 60 / 90 / 180 d | 26.4 / 60.1 / 84.3 / 100% | 29.0 / 60.7 / 81.5 / 92.2% | same as 0.5% |
| Challenge lost | 0% | 7.8% | 7.8% |
| Median days to pass | 50 | 44 | 44 |
| Funded lost <= 12 m | 0% | 68.9% | 0% |
| 3-year funded payout median (per $100k) | $187.9k | $22.1k | $129.0k |
| Path from 2022: challenges / funded lost / net | 1 / 0 / $315k | 4 / 3 / $333k | 1 / 0 / $240k |
| Path from 2024: net | $176k | $217k | $150k |
| Raw stream 2022-26 (no guard) | 5,971 trades, +968R, PF 1.49, DD 21.7R, 86.7% green months | 5,824, +965R, PF 1.49, DD 22.5R, 78.3% | |

Tests that did NOT beat the current builds (keep as installed):
- Steady funded 0.4% / 0.3%: 0% lost but 3 y median $170.6k / $141.1k (< $187.9k).
- Removing Selective V3 / ORB VP VC / XAU RSI VWAP one at a time or all three: Steady $191.6k / $189.9k / $186.7k / $151.7k (all-three 15.5% funded lost);
  Current funded lost 67.9 / 73.4 / 60.0 / 74.8%. Only "Steady without Selective" is marginally better (+2%), too small to rebuild.

Live $10k account at ~$9,800 (FROMNOW_FTMO.json, Steady from Mon 2026-12-28): pass 100%, median 24 Feb 2027 (2 Feb - 25 Mar), first payout 100% of starts,
median 14 Apr 2027 ~$890 ($740 - 1,090), ~6 payouts / ~$6.0k in the first funded year. Current: pass 89.1%, first payout 84.9%, funded lost 68.8%.

Limits: FTMO data only from 2022 (no 2018-21 for Nasdaq EAs); Model 1 bars (FTMO real ticks only from 2026-09); swaps = Exness clone rates; BTC commission assumed;
guard simulated (tester refuses it); cross-account opposite-position question to FTMO still unanswered.
