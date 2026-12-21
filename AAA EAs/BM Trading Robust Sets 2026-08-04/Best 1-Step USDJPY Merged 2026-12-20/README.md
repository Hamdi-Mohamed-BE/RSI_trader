# Best 1-Step + merged USDJPY range EA, FTMO 1-Step sims (2026-12-20)

Owner: build the merged G7 + G8 EA, prove it, then FTMO sim of the new profile (current minus XAU RSI VWAP, 3 Way Gold, ORB VP Volume Confirmed, plus the merged EA) vs the current one.
Merged EA parity: `../USDJPY Range Breakouts Raw 2026-12-20/PARITY_MERGED.json` (one slot per run identical 1,997 / 1,776 trades; both slots together 3,778 / 3,780 entry deals identical,
3 days differ at the shared 03:00-04:00 UTC placement tick). Engine: frozen Best 1-Step 13 Since 2019 sims (installed guard, $100k, 0.5% per EA, REINSTALL funded, MC 2,000), history 2019-07-16 -> 2026-12-15.
CUR rerun = the earlier current-profile result exactly (88.7% / 7.85% / 54 d). Half risk per slot = lane unit_risk x2 (guard counts each slot at the full cap: conservative).

| Profile | EAs | Trades/month | /day | Stream R | PF | Closed DD R | MC pass <=30/60/90/180 d | MC lost | Median d | Hist <=180 d dev/val/OOS | Funded $/month | 3 y median | Lost <=12 m / 36 m |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CUR current | 12 | 81.4 | 3.74 | 983.5 | 1.35 | 41.9 | 20.0/48.6/69.6/88.7% | 7.9% | 54 | 78.6/93.1/100% | $3,868 | $84.7k | 31.2/68.5% |
| CURM current + merged (half) | 14 | 120.8 | 5.55 | 1,194.2 | 1.33 | 38.9 | 13.7/39.1/58.1/83.1% | 10.0% | 64 | 71.8/92.0/97.0% | $3,089 | $65.0k | 29.8/71.5% |
| NEWH new (half per slot) | 11 | 109.9 | 5.06 | 1,134.4 | 1.35 | 34.7 | 14.1/39.8/60.6/85.8% | 8.2% | 65 | 75.3/84.3/97.0% | $3,264 | $73.7k | 27.8/68.5% |
| NEWF new (full per slot) | 11 | 109.9 | 5.06 | 1,345.1 | 1.33 | 47.3 | 20.3/47.4/64.5/81.0% | 16.0% | 52 | 75.5/67.4/82.5% | $3,708 | $36.6k | 57.6/93.0% |

Verdict: every variant is worse than the current profile for the FTMO 1-Step challenge and for funded 3-year income; nothing changed in any BAT. In-sample, generated ticks before 2026.

## G7-only options (owner 2026-12-20: "run all option and find the one that makes current profile better")

| Option | Trades/month | Stream R | Closed DD R | Worst day R | MC pass <=60 / <=180 d | MC lost | Median d | Funded $/month | 3 y median | Lost <=12 m / 36 m |
|---|---|---|---|---|---|---|---|---|---|---|
| Current (guarded) | 81.4 | 983.5 | 41.9 | -5.81 | 48.6 / 88.7% | 7.9% | 54 | $3,868 | $84.7k | 31.2 / 68.5% |
| A: G7 replaces RSI VWAP | 97.9 | 1,194.0 | 37.1 | -6.64 | 51.2 / 87.1% | 10.8% | 52 | $3,965 | $54.8k | 44.6 / 85.3% |
| B: + G7 at half risk | 102.2 | 1,096.5 | 38.4 | -5.81 | 45.4 / 87.8% | 8.1% | 59 | $3,512 | $79.9k | 29.0 / 68.4% |
| B2: + G7 at full risk | 102.2 | 1,209.4 | 38.3 | -6.14 | 51.9 / 87.4% | 10.7% | 51 | $4,046 | $60.0k | 42.5 / 85.1% |
| C: G7 alone, own account 0.5% | 20.8 | 226.0 | 34.9 | -1.32 | 6.2 / 45.3% | 5.3% | 108 | $1,139 | $34.3k | 15.9 / 47.1% |
| C: G7 alone, own account 1% | 20.8 | 226.0 | 34.9 | -1.32 | 28.1 / 54.8% | 41.1% | 60 | $2,125 | $9.5k | 85.7 / 99.6% |
| D: current, NO guard | 81.4 | 983.5 | 41.9 | -5.81 | 55.0 / 80.3% | 19.2% | 40 | - | - | - |
| D: + G7, NO guard | 102.2 | 1,209.4 | 38.3 | -6.14 | 61.7 / 78.7% | 21.2% | 33 | - | - | - |

Verdict: no G7 option improves the guarded FTMO profile (faster passes come with more lost accounts and lower 3-year funded income). G7 only improves the
no-guard stream (Exness live): +226R (+23%) with a LOWER closed drawdown (38.3 vs 41.9R), PF 1.35 -> 1.33, worst day -5.81 -> -6.14R. Nothing built.

## Funded results, merged in place of RSI VWAP (finished 2026-12-21, guarded FTMO 1-Step funded, REINSTALL, $100k, 0.5%)
| Profile | $/month while alive (median) | 3-year total median | Lost within 12 m | Lost within 36 m |
|---|---|---|---|---|
| CUR (current 12) | $3,868 | $84.7k | 31% | 69% |
| MRSI (merged half per slot, minus RSI VWAP) | $3,071 | $62.3k | 31% | 73% |
| MRSIF (merged full per slot, minus RSI VWAP) | $3,553 | $34.5k | 59% | 94% |
Both are worse than the current profile funded too; the LIGHT GREEN decision stands (new profile idea, not Best 1-Step).
