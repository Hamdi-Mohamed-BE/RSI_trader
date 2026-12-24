# Three Profiles on other firms (2026-12-24)
sim30.py = copy of `Multi Firm Funded 2026-11-17/sim_crb.py` (firm rules there; no guard, 5-minute marks, rebuy after a breach), changed only: stream file passed in, payouts every
30 days (owner rule), 0.5% per EA. MC 1,000 paths x 36 months (28-day blocks, same seed -> same block draws for every profile, so sums keep correlation) + 14-day history starts.
Streams: INPUTS-PANG / PBNG / PCNG (search) and the installed 12-EA profile (`Best 1-Step Add Donchian 2026-12-21/INPUTS-ADDNG.json`). Income = net of fees, per account.
COMBOS.json = every assignment of A/B/C to three different firms; EXTRA.json = comparisons with the installed profile (added after seeing that it out-earns each of A/B/C).
Best A/B/C: A FTMO 1-Step + B The5ers HS + C FundingPips Standard: $8,418 / 30 d median, 3 y $303k (p10 $230k), 16.5% of months nothing, +0.05R cost $5,331.
Installed profile on the same 3 firms (same trades x3, monthly corr 0.60-0.83): $13,572, 3 y $489k (p10 $341k), 24% of months nothing, +0.05R $8,049.
Installed (FTMO 1-Step) + A (The5ers) + B (FundingPips): $10,469, 3 y $377k (p10 $284k), 12.1% of months nothing, corr 0.31-0.36, +0.05R $6,515.
In-sample, no guard, firm prices partly assumed (see the November RULES.md). No fees for resets beyond the modelled rebuys.
