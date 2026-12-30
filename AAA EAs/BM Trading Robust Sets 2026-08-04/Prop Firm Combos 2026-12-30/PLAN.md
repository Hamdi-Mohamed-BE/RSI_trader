# Prop firm profile combos - PLAN (frozen 2026-12-30, before any result)
Owner 2026-12-30: "do more research and find good profile combos we can use on pipfunding and other prop firms".
"PipFunding" = FundingPips (no firm called PipFunding found; Google's own match is FundingPips) - to confirm with the owner.

## Rules that decide which combos are allowed (official pages / firm emails, RULES_CHECK_2026-12-24.md, CLAUDE.md 2026-12-24/25/28)
- FTMO: hedging ACROSS accounts strictly prohibited, incl. opposite positions on different accounts at ANY firm or broker. Same trades on several own FTMO accounts OK up to $400k.
- FundingPips: hedging (also inside one account) and opposite account trading forbidden; NO VPS (EAs must run on an own PC); Master accounts need the Swing add-on
  (+10% fee, $10 / lot on FX + metals, leverage metals / indices 1:5) to hold overnight / weekend; news +-5 min soft breach; own EA with proof.
- FundedNext: EAs only below $50k with a paid non-refundable EA add-on (price unknown, NOT modelled); no identical trades across FN accounts; no cross-account opposite positions.
- The5ers High Stakes: one $100k account; copy / coordinated trading across accounts prohibited (unclear for own EAs on other firms -> flagged).
- OVERLAP.json (computed before this plan's sims): every pair of DIFFERENT profiles (Steady, Current, Best Plus 16, A, B, Aggressive) holds opposite same-symbol positions at
  the same time on 84-505 days in 2022-26 -> two different profiles on two accounts break the FTMO / FundingPips / FundedNext cross-account rule (unless a cross-account
  no-opposite rule existed; it does not). Inside one account Steady itself holds 438 opposite pairs (FTMO allows it, FundingPips does not).
- Therefore the allowed multi-account combos are:
  (a) COPY: the same profile on several firms, every account with the no-opposite rule ON (identical trades, never opposite);
  (b) SPLIT: Steady split by symbol: US100 EAs on one account, gold / USDJPY / BTC EAs on another (no shared symbol -> no opposite possible, no identical trades).

## Profiles (streams; FTMO prices from 2022, 2020 FTMO / Dukascopy, 2021 Exness = S20_STDNAS)
- STD = Steady 12 as installed (14 lanes). STD_NO = STD with the in-account no-opposite rule (a later opposite same-symbol entry is skipped, as the CNO shim does live).
- NDX = Steady US100 lanes (Nasdaq 5M, NEB, ONB, Morning Momentum, NQ Box B2, ORB VP VC, Selective V3) [+ _NO].
- GJB = Steady gold / USDJPY / BTC lanes (Range Breakout, Donchian, Gold Breakout, RSI VWAP, BTC Breakout, USDJPY London, Gotobi) [+ _NO].
- Reference single-account profiles: PA, PB (Three Profiles 2026-12-24 streams, Exness-based) [+ _NO].
- FundingPips streams: _NO version + Swing commission $10 / lot round turn on XAUUSD and USDJPY (stream has $6 / $5) - assumption ($10 per side would be worse).

## Firms (Three Profiles firm_guards/common.py, rules checked 2026-12-24)
FTMO 1-Step $100k (installed Steady guard NEW_US2, fee $463, frozen Best Profile Search engine) - FTMO 2-Step $100k - FundingPips Standard $100k + Swing (fee 652 x 1.1)
- FundingPips Pro $100k + Swing (466 x 1.1) - The5ers High Stakes $100k (4% / 8%, fee $405) - FundedNext 2-Step $25k (EA add-on fee not modelled).
Risk 0.5% per EA (owner rule). Guard per (profile, firm, phase) for the non-FTMO-1-Step firms = Three Profiles search.py grid and objective (dev = challenge starts 2020-23 every 2nd day,
funded starts 2020-22 every 3rd day); FTMO 1-Step uses the installed guard as is.

## Evaluation
- Per (profile, firm): challenge pass <= 60 / 180 d, lost; funded median 3-year income, lost 12 / 36 m; history split dev 2020-23 / 2024-25 starts.
- Combos: one 3-year path per start (every 3rd day 2020-01-02 -> 2023-12-29), each account rebuys after a loss (fee each time), rewards every 30 days, all accounts from the same
  start date (keeps their correlation). Report per combo: net 3-year income (mean / median / p10), fees, P(at least one account funded <= 60 / 90 d), P(net < 0).
- Ranking: median net 3-year income per combo, then p10. Everything in-sample (EA settings, profiles and guard grids used this history); 2021 Exness, 2020 partly Dukascopy.
