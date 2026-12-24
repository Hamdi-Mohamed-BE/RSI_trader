# READY FOR FTMO (owner 2026-11-20: "this bat will auto apply 0.75% risk for EAs, use DI off by default, add all rules we need all together in one place,
# so we just run it on the account and that's all").
# 2026-12-04 owner: "keep trading even if we reach the guard floor, it's okay to lose the account; all EAs 0.5% (even Nasdaq 5M); lowest broker lot if the risk
# is over 0.5%, up to 0.75%, else skip; add Morning Momentum". Fixed answers now:
#   * FTMO 1-Step guard (3% daily, 10% trailing max loss, +10% target with best day <= 50%), all 12 EAs, risk 0.5% per trade on EVERY EA (Nasdaq 5M factor 1)
#   * floor buffer OFF (entries continue down to the FTMO floor; the 2.5% daily stop stays); FTMO reward withdrawals accepted (trailing floor re-based)
#   * minimum lot used when it risks <= 1.5x the budget (0.5% -> at most 0.75%), otherwise the trade is skipped
#   * Nasdaq 5M DI ON (default since 2026-12-14); USDJPY London DI stays ON (its tested setting); Nasdaq 5M stop = ATR x6 (current)
#   * open risk: total <= 2.5% of the balance if every stop is hit, 3x per symbol
#   * Weekend / holiday flat ON (FTMO funded: no weekend holds or breaks > 2 h)
#   * News guard: Funded = +-2 min (FTMO funded Standard rule), Challenge = OFF (evaluations are exempt)
#   * No-opposite rule OFF (FTMO only forbids opposite trades ACROSS accounts: run the same EAs on every FTMO account)
#   * news calendar downloaded now + daily Windows task "Calyx News Calendar" (06:00) created / refreshed
# Asked: Challenge or Funded (one key); on Funded also the risk per trade (Enter = 0.5%, the challenge always uses 0.5%). The installer then shows everything and asks you to type a confirmation before it restarts MT5.
[CmdletBinding()]
param([ValidateSet('', 'Challenge', 'Funded')][string]$Phase = '', [double]$FundedRisk = 0, [ValidateSet('', 'NEW', 'CONTINUE')][string]$AccountState = '',
      [double]$FirmAccountSize = 0, [double]$FirmHighWater = 0, [double]$FirmBestDay = 0, [switch]$ValidateOnly,
      [ValidateSet('ON', 'OFF')][string]$ChallengeWeekendFlat = 'ON')   # 2026-12-21: FTMO lets the CHALLENGE hold over weekends / breaks; the funded account must be flat (always ON there)   # -FundedRisk 0.5 skips the funded risk question
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$news = Join-Path (Split-Path -Parent $here) 'Calyx News Guard'
$updaterBat = Join-Path $news 'Update News Calendar.bat'
$guarded = Join-Path $here '1-Step\Install-Best1Step-1Step.ps1'
foreach ($p in @($updaterBat, (Join-Path $news 'Update-NewsCalendar.ps1'), $guarded)) { if (-not (Test-Path -LiteralPath $p)) { throw "Missing file: $p" } }

