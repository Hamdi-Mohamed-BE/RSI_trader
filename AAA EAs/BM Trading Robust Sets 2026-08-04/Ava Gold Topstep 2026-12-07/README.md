# Ava gold bots + Topstep vs IQ Capital (gold and Nasdaq), 2026-12-07

Research only. Nothing installed, traded or pushed. The live Ava and normal MT5 terminals were not touched; only the isolated copy `_Backtests/MT5-Ava-Futures-20260909` was used.

## Owner requests
- "now do the same for the gold bots on Ava"
- "compare it to iq capital rules too"
- "both gold and nasdaq"

## Method
- **Native runs** (`study.py`):
  - Ava CME continuous gold GCEc1 (100 oz), FIXED 1 contract, $50k, native Model 1 (1-minute OHLC), 150 ms, 2024-03-01 → 2026-12-05.
  - Ava gold history only starts 2024-02-28 (quality ~65-68%), so this is only 2.75 years.
  - Bots = the Best 1-Step gold EAs (underlying strategy sources + package inputs), with the Nasdaq study's tick-rounding / 1-contract header.
  - Research-copy edits, so a 1-contract signal is never dropped:
    - GBQL: minimum lot instead of 0.
    - RSI VWAP: the round-down skip removed.
    - 3 Way Gold: the hedging-account check removed. Ava is netting; only the breakout module is enabled, so there is one position at a time. The first run made 0 trades and is kept in `native-INVALID-netting/`.
  - **ORB VP Volume Confirmed is NOT tested**: its volume profile needs real ticks; Model 1 has none (error 4014 on every bar). The run is in `native-INVALID-noticks/`. Real gold ticks for 2.75 years do not fit on C:.
- **Prop replay** (`props.py` → `PROPS.json`, `table.py` → `TABLES.md`):
  - MGC = GC P&L / 10, $2.00 commission round trip; MNQ = NQ / 10, $1.50. Stress = +1 tick per side.
  - Intraday marks every 5 minutes from the CFD M1 bars (XAUUSD / USTEC, ends 2026-11-27).
  - Positions still open at the firm's close are closed at the CFD close: Topstep 15:10 CT, IQ 16:45 NY.
  - Nasdaq ledgers = `Ava Nasdaq Topstep 2026-12-07/native` (unchanged).
  - Engine check vs the Nasdaq study: stops identical on every trade. Remaining difference = 15 ONB trades that were still open after 15:10 CT (4 held overnight); the old replay did not flatten them, this one does. Topstep ONB 1 MNQ pass ≤120 d: 30.7% old → 25.8% now.
  - Starts every weekday; challenge horizon 120 trading days, funded 250. Funded payouts use the KEEP policy (never withdraw below $2,000).
  - Sizes tried: 1 / 2 / 3 micros, $200 / $300 / $400 risk. The tables show the best size per plan (highest pass ≤120 d with fail ≤25%), which is an in-sample choice.

## Rules used
**Topstep 50K** (help.topstep.com, as in `Topstep Futures Best 1-Step 2026-12-07/sim.py`):
- $3k target; $2k end-of-day trailing max loss, but an INTRADAY touch fails; locks at the start balance.
- Best day < 55% of profit; at least 2 days; optional $1k DLL.
- Funded (XFA): 2 minis (assumed tier); Standard payouts (5 × $150 days, cap $2k) or Consistency payouts; 90% split.

**IQ Capital 50K** (official support.iqcapital.io articles, read 2026-12-07; links below):
- Common to all plans:
  - $3k target; $2k drawdown, end of day only ("No intraday traps").
  - Flat 16:45 NY; 5 minis / 50 micros.
  - At least one trade every 8 calendar days. Counted here as "needs a manual micro trade", not as a fail.
  - News allowed; own EAs with source code allowed; no hedging.
- Plans:

| Plan | Challenge | Funded |
|---|---|---|
| **Core** | No DLL; max position loss 1% ($500); 3rd position-loss breach = account closed | Max position loss 0.5% ($250) |
| **Core-DLL** | $1,000 DLL (day locked) | 30% consistency; payout after 10 active days; max 50% of profit; caps $1.5k / $2k / $2.5k; $25k total; 90% |
| **Rapid** | 40% consistency | 3D variant: payout every 3 days, 40% consistency, cap $2k, 5 payouts then closed, 80% |
| **Flex** | $1,300 DLL, 50% consistency | Payout after 5 days of ≥ $250; 50% of profit; caps $1k → $2k; 5 payouts then closed; 90% |

