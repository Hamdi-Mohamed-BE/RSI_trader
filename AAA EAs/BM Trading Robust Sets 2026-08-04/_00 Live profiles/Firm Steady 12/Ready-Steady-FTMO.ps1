# READY STEADY FOR FTMO 1-STEP (owner 2026-12-29: "the steady profile guard asks so many questions; 1 challenge bat with the best guard for the challenge rules,
# 1 funded bat with the best guard for the funded rules; show the approx risk per EA; ask only the risk %; know the current balance and adjust the risk dynamically").
# Called by the two BATs in "AAA EAs/New Profiles/Steady 12/FTMO 1-Step" with -Phase Challenge or -Phase Funded. The ONLY question is the risk % (Enter = 0.5).
# Everything else is fixed to the simulated / FTMO-checked settings (FTMO Phase Rules 2026-12-21/RULES.md, ftmo.com pages):
#   both phases : FTMO 1-Step limits (10% target, 3% daily, 10% max loss trailing the highest end-of-day balance, best day <= 50%), all 14 Steady charts,
#                 Nasdaq 5M DI ON / USDJPY DI ON / Nasdaq factor 1 / ATR6 stop, total open risk <= 2.5% of the balance if every stop is hit, 3x per symbol (USTEC 2%),
#                 shrink-to-fit, daily reserve 2.5%, best-day stop 4.9%, floor buffer OFF (agreed 2026-12-04 and the simulated setting: entries continue down to the FTMO
#                 floor), minimum lot when it risks <= 1.5x the budget (agreed 2026-12-04), no-opposite OFF (FTMO allows buy + sell inside ONE account; it forbids opposite trades ACROSS accounts),
#                 weekend / holiday flat ON (FTMO lets the challenge hold, but the sim with weekend holds passed LESS: weekend gaps hit the 3% daily limit)
#   Challenge   : news guard OFF (FTMO: news trading is allowed in the evaluation)
#   Funded      : news guard +-2 min (FTMO funded Standard rule) + news calendar download + daily Windows task "Calyx News Calendar"
# Automatic (read-only probe of the running MT5 terminal): balance, currency, NEW vs CONTINUE (any trade in the deal history = CONTINUE, account size = first deposit,
# highest end-of-day balance and best day rebuilt from the history). Risk per trade = the chosen % of the CURRENT balance (the guard re-reads the balance on every entry).
# The installer still asks you to TYPE one confirmation line (login / currency / phase) before it closes and restarts MT5: that is the wrong-account safety check.
[CmdletBinding()]
param([Parameter(Mandatory = $true)][ValidateSet('Challenge', 'Funded')][string]$Phase, [double]$Risk = 0, [switch]$Priority, [switch]$ValidateOnly)
# 2026-12-30 owner: -Priority = P5 priority close (the 'P5 priority' one-click BATs): when an entry has no room, close lower-ranked OTHER EA positions at >= +0.5R open profit
# (lowest rank first) until it fits. Ranking = 2022-23 average R per trade. Later 2026-12-30: only Morning Momentum, ONB and NEB may trigger it (P5_THREE.json). Owner decision against the checks (2017-2020 worse, ranking-sensitive): Current vs Steady 2026-12-30/P5_CHECKS.json
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$news = Join-Path (Split-Path -Parent $here) 'Calyx News Guard'
$updaterBat = Join-Path $news 'Update News Calendar.bat'
$installer = Join-Path $here '1-Step\Install-Steady12-Firms.ps1'
foreach ($p in @($updaterBat, (Join-Path $news 'Register-NewsCalendarTask.ps1'), $installer)) { if (-not (Test-Path -LiteralPath $p)) { throw "Missing file: $p" } }
$inv = [Globalization.CultureInfo]::InvariantCulture
$newsMode = if ($Phase -eq 'Funded') { '2' } else { 'OFF' }