Write-Host ''
Write-Host 'READY FOR FTMO - Best 1-Step, 12 EAs (Gold Donchian Scalper in place of 3 Way Gold), FTMO 1-Step guard, 0.5% risk on every EA, all FTMO rules ON, floor buffer OFF' -ForegroundColor Green
Write-Host 'Before you start: MT5 open and logged in on the FTMO account, Algo Trading OFF. Open trades / orders are left untouched (the guard starts from the closed balance).' -ForegroundColor Yellow
Write-Host 'After an FTMO reward the guard keeps trading on the same login (the withdrawal re-bases its trailing floor). If FTMO gives you a NEW login, run this file again on it.' -ForegroundColor Yellow
Write-Host ''
if (-not $Phase) {
    if ($ValidateOnly) { $Phase = 'Challenge' }
    else {
        $a = (Read-Host 'Is this account the 1 = Challenge or 2 = Funded (FTMO Account)? [1]').Trim()
        if ($a -eq '' -or $a -eq '1') { $Phase = 'Challenge' } elseif ($a -eq '2') { $Phase = 'Funded' } else { throw 'Answer 1 or 2.' }
    }
}
$newsMode = if ($Phase -eq 'Funded') { '2' } else { 'OFF' }
$weekendFlat = if ($Phase -eq 'Funded') { 'ON' } else { $ChallengeWeekendFlat }   # FTMO rule: funded Standard accounts must close before weekends / breaks > 2 h
# 2026-11-20 owner: "on funded stage make it ask how much risk we want". Challenge 0.5% (2026-12-04; was 0.75%).
$risk = 0.5
# 2026-12-09 owner: "show the users that he can select which risk to use" - asked in BOTH phases (Enter = 0.5, the tested value).
if ($FundedRisk -gt 0) { $risk = $FundedRisk }
elseif (-not $ValidateOnly) {
    Write-Host ''
    Write-Host ("RISK PER TRADE - {0} (% of the starting balance; the guard caps every entry to it; same for every EA incl. Nasdaq 5M):" -f $Phase) -ForegroundColor Cyan
    Write-Host '  0.5  = recommended (tested; more room under the 3% daily limit)'
    Write-Host '  0.75 = more income, more risk (the worst day of October 2026 came within $242 of the daily limit at 0.75%)'
    Write-Host '  any value between 0.1 and 1.5. The installer then shows the approximate amount per trade for every EA before you confirm.'
    $a = (Read-Host 'Risk % per trade [0.5]').Trim().Replace(',', '.')
    if (-not $a) { $risk = 0.5 }
    elseif (-not [double]::TryParse($a, [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture, [ref]$risk)) { throw 'Type a number with a decimal point, e.g. 0.5' }
}
if ($risk -lt 0.1 -or $risk -gt 1.5) { throw 'Risk must be between 0.1 and 1.5 %.' }
$riskText = $risk.ToString('0.###', [Globalization.CultureInfo]::InvariantCulture)
# 2026-12-08 (research plan A5): a re-install on an account that already traded must use FTMO's numbers, not today's balance.
$inv = [Globalization.CultureInfo]::InvariantCulture
function Read-Number([string]$q) { $a = (Read-Host $q).Trim(); if (-not $a) { return 0.0 }; $v = 0.0; if (-not [double]::TryParse($a.Replace(',', ''), [Globalization.NumberStyles]::Float, $inv, [ref]$v)) { throw "Not a number: $a" }; return $v }
if (-not $AccountState) {
    if ($ValidateOnly) { $AccountState = 'NEW' }
    else {
        Write-Host ''
        Write-Host 'ACCOUNT STATE - FTMO measures its limits from the ACCOUNT SIZE and its highest END-OF-DAY balance.' -ForegroundColor Cyan
        Write-Host '  1 = NEW account, no trades yet   [default]'
        Write-Host '  2 = CONTINUING an account that already traded (re-install mid-challenge or funded). You type 3 numbers from FTMO MetriX.'
        $a = (Read-Host 'Account state 1 or 2 [1]').Trim()
        if ($a -eq '' -or $a -eq '1') { $AccountState = 'NEW' } elseif ($a -eq '2') { $AccountState = 'CONTINUE' } else { throw 'Answer 1 or 2.' }
    }
}
if ($AccountState -eq 'CONTINUE' -and -not $ValidateOnly) {
    if ($FirmAccountSize -le 0) { $FirmAccountSize = Read-Number 'FTMO account size (Enter = the first deposit in the deal history)' }
    if ($FirmHighWater -le 0) { $FirmHighWater = Read-Number 'Highest END-OF-DAY balance so far (MetriX; Enter = rebuilt from the deal history)' }
    if ($FirmBestDay -le 0) { $FirmBestDay = Read-Number 'Best single-day PROFIT so far (Enter = rebuilt from the deal history)' }
}
Write-Host ("Phase {0}: risk {1}% per trade on every EA (Nasdaq 5M too), Nasdaq DI ON, weekend flat {4}, news guard {2}, no-opposite OFF, floor buffer OFF, minimum lot used when it risks <= 1.5x your risk ({3}%)." -f $Phase, $riskText,
    $(if ($newsMode -eq 'OFF') { 'OFF (challenge is exempt)' } else { '+-2 min' }), ($risk * 1.5).ToString('0.####', [Globalization.CultureInfo]::InvariantCulture), $weekendFlat) -ForegroundColor Cyan

# 1. news calendar now (needed on the funded account) + daily task
if (-not $ValidateOnly) {
    Write-Host ''; Write-Host 'STEP 1/3 - news calendar' -ForegroundColor Cyan
    & cmd.exe /c "call `"$updaterBat`" -Quiet"
    if ($LASTEXITCODE -ne 0) {
        if ($Phase -eq 'Funded') { throw 'News calendar download FAILED: the news guard cannot protect a funded account without it. Fix the internet connection and run this again. Nothing installed.' }
        Write-Host 'News calendar download failed (the challenge does not need it). Continuing.' -ForegroundColor Yellow
    }
    Write-Host ''; Write-Host 'STEP 2/3 - daily calendar update task "Calyx News Calendar" (06:00 and 18:00)' -ForegroundColor Cyan
    $null = & (Join-Path $news 'Register-NewsCalendarTask.ps1')   # 2026-11-20: schtasks.exe broke on the space in the path
}

# 2. installer with every answer filled in (non-interactive: all 12 EAs, no per-EA questions)
Write-Host ''; Write-Host 'STEP 3/3 - install' -ForegroundColor Cyan
$args2 = @('-Phase', $Phase, '-RiskMode', 'PERCENT', '-RiskValue', $riskText, '-NasdaqDIFilter', 'ON', '-UsdJpyDIFilter', 'ON', '-NasdaqStopVersion', 'NEW',
           '-TotalRiskCap', '4.5', '-SymbolRiskCap', 'NONE', '-WeekendFlat', $weekendFlat, '-NoOpposite', 'OFF', '-NewsGuard', $newsMode, '-NasdaqRiskFactor', '1', '-MinLot', '1.5', '-FloorStop', 'OFF',
           '-AccountState', $AccountState, '-FirmAccountSize', $FirmAccountSize.ToString('G17', $inv), '-FirmHighWater', $FirmHighWater.ToString('G17', $inv), '-FirmBestDay', $FirmBestDay.ToString('G17', $inv))   # 2026-12-04 owner: all EAs 0.5%, min lot up to 1.5x (0.75%), keep trading near the floor
if ($ValidateOnly) { $args2 += '-ValidateOnly' }
& powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File $guarded @args2
$code = $LASTEXITCODE
Write-Host ''
if ($code -eq 0 -and -not $ValidateOnly) {
    Write-Host 'DONE. In MT5 check: 12 EA charts' $(if ($weekendFlat -eq 'ON') { '+ Calyx Weekend Flat' }) $(if ($newsMode -ne 'OFF') { '+ Calyx News Guard' }) '- then turn Algo Trading ON yourself.' -ForegroundColor Green
    Write-Host 'Keep the total size of all FTMO accounts running these EAs at or below $400,000 (FTMO limit per client and per strategy).' -ForegroundColor Yellow
    if ($Phase -eq 'Challenge') { Write-Host 'When the challenge is passed, run this file again on the new FTMO Account and choose 2 = Funded.' -ForegroundColor Yellow }
} elseif ($code -ne 0) { Write-Host ("Installer stopped (exit {0}). Read the message above before running it again." -f $code) -ForegroundColor Red }
exit $code