- Price, per the official pages: Core / Rapid 50K $135; Core also lists a $129 activation fee, or a variant without it. Flex $139.
- ASSUMED (not stated):
  - Before the first payout, the drawdown trails and stops at the start balance; after it, it is fixed at the start balance (stated).
  - Rapid payout = all profit above the keep level.
  - Flex DLL works like Core-DLL.
- Fees are not modelled for either firm.

## Raw gold per 1 MGC

Two versions:
- Native = held overnight as the EAs do. Times are UTC = Ava server.
- Flat = closed at 15:10 CT for Topstep (IQ 15:45 CT is nearly the same).

| Bot | Native trades (/month, /day) | Native net / PF / closed DD | Flat 15:10 CT net / PF / DD | Last 12 m native | Held overnight |
|---|---|---|---|---|---|
| EMA3 | 121 (3.7, 0.17) | +$15,665 / 1.36 / $9,425 | +$9,848 / 1.95 / $2,278 | +$12,148 PF 1.49 | 94% |
| 3 Way Gold (breakout) | 94 (2.8, 0.14) | +$8,242 / 1.66 / $3,149 | +$1,909 / 1.25 / $1,432 | +$5,680 PF 1.76 | 60% |
| XAU RSI VWAP | 90 (2.7, 0.13) | −$689 / 0.95 / $4,154 | +$236 / 1.03 / $2,332 | −$1,036 PF 0.88 | 24% |
| Asia Breakout | 108 (3.3, 0.16) | +$10,862 / 1.68 / $5,194 | +$672 / 1.06 / $3,274 | +$4,925 PF 1.44 | 55% |
| Gold Breakout QL A | 211 (6.4, 0.30) | +$10,188 / 2.02 / $1,388 | +$5,498 / 1.52 / $1,502 | +$4,715 PF 2.32 | 9% |

Per-year rows: `TABLES.md`. Flat versions of the Nasdaq bots: `FLAT_RAW.txt`.

Forced day-flat (the futures prop rule) removes most of the Asia Breakout and 3 Way Gold edge. Only EMA3 (fewer big swings, lower DD) and GBQL keep a clear edge flat. RSI VWAP has no edge on Ava gold.

## Prop results: 50K, base costs, every weekday start

Gold groups start 2024-03; Nasdaq groups start 2021-03; combos with gold start 2024-03. Paid = trader share in 250 funded days, KEEP policy.

| Bot / combo | Plan, best size | Pass ≤60 / ≤120 d | Fail | Median days | Funded: any payout / breach / mean paid |
|---|---|---|---|---|---|
| **ONB + MOM + GBQL** | Topstep, 1 micro each | 42 / **91%** | **0%** | 65 | 100% / 0% / **$5,943** |
| | IQ Core-DLL, 1 micro | 45 / **91%** | 0% | 61 | 100% / 0% / $2,167 |
| | IQ Flex, 1 micro | 41 / **91%** | 0% | 66 | 100% / 0% / $4,842 |
| | IQ Rapid, 1 micro | 33 / 83% | 0% | 71 | 100% / 0% / $3,525 |
| | IQ Core, 1 micro | 45 / 89% | 0% | 60 | 38% / **100%** / $328 |
| ONB + MOM | Topstep $400 risk | 44 / 76% | 21% | 53 | 79% / 61% / $5,412 |
| | IQ Core-DLL $400 | 53 / 81% | 17% | 48 | 77% / 22% / $1,487 |
| | IQ Flex $400 | 40 / 73% | 18% | 56 | 83% / 34% / $4,022 |
| ONB + MOM + Gold all 5 | Topstep 1 micro | 51 / 76% | 24% | 46 | 73% / 81% / $3,805 |
| | IQ Core-DLL 1 micro | 53 / 79% | 21% | 46 | 73% / 27% / $2,223 |
| Gold Breakout QL A alone | Topstep 2 MGC | 23 / 37% | 6% | 49 | 82% / 18% / $1,979 |
| | IQ Core-DLL 3 MGC | 36 / 61% | 7% | 50 | 71% / 20% / $897 |
| | IQ Flex 3 MGC | 22 / 41% | 8% | 58 | 87% / 12% / $2,277 |
| EMA3 alone | Topstep + DLL 2 MGC | 19 / 41% | 19% | 64 | 45% / 56% / $1,650 |
| | IQ Core-DLL 2 MGC | 31 / 50% | 17% | 48 | 37% / 54% / $311 |
| Gold all 5 | any firm, $200 risk | 7 / 19% | 0% | 70 | 74-79% / 0% / $473-993 |
| Asia Breakout / 3WG / RSI VWAP alone | any | ≤ 14% | | | not useful |
| Nasdaq 5M DI ON alone | Topstep $200 | 12 / 35% | 20% | 74 | 66% / 48% / $1,597 |
| | IQ Core-DLL 1 MNQ | 36 / 58% | 24% | 48 | 63% / 51% / $1,247 |
| Overnight Bias ORB alone | Topstep / IQ $400 | 20 / 50% | 17-20% | 66 | Topstep 79% / 47% / $3,005; IQ Flex 84% / 30% / $2,553 |
| Morning Momentum alone | IQ Core / Core-DLL 3 MNQ | 30-32 / 61-62% | 5-6% | 58-62 | Core-DLL 40% / 9% / $622; Topstep 75% / 35% / $2,372 |