Write-Host ''
Write-Host ("STEADY 12 - FTMO 1-STEP {0} - 14 EAs, best guard for the {0} rules{1}" -f $Phase.ToUpperInvariant(), $(if ($Priority) { ' + P5 PRIORITY CLOSE' } else { '' })) -ForegroundColor Green
Write-Host 'Before you start: MT5 open and logged in on the FTMO account, Algo Trading OFF, no other copy of these EAs running on it.' -ForegroundColor Yellow
Write-Host ''
Write-Host 'FTMO RULES FOR THIS PHASE (ftmo.com, checked 2026-12-21 / 12-24):' -ForegroundColor Cyan
Write-Host '  daily loss 3% (from the 00:00 Prague balance) | max loss 10% below the highest end-of-day balance (it trails, never locks) | best day <= 50% of total profit'
if ($Phase -eq 'Challenge') {
    Write-Host '  target +10% | weekend holding ALLOWED | news trading ALLOWED'
} else {
    Write-Host '  no target | positions must be CLOSED before breaks > 2 h (weekends / holidays) | no trades 2 min before / after high-impact news on that symbol'
}
Write-Host '  both phases: no opposite trades ACROSS accounts, no copy trading, keep all FTMO accounts on these EAs <= $400,000'
Write-Host ''
Write-Host 'GUARD SETTINGS APPLIED (fixed, as simulated):' -ForegroundColor Cyan
Write-Host '  all 14 Steady charts | open risk <= 2.5% of the balance if every stop hits | per symbol 1.5% (Nasdaq 2%) | entries shrink to fit the room left'
Write-Host '  stops new entries at a 2.5% daily loss and on a +4.9% day (best-day rule) | floor buffer OFF (as agreed / simulated) | no daily entry / loser count limit (removed 2026-12-29: passed more in the tests)'
Write-Host '  minimum lot only if it risks <= 1.5x your risk, else skipped | Gold Breakout always places its stop orders'
if ($Priority) {
    Write-Host '  P5 PRIORITY CLOSE ON (3 EAs only): when a Morning Momentum, Overnight Bias ORB or NEB signal has no room, the guard CLOSES other EAs'' open trades' -ForegroundColor Yellow
    Write-Host '  at >= +0.5R profit (lowest rank first) until it fits. The other 11 EAs never close anything; the three never close each other.' -ForegroundColor Yellow
    Write-Host '    Rank (best first): NQ Box B2, Morning Momentum, NEB, Gotobi, ONB, ORB VP VC, USDJPY London, Donchian, Nasdaq 5M, Gold Breakout, RSI VWAP, BTC Breakout, Range Breakout, Selective V3' -ForegroundColor Yellow
    Write-Host '    Tests: 2022-25 more money and faster passes, but WORSE on untouched 2017-2020 (challenges lost 8.7 -> 15.7%) and sensitive to the ranking. Manual trades are never closed.' -ForegroundColor Yellow
}
Write-Host ("  weekend / holiday flat ON | news guard {0} | Nasdaq 5M and USDJPY DI filters ON | no-opposite OFF" -f $(if ($newsMode -eq 'OFF') { 'OFF (allowed in the challenge)' } else { '+-2 min' }))

if ($Risk -le 0) {
    if ($ValidateOnly) { $Risk = 0.5 }
    else {
        Write-Host ''
        Write-Host 'RISK PER TRADE (% of the CURRENT balance; the same for every EA; follows the balance up and down):' -ForegroundColor Cyan
        Write-Host '  0.5  = recommended (the tested setting: Steady never lost a challenge or a funded account in the 2022-2025 tests)'
        Write-Host '  0.3 - 0.4 = slower, more room under the 3% daily limit | above 0.5 = untested for Steady, more risk of hitting the limits'
        $a = (Read-Host 'Risk % per trade [0.5]').Trim().Replace(',', '.')
        if (-not $a) { $Risk = 0.5 }
        elseif (-not [double]::TryParse($a, [Globalization.NumberStyles]::Float, $inv, [ref]$Risk)) { throw 'Type a number with a decimal point, e.g. 0.5' }
    }
}
if ($Risk -lt 0.1 -or $Risk -gt 1.0) { throw 'Risk must be between 0.1 and 1.0 %.' }
$riskText = $Risk.ToString('0.###', $inv)

if ($Phase -eq 'Funded' -and -not $ValidateOnly) {
    Write-Host ''; Write-Host 'News calendar (needed by the funded news guard) + daily update task' -ForegroundColor Cyan
    & cmd.exe /c "call `"$updaterBat`" -Quiet"
    if ($LASTEXITCODE -ne 0) { throw 'News calendar download FAILED: the funded news guard cannot work without it. Fix the internet connection and run this again. Nothing installed.' }
    $null = & (Join-Path $news 'Register-NewsCalendarTask.ps1')
}

Write-Host ''; Write-Host 'Reading the account and installing (the next screen shows the balance, the account state and the approx risk of every EA)' -ForegroundColor Cyan
$a2 = @('-Firm', 'FTMO_1S', '-Phase', $Phase, '-RiskMode', 'PERCENT', '-RiskValue', $riskText, '-NasdaqDIFilter', 'ON', '-UsdJpyDIFilter', 'ON', '-NasdaqStopVersion', 'NEW',
        '-NasdaqRiskFactor', '1', '-TotalRiskCap', '4.5', '-SymbolRiskCap', '3', '-WeekendFlat', 'ON', '-NoOpposite', 'OFF', '-NewsGuard', $newsMode, '-MinLot', '1.5', '-FloorStop', 'OFF', '-DailyLimits', 'OFF', '-PriorityClose', $(if ($Priority) { 'ON' } else { 'OFF' }))
# no -Interactive and no -AccountState: the installer picks NEW (no trades yet) or CONTINUE (rebuilt from the deal history) by itself and asks no per-EA questions
if ($ValidateOnly) { $a2 += '-ValidateOnly' }
& powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File $installer @a2
$code = $LASTEXITCODE
Write-Host ''
if ($code -eq 0 -and -not $ValidateOnly) {
    Write-Host ('DONE. In MT5 check: 14 EA charts + Calyx Weekend Flat' + $(if ($newsMode -ne 'OFF') { ' + Calyx News Guard' } else { '' }) + ', then turn Algo Trading ON yourself.') -ForegroundColor Green
    if ($Phase -eq 'Challenge') { Write-Host 'When the challenge is passed, FTMO gives you a NEW login: run "Steady 12 - FTMO FUNDED" on it.' -ForegroundColor Yellow }
    else { Write-Host 'After a reward FTMO gives you NEW login details: run this funded BAT again on the new login.' -ForegroundColor Yellow }
} elseif ($code -ne 0) { Write-Host ("Installer stopped (exit {0}). Read the message above before running it again." -f $code) -ForegroundColor Red }
exit $code
