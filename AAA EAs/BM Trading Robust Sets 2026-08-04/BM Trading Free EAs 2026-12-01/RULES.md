# BM Trading free EAs on 5 markets: raw screen (frozen 2026-12-01, before any run)

Owner 2026-12-01: "download them and test on all 5 markets and find best profile" (bmtrading.de/en/expert-advisors).

## EAs
Downloaded from bmtrading.de/PartnerBroker/[IC] *.zip into `download/` (zip sha in DOWNLOADS below). EX5 only; inputs come from the bundled PDFs and the tester report.
- Go Long, Turnaround Tuesday, Ninja Turtle Scalper, The Fisherman, ATR Candle Breakout.
- Range Breakout (`../Range Breakout EA/`, sha b426c3dfc158), version F from the 2026-11-26 replication.
- The site says the EAs can be tested without limit in the Strategy Tester; live use needs his licence. Four Edge (paid) is not tested.

## Markets (Exness, isolated tester, server = UTC)
- XAUUSD, BTCUSD, US30, USTEC (from 2019-07-16), DE30 (= DE40).
- Period 2019-01-01 -> 2026-11-28, Model 1, $10k, 150 ms.

## Settings
- **Defaults** from each EA, except risk:
  - Go Long / Turnaround Tuesday: Volume=2 (percent), RiskPercent 1.
  - The Fisherman: percent of BaseMoney 10000, RiskPercent 1, so $100.
  - Ninja Turtle: VolumeMode=1 (money), Volume 100.
  - ATR Candle: InpRiskAmount 100.
  - Range Breakout: money $100.
- So 1R = about $100 everywhere; R = net / $100. This is approximate for the percent-of-balance EAs (Go Long, TT).
- **Clock:** default times are used AS GIVEN on the UTC server. His server is EET (UTC+2/+3), so all times run 2-3 h earlier in UTC.
  - Daily-hold EAs barely depend on the exact hour.
  - Range Breakout is the exception: the version F times are shifted -2 h, as in the replication; only one shift is used here.
- **Chart period:** M15. The EAs' own timeframe inputs (H1 / H4 / D1) keep their defaults.
- No optimisation. This is a raw screen only.

## Gate per EA x market (raw)
- PF >= 1.15.
- Development and validation (data_split on 2019-01-01 -> 2026-11-28) both > 0. OOS is reported.
- Still positive without the 5 best days.
- At least 1 trade a month.
- Three-way MC resample red <= 5%.

## Profile
- Every passing EA x market enters the "BM profile".
- Reported: the combined ledger (R, PF, DD, trades / month / day, years, daily correlation) and three-way MC.
- The profile is selected on the whole history (in-sample by construction): that is the main caveat.

## DOWNLOADS
- ATR Candle Breakout EA.zip: sha256 5efd056bf830
- Go Long EA.zip: sha256 a2a0989caaf1
- Ninja Turtle Scalper EA.zip: sha256 eed1cf6180dd
- The Fisherman EA.zip: sha256 cc1de4daf97c
- Turnaround Tuesday EA.zip: sha256 ca2316328484
- ATR Candle Breakout EA.ex5: sha256 c5c35c8ed6c6
- Go Long EA.ex5: sha256 e64cfedcd00a
- Ninja Turtle Scalper EA.ex5: sha256 21157526b462
- The Fisherman EA.ex5: sha256 7f9becc9afeb
- Turnaround Tuesday EA.ex5: sha256 0670e7b573c0
