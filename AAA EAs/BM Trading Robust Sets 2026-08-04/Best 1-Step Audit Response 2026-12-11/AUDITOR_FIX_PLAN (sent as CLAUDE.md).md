# CLAUDE.md: fix plan for the Best 1-Step package (Calyx)

Put this file at the root of the package folder (next to `guarded/`, `noguard/`, the installers and the report), open the folder in Claude Code, and say: **"Read CLAUDE.md and start with step 1."**

It turns the CoTrader audit of 9 December 2026 into work an AI coding agent can do one step at a time. The audit PDF and its two annexes (A: code, B: data) are the reference for every finding. File and line numbers below come from Annex A.

## Rules for the agent

- Work one step at a time, in the order below. Finish a step, show me the diff and the check result, then wait for "next".
- Never connect to a live, challenge or funded account. No orders, no logins, no credentials in files or prompts. Tests run in the MT5 Strategy Tester or on a practice (demo) account only.
- Keep the original package untouched. Work on a copy or a git branch, and commit each step separately with the finding id in the message (for example `C1: fix guarded risk multiplier`).
- Change only what the step names. If a fix needs a wider change, stop and explain why before doing it.
- Every step ends with a check you can show: a compile with 0 errors, a tester log, a lot-size printout, or a regenerated table. "Should work" is not a check.
- If a file the step needs is missing from the package, stop and tell me which one.
- Results are backtests and simulations of past data. Never describe them as a forecast.

## Steps

### 1. C1: guarded risk multiplier (EAs 01, 02, 03, 04, 06)
- File: `guarded/src_75fa4ea168c0.mqh`, lines 193-197. The function returns `10000.0/equity`, so cash at risk is fixed at about $75 a trade whatever the account size.
- Fix: in the guarded copy, return `1.0` (the no-guard copy is already different, leave it).
- Recompile all five EAs.
- Check: on a $100k practice account (or the tester with a $100k deposit), each of the five requests about $500 at 0.5% risk. Print the lot size and the cash at risk for one trade of each.

### 2. C2: Asia Breakout session (EA 09)
- Both `.set` files use `InpTesterServerClockMode=1` (EET), but the test data has a UTC server clock, so the tested session ran 2 to 3 hours late.
- Fix: re-run the native test with mode `0` on the UTC data. Report the new trade times (they must fall 08:00-13:59 UTC) and the new results.
- Also round the live server offset so a one-second jitter cannot shift the Asian range.
- Keep EA 09 out of the roster until it passes the pipeline's own gates again.

### 3. C3: Nasdaq 5M scale in the report stream
- In its `trades.csv` and in `INPUTS_PROFILE_F14.json`, every Nasdaq 5M result is 1.3333 times its price-based R (an old 0.75 factor was divided out of the result but not out of the risk).
- Fix: rebuild the stream without the 1/0.75 factor and regenerate the report tables.
- Add an automatic check: for each EA, the median full stop-out must sit between -0.98R and -1.05R. Fail the build if not.
- Check: 13-EA 5-year total about +792R and profit factor about 1.38 (report today: +817R, 1.36). Nasdaq 5M alone about +74.8R.

### 4. H1, H2, H3: the ways the guard can let an account pass FTMO's real limits
- H1 `CalyxFTMOGuard.mqh:174`: derive the daily-loss anchor from deal history (Prague midnight balance), never the balance at install.
- H2 `Account-Helpers.ps1:46-49`: refuse "NEW" when the account history has trades; require or rebuild the high-water mark and best day for "CONTINUE".
- H3 guard lines 129-187: only a recognised reward withdrawal may lower the 10% floor; any other non-trade deal raises an alert instead of silently stopping entries.
- Check: tester or practice runs that show each case (mid-day reinstall, NEW on a traded account, a deposit) handled correctly, with the log lines.

### 5. H4, H5, H7: closes, retries, alerts
- H4: closes, stop moves and time exits never go through the entry lock; retry the lock for 1 to 2 seconds. A 15:55 flat must not slip into the next session.
- H5: keep the setup and retry the entry for a few seconds; make the 60 s wait per EA, not account-wide.
- H7: resolve the "uncertain" latch from positions and deal history, and send a push alert whenever any latch is set.

### 6. H6, H8: pending orders and the Relative Strength installer
- H6 guard lines 220-247: count pending orders as open risk (as the report says), or refuse to install while any exist; alert when entries are blocked.
- H8: the installer must skip Relative Strength when the phase is Challenge, and print the final roster.

### 7. The four EA-specific defects (Annex A has the lines)
- 03 3 Way Gold `:124-136`: rebuild partial-close and trailing state correctly after a terminal restart; a second 50% partial must never fire.
- 06 XAU RSI VWAP: reset VWAP on a fixed UTC day, not the broker day, and add a spread filter around rollover.
- 10 Gold Breakout QL: keep the breakout level until the order is confirmed, so a rejected entry does not lose the setup.
- 09 Asia Breakout: covered in step 2.

### 8. Make the guarded results reproducible
- Add the missing files to the package: the guard replay engine that `guard_f13.py` loads, the no-guard engine and `FREEZE_DISCLOSURE.json`.
- Re-run the guarded challenge and funded simulations with the corrected sizing (step 1) and roster (steps 2 and 6). Show old and new pass rates side by side.

### 9. Forward test before any paid challenge
- Run the frozen roster forward on FTMO prices on a practice account from today. No paid challenge during this step.
- Judge it only after at least 30 trades per EA group. Then decide on the challenge, the floor stop and Relative Strength.

## Never

- Never run the no-guard version on an account with a daily loss rule (C4: it can break FTMO's 3% daily limit at 0.5% a trade).
- Never raise risk above what the step says to "make up" for a weak result.
- Never mark a step done without its check.

---
Prepared by Prince, CoTrader (founder@cotrader.pro), as a companion to the Best 1-Step audit of 9 December 2026. Backtests and simulations of past data only. Nothing here is a forecast or investment advice.
