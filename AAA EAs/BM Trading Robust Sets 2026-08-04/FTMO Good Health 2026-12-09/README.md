# FTMO simulation of every Good-health strategy (2026-12-09)

Owner: "can you simulate ftmo on all the good health EAs". Research replay only; nothing built, installed or pushed.

## Method
- **Streams:** the Strategy Health ledgers (`EA store/data/health/v1`, board generated 2026-12-09) in R. Each ledger is either:
  - the website 5y native evidence cache, or
  - the study's own native run,

  plus the verified 2026-08-01 → 2026-12-09 sync. The sync is rescaled to the ledger's R units, as `tools/build_health.py` does.
  Built by `make_inputs.py`; members are listed in `MEMBERS.json`.
- **Engine:** a frozen copy of `Multi Firm Funded 2026-11-17/sim_crb.py` (`sim.py`, sha 3f64291ad4a11e24).
  - MC: 1,000 paths × 36 months, 28-day blocks, seed 20261117.
  - History: starts every 14 days.
  - No guard. Rebuy after a breach. Withdraw every 14 days.
- **Window:** 2021-12-09 → 2026-11-28.
- **CLOSED TRADES ONLY:** the health ledgers have no intratrade marks, so the daily-loss and max-loss checks use closed balance. This is
  OPTIMISTIC compared with the mark-based Best 1-Step studies. No weekend / holiday flat is applied and no news closes are simulated.
  B1S (the Best 1-Step roster built the same way) is the like-for-like control.
- **Excluded: News Pulse XAG** (Good, but a news straddle whose tester release fills are unrealistic; `XAU News Rebuild Raw 2026-12-09`).

| Set | EAs | Trades | /month | /day | Total R | Worst day |
|---|---|---|---|---|---|---|
| GOOD (all Good-health) | 31 | 10,479 | 175.7 | 5.77 | +1,616 | −16.9R |
| B1S (Best 1-Step roster, Relative Strength left out) | 13 | 5,094 | 85.4 | 2.81 | +1,007 | −7.4R |
| GOODB1S (Best 1-Step EAs now Good) | 9 | 3,583 | 60.1 | 1.97 | +727 | −7.4R |

## FTMO, $100k, MC (history in brackets)

**Column key:**
- **First try:** passes on the first purchase.
- **Funded ≤60 d:** funded within 60 days, including rebuys.
- **$/month:** median net per month over 36 months, after fees.
- **Funded lost:** mean number of funded accounts breached in 36 months.

**FTMO 1-Step**

| Set @ risk | First try | Funded ≤60 d | Median days | Attempts | $/month | Funded lost |
|---|---|---|---|---|---|---|
| GOOD 0.25% | 93.6% (92.3) | 68.8% | 43 | 1.07 | $5,236 | 1.8 |
| GOOD 0.4% | 80.7% (59.6) | 78.3% | 32 | 1.31 | $6,394 | 7.0 |
| GOOD 0.5% | 50.7% (36.5) | 78.1% | 32 | 2.32 | $3,294 | 14.9 |
| B1S 0.4% | 98.6% (100) | 64.4% | 51 | 1.01 | $5,389 | 0.3 |
| B1S 0.5% | 90.4% (92.3) | 72.9% | 39 | 1.10 | $6,162 | 2.6 |
| B1S 0.75% | 58.5% (65.4) | 79.1% | 33 | 1.78 | $5,425 | 11.0 |
| GOODB1S 0.5% | 86.7% (75.0) | 55.0% | 56 | 1.15 | $4,229 | 2.7 |

**FTMO 2-Step**

| Set @ risk | First try | Funded ≤60 d | Median days | Attempts | $/month | Funded lost |
|---|---|---|---|---|---|---|
| GOOD 0.25% | 97.9% (92.3) | 39.7% | 68 | 1.02 | $4,788 | 0.5 |
| GOOD 0.5% | 82.3% (65.4) | 75.3% | 36 | 1.25 | $8,633 | 5.1 |
| B1S 0.75% | 86.1% (88.5) | 70.9% | 45 | 1.15 | $8,416 | 3.2 |
| B1S 1% | 70.8% (69.2) | 83.6% | 36 | 1.40 | $9,936 | 7.1 |
| GOODB1S 1% | 63.6% (61.5) | 67.7% | 45 | 1.51 | $6,750 | 6.8 |

Every set and risk level, plus the other firms, is in `TYPES_GOOD.json` / `TYPES_B1S.json` / `TYPES_GOODB1S.json`.

## Reading
- **All 31 Good EAs together are not better than the Best 1-Step roster.** They trade twice as often and the worst day is −16.9R, so they
  need about half the risk. At equal income (~$6.2-6.4k/month on 1-Step) GOOD 0.4% passes first time 80.7% (history 59.6%) and loses
  7.0 funded accounts in 36 months. B1S 0.5% passes 90.4% (92.3%) and loses 2.6.
- **GOOD at 0.25%** is the safe version: 93.6% first try, $5.2k/month, 1.8 funded losses. Its edge is ~31 EAs' worth of diversification
  at a quarter-percent; per-trade costs/slippage were not stressed.
- **Dropping the Best 1-Step EAs that are not Good** (USDJPY London, 3 Way Gold, Gotobi = Warning; Selective V3 = too few trades)
  lowers income (1-Step 0.5% $6,162 → $4,229) and does not raise the pass rate. Health status alone is not a reason to remove them;
  it is a monitoring flag.
- **All numbers are optimistic** (closed balance, no weekend flat, in-sample ledgers, website caches partly fitted). Use them to compare
  sets, not as expected pass rates.
