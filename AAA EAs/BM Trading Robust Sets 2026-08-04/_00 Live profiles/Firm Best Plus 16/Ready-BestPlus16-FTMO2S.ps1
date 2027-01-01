# READY BEST PLUS 16 FOR FTMO 2-STEP (owner 2026-12-30: bought a 2-Step by mistake -> "refresh the 2 steps account bats with our final updated changes and still follow the 2 steps rules").
# 2026-12-31: the BTC chart is now the long-only BTC Prior Day Breakout (buy stop, checked by the guard) instead of Gold Breakout on BTCUSD.
# Same 18 Best Plus 16 charts and the same final guard code as the 1-Step one-click (gap block, Gold Breakout / USDJPY pending pair counted once, per symbol 3x the risk with
# US100 2%, shrink-to-fit, weekend / holiday flat, min lot <= 1.5x, no 7 / 3 daily limit), with the FTMO 2-STEP rules and the 2-Step search pick
# (Best Plus 16 Out Of Sample 2026-12-30/ftmo2step.py -> FTMO2S_25.json; picked on 2022-23 starts, $25k):
#   phase 1 / phase 2: risk 0.25%, close everything at the target (+10% / +5%, after 4 trading days); funded: risk 0.25%, firm limits only (no extra open-risk cap / daily reserve).
# Called by the three one-click BATs in "AAA EAs/New Profiles/Best Plus 16/FTMO 2-Step". The only question is the risk % (Enter = 0.25).
[CmdletBinding()]
param([Parameter(Mandatory = $true)][ValidateSet('Phase1', 'Phase2', 'Funded')][string]$Phase, [double]$Risk = 0, [switch]$ValidateOnly)
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$news = Join-Path (Split-Path -Parent $here) 'Calyx News Guard'
$updaterBat = Join-Path $news 'Update News Calendar.bat'
$installer = Join-Path $here '1-Step\Install-BestPlus16-Firms.ps1'
foreach ($p in @($updaterBat, (Join-Path $news 'Register-NewsCalendarTask.ps1'), $installer)) { if (-not (Test-Path -LiteralPath $p)) { throw "Missing file: $p" } }
$inv = [Globalization.CultureInfo]::InvariantCulture
$newsMode = if ($Phase -eq 'Funded') { '2' } else { 'OFF' }
$label = @{ Phase1 = 'PHASE 1 (FTMO Challenge, target +10%)'; Phase2 = 'PHASE 2 (Verification, target +5%)'; Funded = 'FUNDED (FTMO Account)' }[$Phase]

Write-Host ''
Write-Host ("BEST PLUS 16 - FTMO 2-STEP {0} - 18 EAs, risk {1}" -f $label, $(if ($Risk -gt 0) { "$Risk% (chosen in the faster-version menu)" } else { "0.25% (2-Step search pick)" })) -ForegroundColor Green
Write-Host 'Before you start: MT5 open and logged in on the FTMO account, Algo Trading OFF, no other copy of these EAs running on it.' -ForegroundColor Yellow
Write-Host ''
Write-Host 'FTMO 2-STEP RULES (ftmo.com, checked 2026-12-24):' -ForegroundColor Cyan
Write-Host '  daily loss 5% of the starting balance (from the 00:00 Prague balance) | max loss 10% of the starting balance (static, does not trail) | at least 4 trading days per phase | no best-day rule'
if ($Phase -eq 'Funded') { Write-Host '  no target | positions must be CLOSED before breaks > 2 h (weekends / holidays) | no trades 2 min before / after high-impact news on that symbol' }
else { Write-Host ('  target {0} | weekend holding and news trading allowed in the challenge' -f $(if ($Phase -eq 'Phase1') { '+10%' } else { '+5%' })) }
Write-Host '  both phases: no opposite trades ACROSS accounts (any firm / broker), no copy trading, keep all FTMO accounts on these EAs <= $400,000'
Write-Host ''
Write-Host 'GUARD SETTINGS APPLIED (fixed, as simulated):' -ForegroundColor Cyan
Write-Host '  all 18 Best Plus 16 charts | per symbol 3x the risk per trade (Nasdaq 2%) | every buy + sell pending pair counts once | entries shrink to fit the room left'
if ($Phase -eq 'Funded') { Write-Host '  firm limits only: blocks entries that could break the 5% daily / 10% max loss, no extra open-risk cap or daily reserve' }
else { Write-Host '  closes everything once the target is reached (after 4 trading days) | firm limits only: no extra open-risk cap or daily reserve' }
Write-Host '  no daily entry / loser count limit | floor buffer OFF | minimum lot only if it risks <= 1.5x your risk, else skipped | Gold Breakout always places its stop orders'
Write-Host ("  weekend / holiday flat ON | gap block ON | news guard {0} | Nasdaq 5M and USDJPY DI filters ON | no-opposite OFF" -f $(if ($newsMode -eq 'OFF') { 'OFF (allowed in the challenge)' } else { '+-2 min' }))

