# READY BEST PLUS 16 FOR FTMO 1-STEP (owner 2026-12-30: "build the 0.25% 0.20% bat into new bat file").
# Same one-click flow as Firm Steady 12/Ready-Steady-FTMO.ps1, for the 18 Best Plus 16 charts, with the risk found by the 2026-12-30 search
# (Best Plus 16 18 FTMO Sim 2026-12-30: SCREEN.json / FINAL.json / RUN2026.json): Challenge 0.25%, Funded 0.20% of the current balance, total open risk 2.5%,
# daily reserve 2.5%, NO 7 entries / 3 losers a day limit. Every weekday start 2022-2025, FTMO 1-Step $100k (in-sample): pass <= 180 d 96.5%, challenges lost 2.0%,
# funded lost in 12 m 0%, 3-year median $163.4k (installed 0.5% + 7/3: 85.0% / 15.0% / 80.6% / $43.4k); 2026 path 1 challenge, 5 payouts, net $48.3k.
# Called by the two one-click BATs in "AAA EAs/New Profiles/Best Plus 16/FTMO 1-Step" with -Phase Challenge or -Phase Funded. The only question is the risk % (Enter = 0.25 / 0.20).
[CmdletBinding()]
param([Parameter(Mandatory = $true)][ValidateSet('Challenge', 'Funded')][string]$Phase, [double]$Risk = 0, [ValidateSet('OFF', '1.5', '2', '3')][string]$MinLot = '1.5', [switch]$ValidateOnly)   # 2026-12-31 owner: -MinLot (1-Step challenge BAT passes 3)
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$news = Join-Path (Split-Path -Parent $here) 'Calyx News Guard'
$updaterBat = Join-Path $news 'Update News Calendar.bat'
$installer = Join-Path $here '1-Step\Install-BestPlus16-Firms.ps1'
foreach ($p in @($updaterBat, (Join-Path $news 'Register-NewsCalendarTask.ps1'), $installer)) { if (-not (Test-Path -LiteralPath $p)) { throw "Missing file: $p" } }
$inv = [Globalization.CultureInfo]::InvariantCulture
$newsMode = if ($Phase -eq 'Funded') { '2' } else { 'OFF' }

Write-Host ''
Write-Host ("BEST PLUS 16 - FTMO 1-STEP {0} - 18 EAs, risk {1}% (0.25% challenge / 0.20% funded, found by the 2026-12-30 search)" -f $Phase.ToUpperInvariant(), $(if ($Risk -gt 0) { "$Risk" } elseif ($Phase -eq 'Funded') { '0.20' } else { '0.25' })) -ForegroundColor Green
Write-Host ("Minimum-lot fallback: {0}x (when even 0.01 lot risks more than the risk per trade, trade 0.01 if it risks at most {0}x, else skip)" -f $MinLot)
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
Write-Host '  all 18 Best Plus 16 charts | open risk <= 2.5% of the balance if every stop hits | per symbol 3x the risk per trade (Nasdaq 2%) | every buy + sell pending pair counts once | entries shrink to fit the room left'
Write-Host '  stops new entries at a 2.5% daily loss and on a +4.9% day (best-day rule) | floor buffer OFF (as agreed / simulated) | no daily entry / loser count limit (OFF: part of the tested 0.25 / 0.20 setting)'
Write-Host '  minimum lot only if it risks <= 1.5x your risk, else skipped | Gold Breakout always places its stop orders'
Write-Host ("  weekend / holiday flat ON | news guard {0} | Nasdaq 5M and USDJPY DI filters ON | no-opposite OFF" -f $(if ($newsMode -eq 'OFF') { 'OFF (allowed in the challenge)' } else { '+-2 min' }))

$defRisk = if ($Phase -eq 'Funded') { 0.2 } else { 0.25 }
if ($Risk -le 0) {
    if ($ValidateOnly) { $Risk = $defRisk }
    else {
        Write-Host ''
        Write-Host 'RISK PER TRADE (% of the CURRENT balance; the same for every EA; follows the balance up and down):' -ForegroundColor Cyan
        if ($Phase -eq 'Funded') {
            Write-Host '  0.20 = recommended (2022-2025 tests: 0% of funded accounts lost in 12 months, 3-year median $163.4k on $100k)'
            Write-Host '  0.25 = about $750 more a month while it lasts, but 31% of funded accounts were lost within 12 months'
        } else {
            Write-Host '  0.25 = recommended (2022-2025 tests: 96.5% passed within 180 days, median 45 days, 2.0% of challenges lost)'
            Write-Host '  0.20 = slower (median 52 days) but 0% of challenges lost | 0.5 = the old setting: 15% of challenges lost'
        }
        $a = (Read-Host ('Risk % per trade [{0}]' -f $defRisk.ToString('0.##', $inv))).Trim().Replace(',', '.')
        if (-not $a) { $Risk = $defRisk }
        elseif (-not [double]::TryParse($a, [Globalization.NumberStyles]::Float, $inv, [ref]$Risk)) { throw 'Type a number with a decimal point, e.g. 0.25' }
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
        '-NasdaqRiskFactor', '1', '-TotalRiskCap', '4.5', '-SymbolRiskCap', '3', '-WeekendFlat', 'ON', '-NoOpposite', 'OFF', '-NewsGuard', $newsMode, '-MinLot', $MinLot, '-FloorStop', 'OFF', '-DailyLimits', 'OFF')
# no -Interactive and no -AccountState: the installer picks NEW (no trades yet) or CONTINUE (rebuilt from the deal history) by itself and asks no per-EA questions
if ($ValidateOnly) { $a2 += '-ValidateOnly' }
& powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File $installer @a2
$code = $LASTEXITCODE
Write-Host ''
if ($code -eq 0 -and -not $ValidateOnly) {
    Write-Host ('DONE. In MT5 check: 18 EA charts + Calyx Weekend Flat' + $(if ($newsMode -ne 'OFF') { ' + Calyx News Guard' } else { '' }) + ', then turn Algo Trading ON yourself.') -ForegroundColor Green
    if ($Phase -eq 'Challenge') { Write-Host 'When the challenge is passed, FTMO gives you a NEW login: run "Best Plus 16 - FTMO FUNDED 0.20 (one click)" on it.' -ForegroundColor Yellow }
    else { Write-Host 'After a reward FTMO gives you NEW login details: run this funded BAT again on the new login.' -ForegroundColor Yellow }
} elseif ($code -ne 0) { Write-Host ("Installer stopped (exit {0}). Read the message above before running it again." -f $code) -ForegroundColor Red }
exit $code