All six plans × all sizes × base / stress, plus the 2025+ start subset: `TABLES.md` / `PROPS.json`. In the 2025+ starts, Nasdaq 5M alone reaches 78-82% pass on both firms, the best recent regime.

## Topstep vs IQ Capital: what differs

1. **Passing.** Pass rates are about the same. IQ's end-of-day-only drawdown gives slightly fewer fails. IQ Core-DLL passes fastest, about 5 days quicker than Topstep on most groups.
2. **IQ Core (position-loss plan) is unusable funded for these bots.** The 0.5% = $250 maximum loss per position is hit three times → account closed. Funded breach is 97-100% on almost every group.
3. **Funded payouts.**
   - Topstep pays the most: no 10-day or 30% rule. But on Topstep the intraday trailing loss breaches the losing-streak bots more often.
   - IQ Flex is the best IQ plan for payouts. IQ Core-DLL pays least: 10 active days + 30% consistency + max 50% per request → median $1,350 in 250 days.
   - IQ Rapid gives 80% and closes after 5 payouts.
4. **Inactivity.** IQ needs a trade every 8 calendar days. Gold-only and low-frequency bots (MOM, 3WG) need a manual micro trade in most starts. Combos with Nasdaq bots rarely need one (0-30%).
5. **News.** IQ allows news trading. Topstep's news rules are not modelled in either.

## Recommendation (in-sample)
- **ONB + MOM + Gold Breakout QL A, 1 micro each** is the best combination found for both firms:
  - about 91% pass within 120 days, 0% fail, median 61-66 days;
  - funded: no breach in 250 days;
  - Topstep pays the most (mean $5.9k); IQ Flex $4.8k; IQ Core-DLL $2.2k.
  - Different contracts (MNQ / MGC) do not net, so the lanes don't block each other.
- On IQ Capital, use **Flex** (more payout) or **Core-DLL** (faster pass), never Core.
- Caveats:
  - Gold evidence covers only 2024-03 → 2026-11, the gold bull market.
  - GBQL was fitted on 2019-23 CFD data; its OOS has been viewed.
  - Ava gold data quality is ~65-68%, Model 1.
  - The flat close uses CFD prices.
  - Fees and Topstep news rules are not modelled; the size is chosen in-sample.

## Sources (IQ Capital, official)
- [Core challenge](https://support.iqcapital.io/en/articles/14964304-core-futures-challenge), [Core funded](https://support.iqcapital.io/en/articles/14964929-core-futures-funding)
- [Core-DLL challenge](https://support.iqcapital.io/en/articles/16087436-core-dll-futures-challenge), [Core-DLL funded](https://support.iqcapital.io/en/articles/16088276-core-dll-futures-funded)
- [Rapid challenge](https://support.iqcapital.io/en/articles/16087696-rapid-futures-challenge), [Rapid funded](https://support.iqcapital.io/en/articles/16088278-rapid-futures-funded)
- [Flex](https://support.iqcapital.io/en/articles/18320032-new-flex-plan-challenge-funded), [Core rewards](https://support.iqcapital.io/en/articles/15005697-performance-reward-core-core-dll)
- [Prohibited practices (flat 16:45 NY, no overnight)](https://support.iqcapital.io/en/articles/15001521-prohibited-trading-practices), [Allowed practices (EAs)](https://support.iqcapital.io/en/articles/15001540-allowed-trading-practices), [Position sizes](https://support.iqcapital.io/en/articles/14941827-position-sizes-futures), [News](https://support.iqcapital.io/en/articles/15002105-news-trading), [Plan list](https://www.iqcapital.io/futures)
- Third-party summaries such as PropFirmMap conflict with the official pages on DLL size, activation fee and time limit; the official pages were used.