$defRisk = 0.25
if ($Risk -le 0) {
    if ($ValidateOnly) { $Risk = $defRisk }
    else {
        Write-Host ''
        Write-Host 'RISK PER TRADE (% of the CURRENT balance; the same for every EA; follows the balance up and down):' -ForegroundColor Cyan
        if ($Phase -eq 'Funded') {
            Write-Host '  0.25 = recommended (2022-2025 tests, $25k: 12-month payouts median $16,971, 5.3% of funded accounts lost in 12 months)'
            Write-Host '  0.20 + the 1-Step guard rules = safer (0% lost) but less ($13,338 median): use the 1-Step funded one-click logic instead if you prefer that'
        } else {
            Write-Host '  0.25 = recommended (2022-2025 tests, $25k: 95% passed both phases within 180 days, median 57 days, 0% of challenges lost)'
            Write-Host '  0.5 = faster (median 31 days) but 29% of challenges lost'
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
$ph = if ($Phase -eq 'Funded') { @('-Phase', 'Funded') } elseif ($Phase -eq 'Phase2') { @('-Phase', 'Challenge', '-Step', '2') } else { @('-Phase', 'Challenge', '-Step', '1') }
$a2 = @('-Firm', 'FTMO_2S') + $ph + @('-RiskMode', 'PERCENT', '-RiskValue', $riskText, '-NasdaqDIFilter', 'ON', '-UsdJpyDIFilter', 'ON', '-NasdaqStopVersion', 'NEW',
        '-NasdaqRiskFactor', '1', '-TotalRiskCap', '4.5', '-SymbolRiskCap', '3', '-WeekendFlat', 'ON', '-NoOpposite', 'OFF', '-NewsGuard', $newsMode, '-MinLot', '1.5', '-FloorStop', 'OFF', '-DailyLimits', 'OFF')
# open-risk cap / daily reserve / close-at-target come from FIRM_PRESETS.json (FTMO_2S, Best Plus 16 2-Step pick); no -Interactive / -AccountState: NEW or CONTINUE is detected
if ($ValidateOnly) { $a2 += '-ValidateOnly' }
& powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File $installer @a2
$code = $LASTEXITCODE
Write-Host ''
if ($code -eq 0 -and -not $ValidateOnly) {
    Write-Host ('DONE. In MT5 check: 18 EA charts + Calyx Weekend Flat' + $(if ($newsMode -ne 'OFF') { ' + Calyx News Guard' } else { '' }) + ', then turn Algo Trading ON yourself.') -ForegroundColor Green
    if ($Phase -eq 'Phase1') { Write-Host 'When phase 1 is passed, FTMO gives you a NEW login for the Verification: run "Best Plus 16 - FTMO 2-Step PHASE 2 (one click)" on it.' -ForegroundColor Yellow }
    elseif ($Phase -eq 'Phase2') { Write-Host 'When the Verification is passed, FTMO gives you the FTMO Account login: run "Best Plus 16 - FTMO 2-Step FUNDED (one click)" on it.' -ForegroundColor Yellow }
    else { Write-Host 'After a reward FTMO may give you NEW login details: run this funded BAT again on the new login.' -ForegroundColor Yellow }
} elseif ($code -ne 0) { Write-Host ("Installer stopped (exit {0}). Read the message above before running it again." -f $code) -ForegroundColor Red }
exit $code
