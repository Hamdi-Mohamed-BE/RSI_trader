# Good Health profile (GOODHEALTH-20261210)

Owner 2026-12-09: "can you build profile with them??" → no guard + FTMO 1-Step guard; "let me control the risk make ask me and add it in new
folder call it good health"; special cases: "all".

**What it is:** the 31 strategies rated **good** on the Strategy Health board (EA store `data/health/v1`, generated 2026-12-09). The rating is a
recent-performance screen (last 10–100 trades against bootstrap paths of their own history). It is **not** a qualification, and it is not a forecast.

| File | What it does |
|---|---|
| `Good Health - no guard.bat` | Any MT5 hedging account. Risk = % of the CURRENT balance per trade on every EA (asked, Enter = 0.25). No prop limits. |
| `Good Health - FTMO 1-Step guard.bat` | FTMO 1-Step guard (same guard as Best 1-Step, own state key **GHO**). Risk asked (Enter = 0.25%). |

Both installers ask for each EA (Enter = install; `-SkipEAs a,b` skips them without questions). They also ask about weekend flat, no-opposite trades and the news guard, as Best 1-Step does.
Neither installer places orders. Rebuild: `uv run python "<this>/build.py"` from `AAA EAs/EA store` (full rebuild, ~15 min of compiles), or `build.py installer`.

## Risk: why 0.25% is the default
Source: `../../FTMO Good Health 2026-12-09/README.md`. In-sample replay of the health ledgers: closed balance, no guard, no weekend flat. This is optimistic.

| Profile, FTMO 1-Step $100k (MC) | First try | Median days | $/month | Funded accounts lost / 36 m |
|---|---|---|---|---|
| Good Health 31 @ 0.25% | 93.6% | 43 | $5,236 | 1.8 |
| Good Health 31 @ 0.4% | 80.7% (history 59.6%) | 32 | $6,394 | 7.0 |
| Good Health 31 @ 0.5% | 50.7% | 32 | $3,294 | 14.9 |
| Best 1-Step roster @ 0.5% (control) | 90.4% | 39 | $6,162 | 2.6 |

- **Activity:** 31 EAs, 10,479 trades over 5 years. That is 175.7 trades/month, or 5.77 per day.
- **Worst day:** −16.9R, against −7.4R for Best 1-Step. This is why the risk must be about half.
- **Recommendation:** Best 1-Step at 0.5% remains the better profile per account.

## The 31 EAs and where each wrapper comes from
- **FTMO-AnyBroker guarded wrappers (unchanged)**, with the Full EA preset in no guard:
  - XAU RSI VWAP, Gold Overnight VA, DMC Fresh Reaction US100, EMA3, XAU ORB London-NY, Nasdaq Overnight, US100 H1 ORB 13UTC,
    US100 Month End Flow, DMC Current XAU, Nasdaq 5M (REPLACE + live retry, DI asked), US100 ORB NY M30, XAU ORB NY M30.
- **Best 1-Step research edits (unchanged):**
  - Overnight Bias ORB, Gold Band Wave (P4), Gold Breakout QL A (real stop orders), Morning Momentum, Nasdaq Efficiency Breakout,
    Relative Strength, UK100 Monday Dip, Asia Breakout.
- **NEW in this build**, from production sources + the Full EA preset (= the website / health evidence inputs):
  - BTC POC Fibonacci, BTC Top Down FVG Liquidity, XAU Weakness, Sell Nasdaq 15min, ORB Volume Profile, ORB VP Volume Confirmed,
    XAU Elliott Wave 1-2-3, XAU Regime Switch.
  - DMC Fresh Reaction XAU: the Fresh Reaction wrapper with catalog preset 21, as in Best Prop 15.
- **NEW research wrappers:**
  - Noise Band WIDE: tested WIDE SET; budget from the installer.
  - Noise Area (paper rules): see the special cases below.

## Special cases (owner chose to include all)
- **Noise Area has no stop by design.** This build adds a protective stop at the opposite noise-band edge (fixed at entry) and sizes each trade to
  the chosen risk, capped at the paper 1x notional. This is the same assumption as `Best 1-Step Add Noise Area 2026-12-05`, where 7 of 1,511 stops were hit.
  It is a deliberate rule change from the tested paper version, and it uses the live broker clock.
- **XAU Weakness** places real stop orders:
  - No guard: unchanged order path. Its October/November signals were rejected live with "Invalid price" (the level was already passed).
  - Guarded: orders go through the guard's stop-order path WITH every guard check (`FTMOStopOrdersNoChecks=false`). This code path exists but has **never run live**.
- **Sell Nasdaq 15min** (owner removed it from the other profiles on 2026-11-11 for its low win rate):
  - No guard: real sell stop.
  - Guarded: the stop is held in the EA and it sells at market (Core 9 virtual stop).
- **BTC EAs:** BTCUSD symbol aliases were added to both installers. BTC trades at weekends unless weekend flat is ON.

## Checks done
- 31 no-guard and 31 guarded wrappers compiled with 0 errors / 0 warnings. Source packages and production sources were hash-checked before and after the build.
- All 31 had status "good" on the health board at build time.
- Both BATs pass `-ValidateOnly`.
- Native parity (`parity/PARITY.json`; Model 4, real ticks, 2026-08-16 → 11-16, $10k, 1%, each EA alone):
  - The 10 new no-guard wrappers are trade-for-trade IDENTICAL to the production/research EX5: BTC POC Fib, BTC FVG, XAU Weakness, Sell Nasdaq, ORB VP,
    Elliott, Regime Switch, DMC Fresh XAU, Nasdaq Overnight and Noise Band.
  - Noise Area: the same 48 entries (minute + side) and 0 stops hit, but the net is +$258 vs +$507. The added stop sizes each trade to 1% at the band
    (about 0.5x the paper notional here), so profit and loss are both about halved.

**Not proven:**
- The guarded wrappers cannot be backtested, because the guard refuses the tester.
- The interactive question flow was not exercised against a terminal.
- Nothing was installed on any terminal, and nothing was pushed.
- The sims used no weekend flat or news closes.
