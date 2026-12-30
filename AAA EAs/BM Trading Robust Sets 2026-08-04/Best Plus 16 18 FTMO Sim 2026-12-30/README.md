# Best Plus 16, 18-chart (30R+) roster on FTMO 1-Step (2026-12-30)
streams.py -> INPUTS-P15 (as built until today, 15 charts) / INPUTS-P18 (new 18), FTMO prices 2022-01-03 -> 2026-12-15 (EMA3 / NQ A1 / Noise Band / RS lanes with the Exness swap clone).
P15 9,129 trades (153.7/month) +1,360R PF 1.42 closed DD 35.9R; P18 12,249 (206.2/month) +1,687R PF 1.39 closed DD 50.4R.
sims.py = Profiles Swap NightFollow sims.py (Best Profile Search sim.py, guard NEW_US2, $100k 0.5%, weekday starts 2022-01-03 -> 2025-12-15, payout every 30 d) -> SIMS.json.
Guard: P15 pass <=180 87.7% lost 12.3% funded lost 12 m 86.6% 3 y median $41.0k; P18 85.0% / 15.0% / 80.6% / $43.4k. No guard: P15 60.3% / 39.7%; P18 36.2% / 63.8%, 3 y median $0.
Reference Steady 12 (same engine, FINAL.json): 94.2% / 0% / 0% / $175.8k. Best Plus 16 (either roster) is not an FTMO profile.
