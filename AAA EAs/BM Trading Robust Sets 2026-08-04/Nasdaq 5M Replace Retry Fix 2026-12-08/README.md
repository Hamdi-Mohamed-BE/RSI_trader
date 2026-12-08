# Nasdaq 5M REPLACE live fix, 2026-12-08

**Problem (owner, FTMO live, 2026-12-08):** yesterday's short was still open at the 09:35 NY check. REPLACE closed it at 16:35:00 server time (-17.33), but today's long was never opened. The owner entered it by hand.

**Cause:** after the close was accepted, the code checked straight away whether the position was gone (`if(SelectOurPosition(ticket)) return;`).
- On a live server a just-closed position can still be listed for a moment, so the EA stopped there.
- The EA only checks at the 09:35 bar, so nothing retried later.
- The strategy tester closes positions instantly, which is why every backtest showed REPLACE working.

**Fix (live only; `deploy.py`, backups in `before/`, hashes in `sha-map.json`):**
- After the REPLACE close, the EA waits up to 5 s for the position to disappear.
- If the close fails, the position is still listed, or the new entry fails, the EA retries every 5 s for up to `InpLiveRetrySeconds` (default 300 s, max 30 tries).
  - Each retry closes the old trade again if needed, then sends today's entry with the same signal bar and ATR.
  - Retries stop as soon as the EA has an entry deal today, or when the window ends (journal: "retry window over, no entry today").
- The strategy-tester path is the old code, so backtests are unchanged.
- REPLACE stays the mode (`InpCarryMode=2`; owner 2026-12-08: "keep REPLACE always").

**Where:**
- New production EX5 `fb411b8b24b1` (old `2488443f62a8` kept). The canonical installer now points to this folder.
- 15 package wrappers recompiled 0 errors / 0 warnings: PropReady / Codex, FTMO, FTMO any-broker, FundedV1, Turbo5, Best Prop 9 / 15, ftmo 1_step, Core 9 (1-Step / 2-Step), P4 (1-Step / 2-Step), Best 1-Step guarded, Current14, Best 1-Step no guard.
- 21 binary copies replaced. Manifests and checksums rehashed. Current14 single BAT payload rebuilt (`c14_payload.py`; Verify-Release PASS).
- Best 1-Step guarded and no-guard rebuilt with `build.py`; weekend flat re-added.
- P4 no guard now uses the fixed Current14 Nasdaq EX5 (same inputs).
- Edge 10 no guard is NOT changed: it still has the old pre-REPLACE build and is parked (plan A3).
- Ava, clients and research copies are not touched.

**Checks:**
- Native Model 4 USTEC, 2026-05-28 -> 11-28, Edge 10 inputs: old vs new EX5 identical. DI OFF 132/132 trades, net $2,392.06 both. DI ON 92/92, $2,040.42 both (`VERIFY.json`).
- `-ValidateOnly` passes on every installer (`validate_bats.log`). The only failure is `reviwed_Eas.bat`, which was already failing (27 vs 25).
- **Not testable in the tester:** the live retry itself. It is proven only when it runs on a live chart.

**To use it:** re-run the installer on the VPS (e.g. `Ready for FTMO.bat`) after pulling the new files. Charts that are already running keep the old EX5 until then.
