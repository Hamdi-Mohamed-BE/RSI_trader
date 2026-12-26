# Best FTMO profile yet (2026-12-21)

The best FTMO profile found so far = Best 1-Step (BEST1STEP-20261221-DONCHIAN-12EA: Gold Donchian Scalper replaced 3 Way Gold on 2026-12-21).
This folder only holds the two launchers; the tested EAs, guard and installers stay in
`BM Trading Robust Sets 2026-08-04/_00 Live profiles/Best 1-Step` and `.../Packages/Best1Step` (keep this folder inside the repository).

| File | Use it for |
|---|---|
| `Best FTMO - guard (Challenge or Funded).bat` | FTMO 1-Step accounts. Asks Challenge or Funded + risk, applies the best rules for that phase (below). |
| `Best FTMO - no guard.bat` | Normal / personal account (e.g. Exness). No prop limits; risk = % of the current balance per trade on every EA. |
| `Install-Guarded.ps1` | Phase rules table used by the guard BAT. |

## The 12 EAs
Nasdaq 5M Momentum (DI ON), USDJPY London Momentum, Gold Range Breakout (replaced Gold EMA3 Trend on 2026-12-26), Nasdaq ORB Selective, Gold RSI VWAP, Gold ORB Volume,
Nasdaq Overnight Bias ORB, Gold Channel Breakout (buy + sell stops), Nasdaq Morning Momentum, USDJPY Gotobi Day, Nasdaq Efficiency Breakout, Gold Donchian Scalper.

## Rules per phase (FTMO's own pages, read 2026-12-21)
| Rule | Challenge | Funded (FTMO Account) |
|---|---|---|
| Daily loss 3%, max loss 10% trailing (end of day), best day 50% | enforced by the guard | same |
| News +-2 min (high impact) | allowed -> news guard OFF | forbidden -> news guard +-2 min + daily calendar task |
| Weekend / breaks > 2 h | allowed by FTMO; kept ON here (holding tested worse, below) | must be flat -> weekend / holiday flat ON |
| Risk per trade | asked, Enter = 0.5% | asked, Enter = 0.5% |
Both phases (FTMO forbidden practices): no hyperactive EAs, no third-party / copy access, no hedging to game the consistency rule, no "gap trading"
(opening trades <= 2 h before a market closes for >= 2 h). The weekend-flat helper closes positions 30 min before the break but does NOT yet block new
entries in the last 2 hours (open point).

## Challenge weekend holding (tested 2026-12-21 with the previous roster incl. 3 Way Gold, guarded 1-Step $100k 0.5%, Monte Carlo)
| | pass <= 60 d | pass <= 180 d | lost | median days |
|---|---|---|---|---|
| weekend flat (used) | 48.6% | 88.7% | 7.9% | 54 |
| hold over weekends | 46.5% | 87.0% | 8.9% | 58 |
Holding adds ~33R over 7.4 years but weekend gaps cause more limit breaches, so the challenge stays flat too. Details: `BM Trading Robust Sets 2026-08-04/FTMO Phase Rules 2026-12-21/RULES.md`.

## Expected results (in-sample, native runs 2020-01-01 -> 2026-12-15, FTMO 1-Step $100k, guard, 0.5% per EA, Monte Carlo)
- Challenge: pass <= 30 / 60 / 90 / 180 days 17.9 / 49.1 / 70.5 / 90.1%, account lost 7.1%, median 57 days (previous roster: 19.7 / 47.1 / 68.2 / 89.0%, 7.5%, 57 days).
- Funded (reinstall after each reward): $4,319 per month while alive (median), 3-year total median $103.9k, lost within 12 months 28% (previous roster: $4,097, $94.0k, 28%).
- Backtest: 80.6 trades / month (3.71 / day), +1,016.8R, PF 1.39, closed DD 40.9R, worst day -5.81R.
Backtests are not forecasts. Before every install: MT5 open and logged in, Algo Trading OFF; turn it ON yourself after checking the charts.
