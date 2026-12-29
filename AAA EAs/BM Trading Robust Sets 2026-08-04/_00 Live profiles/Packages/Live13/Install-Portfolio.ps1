param(
    [ValidateSet('', 'PERCENT', 'FIXED_USD')][string]$RiskMode = '',
    [double]$RiskValue = 0,
    [double]$RiskMin = 0,
    [double]$RiskMax = 0,
    [double]$OpenRiskCap = 9,
    [double]$DailyStop = 6,
    [double]$MaxRiskMoney = 2500,
    [switch]$ResetPeak,
    [ValidateSet('', 'ON', 'OFF')][string]$NasdaqDIFilter = '',
    [ValidateSet('', 'ON', 'OFF')][string]$UsdJpyDIFilter = '',
    [string[]]$SkipEAs = @(),
    [ValidateSet('', 'ON', 'OFF')][string]$WeekendFlat = '',
    [ValidateSet('', 'ON', 'OFF')][string]$NoOpposite = '',
    [ValidateSet('', 'OFF', '2', '5')][string]$NewsGuard = '',
    [double]$NasdaqRiskFactor = 1,
    [ValidateSet('', 'NEW', 'OLD')][string]$NasdaqStopVersion = '',
    [string]$TargetTerminal = '',
    [switch]$ValidateOnly,
    [switch]$PreflightOnly,
    [switch]$Yes
)
$ErrorActionPreference = 'Stop'
# Shared install-time choices for every Calyx portfolio installer (owner request 2026-11-03: "add questions that will ask to use
# old or new version of the nasdaq 5m and enable or disable ... all the guards ... use full descriptions").
# Pure functions: no MT5, account or file access. The single source is _00 Live profiles\Calyx-InstallChoices.ps1; package builds
# copy it next to each installer. Defaults always reproduce the current tested behaviour (press Enter to keep it).

function Write-CalyxNasdaqVersionHelp {
    Write-Host ''
    Write-Host 'NASDAQ 5M CANDLE MOMENTUM - which initial stop-loss?' -ForegroundColor Cyan
    Write-Host '  Both versions: same 09:30 New York M5 signal (EMA12 + optional DI14 filter), no take profit, the stop then trails'
    Write-Host '  6 x ATR(14) behind the best price once the trade is +1R, positions may stay open overnight and over weekends.'
    Write-Host '  1 = NEW (default, deployed 2026-11-02): initial stop = 6 x ATR(14) on M5 at entry. It adapts to volatility:'
    Write-Host '      median 0.61% of price, about 0.28% in quiet markets and 1.2% in fast ones. Native MT5 2019-2026, 1% risk:'
    Write-Host '      +164%, worst closed drawdown 24%, worst year -11.6% (2020); last 5 years +113%, last 12 months +31%.'
    Write-Host '  2 = OLD (2026-09-28 to 2026-11-02): initial stop = 0.60% of the entry price, the same distance every day.'
    Write-Host '      Native MT5 2019-2026, 1% risk: +162%, worst closed drawdown 39%, worst year -27.5% (2020);'
    Write-Host '      last 5 years +220% and last 12 months +48% (most of it from the strong 2025 trend).'
    Write-Host '  Backtests are history, not a forecast. The NEW stop is steadier over 2019-2026; the OLD one earned more since late 2021.' -ForegroundColor Yellow
}

# >>> Calyx Weekend Flat (owner 2026-11-11: "update all profiles to go flat before weekend and holidays") >>>
# FTMO Standard / 1-Step FTMO Accounts may not hold positions through market breaks longer than 2 hours (weekends, holiday closures).
# ON (default) adds one extra chart running "Calyx Weekend Flat": it closes the account's EA positions and deletes EA pending orders
# 30 minutes before every break of 2 hours or more (from the broker's own session times) and before US / Christmas / New Year holiday closures.
# It never opens trades and never touches manual trades. Source and rules: _00 Live profiles\Calyx Weekend Flat\README.md
function Write-CalyxWeekendFlatHelp {
    Write-Host ''
    Write-Host 'WEEKEND / HOLIDAY FLAT - close every EA trade before the market closes for the weekend or a holiday?' -ForegroundColor Cyan
    Write-Host '  ON  (default) = one extra chart "Calyx Weekend Flat" closes all EA positions and EA pending orders 30 minutes before any'
    Write-Host '      market break of 2 hours or more (Friday close, broker session gaps) and before US holiday halts (12:00 New York on'
    Write-Host '      MLK, Presidents, Memorial, Juneteenth, July 4, Labor, Thanksgiving + the Friday after) and full closures (12:00 New York'
    Write-Host '      on the trading day before Good Friday, Christmas and New Year). Required on FTMO Standard / 1-Step FTMO Accounts.'
    Write-Host '      Crypto that trades all weekend is not closed for weekends. Manual trades (magic 0) are never touched.'
    Write-Host '  OFF = previous behaviour: EAs may hold trades over weekends and holidays (allowed during FTMO challenges, not on'
    Write-Host '      Standard / 1-Step FTMO Accounts).'
    Write-Host '  The backtests behind every profile were run WITHOUT this close. Closing early changes results (trades cut short).' -ForegroundColor Yellow
}
function Read-CalyxWeekendFlat([string]$Current, [bool]$NoPrompt) {
    if ($Current) { if ($Current -notin @('ON','OFF')) { throw 'Weekend/holiday flat must be ON or OFF.' }; return $Current }
    if ($NoPrompt) { return 'ON' }
    Write-CalyxWeekendFlatHelp
    $answer = (Read-Host 'Close every EA trade before weekends and market holidays? ON or OFF [ON]').Trim().ToUpperInvariant()
    if (-not $answer) { $answer = 'ON' }
    if ($answer -notin @('ON','OFF')) { throw 'Answer ON or OFF.' }
    Write-Host ("Weekend/holiday flat: {0}" -f $answer)
    return $answer
}
function Get-CalyxWeekendFlatExpert([string]$Root) {
    $candidates = @()
    foreach ($base in @($Root, $PSScriptRoot) | Where-Object { $_ }) {
        $candidates += @((Join-Path $base 'Calyx Weekend Flat.ex5'), (Join-Path $base 'Calyx Weekend Flat\Calyx Weekend Flat.ex5'),
                         (Join-Path $base '..\Calyx Weekend Flat\Calyx Weekend Flat.ex5'), (Join-Path $base '..\..\Calyx Weekend Flat\Calyx Weekend Flat.ex5'),
                         (Join-Path $base '..\_00 Live profiles\Calyx Weekend Flat\Calyx Weekend Flat.ex5'))
    }
    foreach ($path in $candidates) {
        if (-not (Test-Path -LiteralPath $path)) { continue }
        $full = [IO.Path]::GetFullPath($path)
        $manifest = Join-Path (Split-Path -Parent $full) 'WEEKEND_FLAT.json'
        if (Test-Path -LiteralPath $manifest) {
            $want = [string](Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json).ex5_sha256
            $have = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($want -and $have -ne $want.ToLowerInvariant()) { throw "Calyx Weekend Flat.ex5 hash mismatch ($full). Rebuild or restore it." }
        }
        return $full
    }
    throw 'Calyx Weekend Flat.ex5 was not found next to this installer or in _00 Live profiles\Calyx Weekend Flat.'
}
function Test-CalyxWeekendFlatChart([string]$Path) {
    try { return ([string](Get-Content -LiteralPath $Path -Raw)).Contains('path=Experts\Calyx Weekend Flat\') } catch { return $false }
}
function Add-CalyxWeekendFlatChart([string]$Mode, [string]$ChartDir, [string]$DataRoot, [string]$Symbol, [string]$ExpertRoot) {
    if ($Mode -ne 'ON') { Write-Host 'Weekend/holiday flat: OFF - EAs may hold trades over weekends and holidays.' -ForegroundColor Yellow; return }
    $source = Get-CalyxWeekendFlatExpert $ExpertRoot
    $target = Join-Path $DataRoot 'MQL5\Experts\Calyx Weekend Flat'
    [void](New-Item -ItemType Directory -Path $target -Force)
    Copy-Item -LiteralPath $source -Destination (Join-Path $target 'Calyx Weekend Flat.ex5') -Force
    $existing = @(Get-ChildItem -LiteralPath $ChartDir -Filter 'chart*.chr' -File | Where-Object { -not (Test-CalyxWeekendFlatChart $_.FullName) })
    $name = 'chart{0:D2}.chr' -f ($existing.Count + 1)
    $id = [DateTime]::UtcNow.Ticks + 999
    $text = @"
<chart>
id=$id
symbol=$Symbol
description=$Symbol
period_type=1
period_size=1
digits=5
tick_size=0.000000
position_time=0
scale_fix=0
scale_fixed_min=0.000000
scale_fixed_max=0.000000
scale_fix11=0
scale_bar=0
scale_bar_val=0.000000
scale=8
mode=1
fore=0
grid=1
volume=0
scroll=1
shift=1
shift_size=20.000000
fixed_pos=0.000000
ticker=1
ohlc=1
one_click=0
one_click_btn=1
bidline=1
askline=0
lastline=0
days=1
descriptions=0
tradelines=1
tradehistory=1
window_left=0
window_top=0
window_right=480
window_bottom=280
window_type=1
floating=0
floating_left=0
floating_top=0
floating_right=0
floating_bottom=0
floating_type=1
floating_toolbar=1
floating_tbstate=
background_color=0
foreground_color=16777215
barup_color=65280
bardown_color=255
bullcandle_color=65280
bearcandle_color=255
chartline_color=65280
volumes_color=5592405
grid_color=2236962
bidline_color=8421504
askline_color=255
lastline_color=8421504
stops_color=255
windows_total=1

<expert>
name=Calyx Weekend Flat
path=Experts\Calyx Weekend Flat\Calyx Weekend Flat.ex5
expertmode=1
<inputs>
InpEnabled=true
InpLeadMinutes=30
InpMinBreakMinutes=120
InpHolidayRules=true
InpHolidayFlatHourNY=12
InpHolidayFile=CalyxHolidayFlat.csv
InpIncludeManual=false
InpDeletePending=true
InpTimerSeconds=5
InpServerUtcOffsetHours=0
InpTestOpen=false
</inputs>
</expert>

<window>
height=100.000000
objects=0

<indicator>
name=Main
path=
apply=1
show_data=1
scale_inherit=0
scale_line=0
scale_line_percent=50
scale_line_value=0.000000
scale_fix_min=0
scale_fix_min_val=0.000000
scale_fix_max=0
scale_fix_max_val=0.000000
expertmode=0
fixed_height=-1
</indicator>
</window>
</chart>
"@
    [IO.File]::WriteAllText((Join-Path $ChartDir $name), $text.TrimStart(), [Text.Encoding]::Unicode)
    $orderPath = Join-Path $ChartDir 'order.wnd'
    $order = if (Test-Path -LiteralPath $orderPath) { [IO.File]::ReadAllText($orderPath) } else { '' }
    $lines = @($order -split "`r?`n" | Where-Object { $_ -and $_ -ne $name }) + $name
    [IO.File]::WriteAllText($orderPath, (($lines -join "`r`n") + "`r`n"), [Text.Encoding]::Unicode)
    Write-Host ("Weekend/holiday flat: ON - added {0} (Calyx Weekend Flat on {1} H1). It closes EA trades before weekends and holiday closures." -f $name, $Symbol) -ForegroundColor Green
}
# <<< Calyx Weekend Flat <<<

# >>> Calyx EA selection (owner 2026-11-11: "make the bat ask me one by one to add or not") >>>
# The package keeps every EA; the installer asks for each one (Enter = install). -SkipEAs slug1,slug2 skips without asking (scripted runs).
# Integrity checks still cover the whole package; only the chosen EAs get charts, symbols and load checks.
function Select-CalyxEntries([object[]]$Entries, [string[]]$Skip, [bool]$NoPrompt, [string]$KeyName = 'slug', [string]$LabelName = 'label', [string]$SymbolName = 'symbol') {
    $skipSet = @(foreach ($s in @($Skip)) { foreach ($part in ([string]$s).Split(',')) { if ($part.Trim()) { $part.Trim().ToLowerInvariant() } } })
    foreach ($s in $skipSet) { if (-not @($Entries | Where-Object { ([string]$_.$KeyName).ToLowerInvariant() -eq $s }).Count) { throw "Unknown EA to skip: $s (use the slug, e.g. uk100-monday-dip)" } }
    $ask = (-not $NoPrompt) -and (-not $skipSet.Count)
    if ($ask) { Write-Host ''; Write-Host 'CHOOSE THE EAs - press Enter (or Y) to install an EA, N to leave it out.' -ForegroundColor Cyan }
    $out = @()
    foreach ($e in $Entries) {
        $key = ([string]$e.$KeyName).ToLowerInvariant(); $label = [string]$e.$LabelName; $symbol = [string]$e.$SymbolName
        if ($skipSet -contains $key) { Write-Host ("  OFF  {0} ({1}) - skipped by -SkipEAs" -f $label, $symbol) -ForegroundColor Yellow; continue }
        if ($ask) {
            $answer = (Read-Host ("  Install {0} ({1})? Y or N [Y]" -f $label, $symbol)).Trim().ToUpperInvariant()
            if ($answer -and $answer -notin @('Y', 'YES', 'N', 'NO')) { throw 'Answer Y or N.' }
            if ($answer -in @('N', 'NO')) { Write-Host ("  OFF  {0}" -f $label) -ForegroundColor Yellow; continue }
        }
        $out += $e
    }
    if (-not $out.Count) { throw 'No EA selected. Nothing was installed.' }
    if ($out.Count -lt $Entries.Count) { Write-Host ("EAs selected: {0} of {1}. The backtests and FTMO simulations were run with all {1}; a smaller set is untested." -f $out.Count, $Entries.Count) -ForegroundColor Yellow }
    else { Write-Host ("EAs selected: all {0}." -f $out.Count) -ForegroundColor Green }
    return $out   # callers collect with @(...)
}
# <<< Calyx EA selection <<<

# >>> Calyx No Opposite (owner 2026-11-17) >>>
function Read-CalyxNoOpposite([string]$Current, [bool]$NoPrompt) {
    if ($Current) { if ($Current -notin @('ON','OFF')) { throw 'No-opposite rule must be ON or OFF.' }; return $Current }
    if ($NoPrompt) { return 'OFF' }
    Write-Host ''
    Write-Host 'NO OPPOSITE TRADES (hedging rule)' -ForegroundColor Cyan
    Write-Host '  ON  = an EA never opens a trade or places a pending order against an open position on the same symbol (any EA,'
    Write-Host '        manual too), and deletes its own pending orders that face one. Use it at FundingPips: a buy and a sell on one'
    Write-Host '        symbol at the same time is forbidden hedging there, with no exceptions. Simulation: about 7% fewer trades, ~4% less R.'
    Write-Host '  OFF (default) = the tested behaviour; FTMO and The5ers have not restricted it.'
    $answer = (Read-Host 'No opposite trades on the same symbol? ON or OFF [OFF]').Trim().ToUpperInvariant()
    if (-not $answer) { $answer = 'OFF' }
    if ($answer -notin @('ON','OFF')) { throw 'Answer ON or OFF.' }
    Write-Host ('No-opposite rule: {0}' -f $answer)
    return $answer
}
# <<< Calyx No Opposite <<<

# >>> Calyx Nasdaq 5M risk factor (owner 2026-11-19: "make it ask me what to use") >>>
function Read-CalyxNasdaqFactor([double]$Current, [bool]$NoPrompt) {
    if ($Current -gt 0) { if ([double]::IsNaN($Current) -or $Current -gt 1) { throw 'NasdaqRiskFactor must be above 0 and at most 1.' }; return $Current }
    if ($NoPrompt) { return 0.75 }
    Write-Host ''
    Write-Host 'NASDAQ 5M RISK - Nasdaq 5M decides most of the pass rate. Its risk per trade = your chosen risk x this factor.' -ForegroundColor Cyan
    Write-Host '  1 = 0.75 x  recommended   (FTMO 1-Step at 0.75%: first-try pass 91%, median 54 days with Gold Breakout QL; 93% / 59 d without)'
    Write-Host '  2 = 1.00 x  full risk     (82%, 58 days; 10-EA figures)'
    Write-Host '  3 = 0.50 x  safer         (96%, 61 days; 10-EA figures)'
    Write-Host '  or type your own factor, e.g. 0.6 (between 0.05 and 1). Figures: in-sample simulation, Best 1-Step Add Gold 2026-11-18 / Add Gold Breakout 2026-12-03.' -ForegroundColor Yellow
    $answer = (Read-Host 'Nasdaq 5M risk factor [1]').Trim()
    $factor = 0.0
    switch ($answer) {
        '' { $factor = 0.75 } '1' { $factor = 0.75 } '2' { $factor = 1.0 } '3' { $factor = 0.5 }
        default {
            if (-not [double]::TryParse($answer, [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture, [ref]$factor) -or $factor -lt 0.05 -or $factor -gt 1) {
                throw 'Answer 1, 2, 3 or a number between 0.05 and 1 (use a decimal point).'
            }
        }
    }
    Write-Host ('Nasdaq 5M risk factor: {0} x the chosen risk' -f $factor) -ForegroundColor Green
    return $factor
}
# <<< Calyx Nasdaq 5M risk factor <<<
# >>> Calyx News Guard (owner 2026-11-18: "respect all the trading rules") >>>
# FTMO funded Standard: no execution 2 min before / after selected news (entries, TP, SL, pending orders) - challenges / Swing are exempt.
# The5ers High Stakes: no trades 2 min around high-impact news. FundingPips Master: 5 min (profit removed).
# ON adds one extra chart running "Calyx News Guard": before each High-impact release in Common\Files\CalyxNewsCalendar.csv it closes EA positions
# and deletes EA pending orders on the affected symbols and blocks new EA entries until the window ends. Source: _00 Live profiles\Calyx News Guard.
function Read-CalyxNewsGuard([string]$Current, [bool]$NoPrompt, [string]$Default) {
    if ($Current) { if ($Current -notin @('OFF','2','5')) { throw 'News guard must be OFF, 2 or 5.' }; return $Current }
    if ($NoPrompt) { return $Default }
    Write-Host ''
    Write-Host 'NEWS GUARD - close EA trades and block EA entries around high-impact news?' -ForegroundColor Cyan
    Write-Host '  2   = +-2 minutes: FTMO funded Standard account (no entry / TP / SL inside the window) and The5ers High Stakes.'
    Write-Host '  5   = +-5 minutes: FundingPips Master account (news profits are removed) - also covers the 2-minute firms.'
    Write-Host '  OFF = no news handling: fine in FTMO challenges and FTMO Swing, NOT on the accounts above.'
    Write-Host '  It needs a fresh calendar: "Update News Calendar.bat" (run daily). Trades held at news time are closed ~90 s before the window.'
    Write-Host '  The backtests behind this profile were run WITHOUT the news close.' -ForegroundColor Yellow
    $answer = (Read-Host "News guard: OFF, 2 or 5 [$Default]").Trim().ToUpperInvariant()
    if (-not $answer) { $answer = $Default }
    if ($answer -notin @('OFF','2','5')) { throw 'Answer OFF, 2 or 5.' }
    Write-Host ("News guard: {0}" -f $answer)
    return $answer
}
function Get-CalyxNewsGuardExpert([string]$Root) {
    $candidates = @()
    foreach ($base in @($Root, $PSScriptRoot) | Where-Object { $_ }) {
        $candidates += @((Join-Path $base 'Calyx News Guard.ex5'), (Join-Path $base 'Calyx News Guard\Calyx News Guard.ex5'),
                         (Join-Path $base '..\Calyx News Guard\Calyx News Guard.ex5'), (Join-Path $base '..\..\Calyx News Guard\Calyx News Guard.ex5'),
                         (Join-Path $base '..\_00 Live profiles\Calyx News Guard\Calyx News Guard.ex5'))
    }
    foreach ($path in $candidates) {
        if (-not (Test-Path -LiteralPath $path)) { continue }
        $full = [IO.Path]::GetFullPath($path)
        $manifest = Join-Path (Split-Path -Parent $full) 'NEWS_GUARD.json'
        if (Test-Path -LiteralPath $manifest) {
            $want = [string](Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json).ex5_sha256
            $have = (Get-FileHash -LiteralPath $full -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($want -and $have -ne $want.ToLowerInvariant()) { throw "Calyx News Guard.ex5 hash mismatch ($full). Rebuild or restore it." }
        }
        return $full
    }
    throw 'Calyx News Guard.ex5 was not found next to this installer or in _00 Live profiles\Calyx News Guard.'
}
function Test-CalyxNewsGuardChart([string]$Path) {
    try { return ([string](Get-Content -LiteralPath $Path -Raw)).Contains('path=Experts\Calyx News Guard\') } catch { return $false }
}
function Add-CalyxNewsGuardChart([string]$Mode, [string]$ChartDir, [string]$DataRoot, [string]$Symbol, [string]$ExpertRoot) {
    if ($Mode -eq 'OFF') { Write-Host 'News guard: OFF - EAs may trade through news releases (fine in FTMO challenges / Swing, NOT on FTMO funded Standard, The5ers or FundingPips Master).' -ForegroundColor Yellow; return }
    $source = Get-CalyxNewsGuardExpert $ExpertRoot
    $target = Join-Path $DataRoot 'MQL5\Experts\Calyx News Guard'
    [void](New-Item -ItemType Directory -Path $target -Force)
    Copy-Item -LiteralPath $source -Destination (Join-Path $target 'Calyx News Guard.ex5') -Force
    $existing = @(Get-ChildItem -LiteralPath $ChartDir -Filter 'chart*.chr' -File | Where-Object { -not (Test-CalyxNewsGuardChart $_.FullName) })
    $name = 'chart{0:D2}.chr' -f ($existing.Count + 1)
    $id = [DateTime]::UtcNow.Ticks + 1999
    $text = @"
<chart>
id=$id
symbol=$Symbol
description=$Symbol
period_type=1
period_size=1
digits=5
tick_size=0.000000
position_time=0
scale_fix=0
scale_fixed_min=0.000000
scale_fixed_max=0.000000
scale_fix11=0
scale_bar=0
scale_bar_val=0.000000
scale=8
mode=1
fore=0
grid=1
volume=0
scroll=1
shift=1
shift_size=20.000000
fixed_pos=0.000000
ticker=1
ohlc=1
one_click=0
one_click_btn=1
bidline=1
askline=0
lastline=0
days=1
descriptions=0
tradelines=1
tradehistory=1
window_left=0
window_top=0
window_right=480
window_bottom=280
window_type=1
floating=0
floating_left=0
floating_top=0
floating_right=0
floating_bottom=0
floating_type=1
floating_toolbar=1
floating_tbstate=
background_color=0
foreground_color=16777215
barup_color=65280
bardown_color=255
bullcandle_color=65280
bearcandle_color=255
chartline_color=65280
volumes_color=5592405
grid_color=2236962
bidline_color=8421504
askline_color=255
lastline_color=8421504
stops_color=255
windows_total=1

<expert>
name=Calyx News Guard
path=Experts\Calyx News Guard\Calyx News Guard.ex5
expertmode=1
<inputs>
InpEnabled=true
InpBeforeMinutes=$Mode
InpAfterMinutes=$Mode
InpCloseLeadSeconds=90
InpImpacts=High
InpCalendarFile=CalyxNewsCalendar.csv
InpStaleHours=36
InpIncludeManual=false
InpDeletePending=true
InpTimerSeconds=2
InpTestEvents=
InpTestOpen=false
</inputs>
</expert>

<window>
height=100.000000
objects=0

<indicator>
name=Main
path=
apply=1
show_data=1
scale_inherit=0
scale_line=0
scale_line_percent=50
scale_line_value=0.000000
scale_fix_min=0
scale_fix_min_val=0.000000
scale_fix_max=0
scale_fix_max_val=0.000000
expertmode=0
fixed_height=-1
</indicator>
</window>
</chart>
"@
    [IO.File]::WriteAllText((Join-Path $ChartDir $name), $text.TrimStart(), [Text.Encoding]::Unicode)
    $orderPath = Join-Path $ChartDir 'order.wnd'
    $order = if (Test-Path -LiteralPath $orderPath) { [IO.File]::ReadAllText($orderPath) } else { '' }
    $lines = @($order -split "`r?`n" | Where-Object { $_ -and $_ -ne $name }) + $name
    [IO.File]::WriteAllText($orderPath, (($lines -join "`r`n") + "`r`n"), [Text.Encoding]::Unicode)
    Write-Host ("News guard: ON (+-{2} min) - added {0} (Calyx News Guard on {1} H1). It closes EA trades and blocks EA entries around high-impact news." -f $name, $Symbol, $Mode) -ForegroundColor Green
    $updater = Join-Path (Split-Path -Parent $source) 'Update-NewsCalendar.ps1'
    if (Test-Path -LiteralPath $updater) { try { & $updater } catch { Write-Host ('News calendar download FAILED: {0}. Run Update News Calendar.bat before trading.' -f $_.Exception.Message) -ForegroundColor Red } }
    else { Write-Host 'Update-NewsCalendar.ps1 not found next to Calyx News Guard.ex5: run Update News Calendar.bat before trading.' -ForegroundColor Red }
    Write-Host 'IMPORTANT: run "Update News Calendar.bat" (_00 Live profiles\Calyx News Guard) once a day, e.g. with Windows Task Scheduler. Without a fresh calendar the guard warns on its chart and cannot block anything.' -ForegroundColor Yellow
}
# <<< Calyx News Guard <<<

function Read-CalyxNasdaqVersion([string]$Current, [bool]$NoPrompt) {
    if ($Current) { if ($Current -notin @('NEW', 'OLD')) { throw 'Nasdaq 5M version must be NEW or OLD.' }; return $Current }
    if ($NoPrompt) { return 'NEW' }
    Write-CalyxNasdaqVersionHelp
    $answer = (Read-Host 'Nasdaq 5M stop version: 1 = NEW ATR(14) x 6, 2 = OLD 0.60% of price [1]').Trim()
    if (-not $answer -or $answer -eq '1') { return 'NEW' }
    if ($answer -eq '2') { return 'OLD' }
    throw 'Choose 1 (NEW) or 2 (OLD).'
}

# Applies the chosen stop to a Nasdaq 5M input table (hashtable / ordered dictionary of SET values). Only these two inputs differ.
function Set-CalyxNasdaqVersion($Inputs, [string]$Version) {
    if (-not $Version) { $Version = 'NEW' }   # integrity checks run before the question: blank = the default NEW stop
    foreach ($key in @('InpStopMode', 'InpInitialStopATR', 'InpInitialStopPercent')) {
        if (-not $Inputs.Contains($key)) { throw "Nasdaq 5M preset lacks $key; cannot apply the stop version." }
    }
    if ($Version -eq 'OLD') {
        if ([double]::Parse([string]$Inputs['InpInitialStopPercent'], [Globalization.CultureInfo]::InvariantCulture) -ne 0.60) { throw 'OLD version needs InpInitialStopPercent=0.60.' }
        $Inputs['InpStopMode'] = '2'; $Inputs['InpInitialStopATR'] = '4.0'
    } elseif ($Version -eq 'NEW') {
        $Inputs['InpStopMode'] = '0'; $Inputs['InpInitialStopATR'] = '6.0'
    } else { throw 'Nasdaq 5M version must be NEW or OLD.' }
}

function Get-CalyxNasdaqVersionText([string]$Version) {
    if ($Version -eq 'OLD') { 'OLD stop: 0.60% of entry price (2026-09-28 preset)' } else { 'NEW stop: 6 x ATR(14) (2026-11-02 preset)' }
}

function Write-CalyxAdaptiveHelp {
    Write-Host ''
    Write-Host 'PORTFOLIO RISK GOVERNOR (Recommended Adaptive) - ON or OFF?' -ForegroundColor Cyan
    Write-Host '  It only changes the risk of NEW entries. Open trades, their stops and targets are never touched.'
    Write-Host '  The five news EAs never use it (they keep their own news risk).'
    Write-Host '  ON (default) - every other EA applies these three rules to itself:'
    Write-Host "    1. Daily stop: no new entries for the rest of the server day once today's CLOSED losses reach 5% of the balance."
    Write-Host '    2. Drawdown taper: entry risk x0.5 while the account is 4% or more below its closed-balance peak, x0.25 at 7% or more.'
    Write-Host '    3. Loss-streak taper: entry risk x0.5 after 3 losing trades in a row of that EA, x0.25 after 5; a win resets it.'
    Write-Host '  OFF - every EA always trades its full chosen risk, including during losing streaks and drawdowns.'
    Write-Host '  The published Full EA / Recommended Adaptive results were built with it ON; OFF is not separately tested.' -ForegroundColor Yellow
}

function Read-CalyxOnOff([string]$Current, [bool]$NoPrompt, [string]$Question, [string]$Default = 'ON') {
    if ($Current) { if ($Current -notin @('ON', 'OFF')) { throw "$Question must be ON or OFF." }; return $Current }
    if ($NoPrompt) { return $Default }
    $answer = (Read-Host ("$Question ON or OFF [$Default]")).Trim().ToUpperInvariant()
    if (-not $answer) { return $Default }
    if ($answer -notin @('ON', 'OFF')) { throw "$Question must be ON or OFF." }
    return $answer
}

function Read-CalyxAdaptiveControls([string]$Current, [bool]$NoPrompt) {
    if (-not $Current -and -not $NoPrompt) { Write-CalyxAdaptiveHelp }
    return Read-CalyxOnOff $Current $NoPrompt 'Portfolio risk governor'
}

# 2026-11-03 owner: "make ask for cap option when installing the bat ... 4.5, 6, 8 and no cap and 3x, no cap per symbol".
# Prop Ready guard family only (Prop ready / Codex, FTMO any-broker, Best Prop 9 / 15). Enter keeps the tested 4.5 R / 3 R.
function Write-CalyxRiskCapHelp {
    Write-Host ''
    Write-Host 'OPEN-RISK CAPS - how much stop-loss risk may be open at the same time?' -ForegroundColor Cyan
    Write-Host '  R = your chosen risk per trade, measured on the starting balance. Every open trade counts its initial stop-loss risk.'
    Write-Host '  TOTAL cap: a new entry waits while all open trades plus the new one would exceed this many R.'
    Write-Host '    1 = 4.5 R (default, tested)   2 = 6 R   3 = 8 R   4 = no total cap'
    Write-Host '  PER-SYMBOL cap: the same rule for the trades on one symbol (gold, Nasdaq or USDJPY).'
    Write-Host '    1 = 3 R (default, tested)   2 = no per-symbol cap'
    Write-Host '  All other guards stay ON. The 3% daily reserve counts each open trade at 1.25 x its risk, so open risk stops near'
    Write-Host '  2.4% of the balance anyway (= 2.4 R at 1% risk, 4.8 R at 0.5%). At 1% risk 4.5 / 6 / 8 / none therefore behave the same.'
    Write-Host '  FTMO $100k replay (2026-11-03): 6 R = same pass rate at 1%, same Monte Carlo but a worse 2021-23 history at 0.5%.' -ForegroundColor Yellow
    Write-Host '  8 R and "no cap" were not tested. Bigger caps allow more trades (often several gold EAs) to lose at the same time.' -ForegroundColor Yellow
}

function Read-CalyxTotalRiskCap([string]$Current, [bool]$NoPrompt) {
    if ($Current) { if ($Current -notin @('4.5', '6', '8', 'NONE')) { throw 'Total open-risk cap must be 4.5, 6, 8 or NONE.' }; return $Current }
    if ($NoPrompt) { return '4.5' }
    Write-CalyxRiskCapHelp
    $answer = (Read-Host 'Total open-risk cap: 1 = 4.5 R, 2 = 6 R, 3 = 8 R, 4 = no cap [1]').Trim()
    $choice = @{ '' = '4.5'; '1' = '4.5'; '2' = '6'; '3' = '8'; '4' = 'NONE' }[$answer]
    if (-not $choice) { throw 'Choose 1, 2, 3 or 4.' }
    return $choice
}

function Read-CalyxSymbolRiskCap([string]$Current, [bool]$NoPrompt) {
    if ($Current) { if ($Current -notin @('3', 'NONE')) { throw 'Per-symbol cap must be 3 or NONE.' }; return $Current }
    if ($NoPrompt) { return '3' }
    $answer = (Read-Host 'Per-symbol open-risk cap: 1 = 3 R, 2 = no cap [1]').Trim()
    $choice = @{ '' = '3'; '1' = '3'; '2' = 'NONE' }[$answer]
    if (-not $choice) { throw 'Choose 1 or 2.' }
    return $choice
}

# Guard input value: the multiple, or 0 = that cap OFF.
function Get-CalyxCapMultiple([string]$Choice) { if ($Choice -eq 'NONE') { '0' } else { $Choice } }

# "450.00 (4.5 R)" or "no cap"; $Unit = one R in account currency.
function Get-CalyxCapText([string]$Choice, [double]$Unit) {
    if ($Choice -eq 'NONE') { return 'no cap' }
    $m = [double]::Parse($Choice, [Globalization.CultureInfo]::InvariantCulture)
    return ('{0:N2} ({1} R)' -f ($Unit * $m), $Choice)
}

$PackageRoot = $PSScriptRoot

function Assert-ChildPath([string]$Root, [string]$Path) {
    $base = [IO.Path]::GetFullPath($Root).TrimEnd('\') + '\'
    $full = [IO.Path]::GetFullPath($Path)
    if (-not $full.StartsWith($base, [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe path outside the intended directory.' }
    $cursor = $full
    while ($cursor -and $cursor.Length -ge $base.TrimEnd('\').Length) {
        if (Test-Path -LiteralPath $cursor) {
            if ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked directories are not supported by this installer.' }
        }
        $cursor = [IO.Path]::GetDirectoryName($cursor)
    }
    return $full
}
function Test-Package {
    $hashes = Get-Content -LiteralPath (Join-Path $PackageRoot 'Checksums.json') -Raw | ConvertFrom-Json
    foreach ($property in $hashes.PSObject.Properties) {
        $file = Assert-ChildPath $PackageRoot (Join-Path $PackageRoot $property.Name)
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing package file: $($property.Name)" }
        $sha=[Security.Cryptography.SHA256]::Create()
        try { $digest=[BitConverter]::ToString($sha.ComputeHash([IO.File]::ReadAllBytes($file))).Replace('-','') } finally { $sha.Dispose() }
        if ($digest -ine $property.Value) { throw "Package integrity check failed: $($property.Name). Extract the complete ZIP again." }
    }
    $package = Get-Content -LiteralPath (Join-Path $PackageRoot 'Package.json') -Raw | ConvertFrom-Json
    if ($package.entries.Count -ne 13 -or @($package.entries.key | Sort-Object -Unique).Count -ne 13) { throw 'Portfolio roster is incomplete or duplicated.' }
    if (@($package.entries | Where-Object { $_.key -in $package.orb_keys -and [double]$_.inputs.InpRewardRisk -ne 0.5 }).Count -ne 0) { throw 'An ORB target is not 0.5R.' }
    foreach ($entry in $package.entries) {
        [void](Assert-ChildPath $PackageRoot (Join-Path $PackageRoot $entry.expert))
        [void](Assert-ChildPath $PackageRoot (Join-Path $PackageRoot $entry.settings))
    }
    if (@($package.entries.magic | Sort-Object -Unique).Count -ne 13) { throw 'Duplicate portfolio magic numbers.' }
    return $package
}
function Assert-Risk([string]$Mode, [double]$Amount) {
    if ($Mode -notin @('PERCENT', 'FIXED_USD') -or [double]::IsNaN($Amount) -or [double]::IsInfinity($Amount) -or $Amount -le 0) { throw 'Select a positive fixed-USD amount or percentage.' }
    if ($Mode -eq 'PERCENT' -and $Amount -gt 10) { throw 'This package supports percentages greater than 0 and no higher than 10% per trade.' }
}
function Assert-RunningTerminal([object]$Candidate) {
    if (-not $Candidate.Running -or -not $Candidate.DataRoot) { throw 'Open a normal MT5 terminal and log into the desired account first. Portable/tester terminals are not supported.' }
    $processes = @(Get-CimInstance Win32_Process | Where-Object { $_.ExecutablePath -ieq $Candidate.Path -and $_.Name -match '^terminal(64)?\.exe$' })
    if ($processes.Count -ne 1) { throw 'The chosen terminal must have exactly one running process.' }
    if ([string]$processes[0].CommandLine -match '(?i)(?:^|\s)[/-](portable|tester|config)(?:[:=\s"]|$)') { throw 'Portable, custom-config and tester terminals are not supported. Open the normal MT5 terminal.' }
    $normalRoot = Join-Path $env:APPDATA 'MetaQuotes\Terminal'
    [void](Assert-ChildPath $normalRoot $Candidate.DataRoot)
}
function Invoke-AccountProbe([string]$Terminal) {
    $uv = Get-Command uv.exe -ErrorAction SilentlyContinue
    $python = Get-Command python.exe -ErrorAction SilentlyContinue
    $previousPreference = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        if ($uv) {
            $lines = @(& $uv.Source run --no-project --python 3.12 --with MetaTrader5 python (Join-Path $PackageRoot 'Probe-MT5.py') --terminal $Terminal 2>&1)
        } elseif ($python) {
            $lines = @(& $python.Source (Join-Path $PackageRoot 'Probe-MT5.py') --terminal $Terminal 2>&1)
        } else { throw 'Install uv, or Python 3 with the MetaTrader5 package, then run this BAT again.' }
        $code = $LASTEXITCODE
    } finally { $ErrorActionPreference = $previousPreference }
    # uv dependency messages may precede the single JSON response.
    $text = $lines -join "`n"
    $start = $text.IndexOf('{')
    if ($code -ne 0 -or $start -lt 0) { throw "MT5 account detection failed. Check the running terminal/login and the Python MetaTrader5 dependency.`n$text" }
    $probe = $text.Substring($start) | ConvertFrom-Json
    if (-not $probe.ok) { throw 'Unable to read the active MT5 account.' }
    return $probe
}
function Assert-Account([object]$Probe, [object]$Candidate, [string]$Mode) {
    if (-not $Probe.terminal.connected -or [long]$Probe.account.login -le 0) { throw 'The selected MT5 account is not connected and logged in.' }
    if ([IO.Path]::GetFullPath($Probe.terminal.path).TrimEnd('\') -ine [IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($Candidate.Path))) { throw 'The API returned a different terminal installation.' }
    if ([IO.Path]::GetFullPath($Probe.terminal.data_path).TrimEnd('\') -ine [IO.Path]::GetFullPath($Candidate.DataRoot).TrimEnd('\')) { throw 'The API returned a different MT5 data directory.' }
    if ([int]$Probe.account.margin_mode -ne 2) { throw 'These selected EAs require a hedging account, not a netting account.' }
    if (-not $Probe.account.trade_allowed) { throw 'Trading is not allowed on this account. Check investor/read-only login.' }
    if ($Mode -eq 'FIXED_USD' -and (([string]$Probe.account.currency) -cnotmatch '^[A-Z]{3}$' -or $Probe.account.currency -in @('USC','EUC','GBC'))) { throw 'Fixed USD cannot infer non-standard/cent currencies; select percentage risk.' }
    foreach ($name in @('balance', 'equity')) {
        $amount = [double]$Probe.account.$name
        if ([double]::IsNaN($amount) -or [double]::IsInfinity($amount) -or $amount -le 0) { throw "Account $name must be positive and finite." }
    }
    if ([string]$Probe.account.server -match '[\r\n\t=<>]' -or -not $Probe.account.server) { throw 'Unsupported account server identifier.' }
}
function Get-Portfolio([object]$Package, [object]$Probe) {
    $aliases = @{ USDJPY = @('USDJPY'); USTEC = @('USTEC', 'US100', 'NAS100', 'UT100', 'NDX100', 'NASDAQ', 'NQ100', 'NASDAQ100'); XAUUSD = @('XAUUSD', 'GOLD'); BTCUSD = @('BTCUSD', 'BTCUSDT', 'BTCUSD.', 'BTC/USD', 'BITCOIN', 'BTCUSDm'); UK100 = @('UK100', 'UK100CASH', 'FTSE100', 'FTSE', 'UKX', 'UK100CFD', 'GBR100') }
    $mapping = @{}
    foreach ($canonical in @(@('USDJPY', 'USTEC', 'XAUUSD', 'UK100', 'BTCUSD') | Where-Object { $_ -in @($Package.entries | ForEach-Object { [string]$_.canonical }) })) {
        $symbol = Find-BrokerSymbol @($Probe.symbols | Where-Object { [int]$_.trade_mode -eq 4 }) $aliases[$canonical]
        if (-not $symbol -or [string]$symbol.name -match '[\r\n\t=<>]') { throw "No fully tradable CFD symbol was found for $canonical. No partial portfolio will be installed." }
        $mapping[$canonical] = [string]$symbol.name
    }
    foreach ($entry in $Package.entries) {
        [pscustomobject]@{ Key=$entry.key; Label=$entry.label; BrokerSymbol=$mapping[$entry.canonical]; Period=[int]$entry.period; Magic=[long]$entry.magic; Hourly=[bool]$entry.hourly; Expert=[IO.Path]::GetFileName($entry.expert); ExpertFullPath=(Join-Path $PackageRoot $entry.expert); SetFullPath=(Join-Path $PackageRoot $entry.settings) }
    }
}
function Get-EffectiveInputs([object]$Item) {
    $inputs = Read-SetInputs $Item.SetFullPath
    $cash = $RiskMode -eq 'FIXED_USD'
    $inputs['InpRiskPercent'] = '0.5' # Native calibration; selected allocation is separate.
    $inputs['InpPortfolioPercent'] = if ($cash) { '0.5' } else { $RiskValue.ToString('G17', [Globalization.CultureInfo]::InvariantCulture) }
    $inputs['InpAdaptivePortfolioControls'] = 'false'
    $inputs['InpPortfolioRiskMode'] = if ($cash) { '1' } else { '0' }
    $inputs['InpPortfolioFixedUSD'] = if ($cash) { $RiskValue.ToString('G17', [Globalization.CultureInfo]::InvariantCulture) } else { '50.0' }
    $inputs['InpPortfolioExpectedLogin'] = [string]$ActiveLogin
    $inputs['InpPortfolioExpectedServer'] = [string]$ActiveServer
    $inputs['InpPortfolioExpectedSymbol'] = [string]$Item.BrokerSymbol
    $inputs['InpPortfolioInstallNonce'] = [string]$InstallNonce
    $inputs['InpCalyxNoOpposite'] = if ($script:NoOpposite -eq 'ON') { 'true' } else { 'false' }   # Calyx No Opposite (2026-11-17)
    $inputs['InpCalyxNewsBlock'] = if ($script:NewsGuard -ne 'OFF') { 'true' } else { 'false' }   # Calyx News Guard (2026-11-18)
    $inv0 = [Globalization.CultureInfo]::InvariantCulture   # Calyx Live 2026-12-29: dynamic risk min..max + account caps (RiskSupport.mqh / CalyxNoOpposite.mqh)
    $inputs['InpLiveRisk'] = 'true'; $inputs['InpLiveRiskMax'] = $script:RiskMax.ToString('G17', $inv0); $inputs['InpLiveRiskMin'] = $script:RiskMin.ToString('G17', $inv0)
    $inputs['InpLiveDDSpan'] = '15.0'; $inputs['InpLiveOpenRiskCap'] = $OpenRiskCap.ToString('G17', $inv0); $inputs['InpLiveDailyStop'] = $DailyStop.ToString('G17', $inv0)
    $inputs['InpLiveMaxRiskMoney'] = $MaxRiskMoney.ToString('G17', $inv0); $inputs['InpLiveMinCut'] = '0.5'; $inputs['InpLiveMinLotMultiple'] = '1.5'
    $inputs['InpLiveStart'] = [string]$script:LiveStart
    if ($Item.Key -eq 'nasdaq-5m-candle-momentum') {   # 2026-11-18: Nasdaq 5M at a fraction of the chosen risk (tested 0.75)
        $inv = [Globalization.CultureInfo]::InvariantCulture
        if ($cash) { $inputs['InpPortfolioFixedUSD'] = ([double]::Parse($inputs['InpPortfolioFixedUSD'], $inv) * $NasdaqRiskFactor).ToString('G17', $inv) }
        else { $inputs['InpPortfolioPercent'] = ([double]::Parse($inputs['InpPortfolioPercent'], $inv) * $NasdaqRiskFactor).ToString('G17', $inv) }
    }
    if ($Item.Key -eq 'nasdaq-5m-candle-momentum') { $inputs['InpRequireDIAgreement']=if ($NasdaqDIFilter -eq 'OFF') { 'false' } else { 'true' } ; Set-CalyxNasdaqVersion $inputs $NasdaqStopVersion }
    if ($Item.Key -eq 'usdjpy-london-open-momentum') { $inputs['InpRequireDIAgreement']=if ($UsdJpyDIFilter -eq 'OFF') { 'false' } else { 'true' } }
    if ($Item.Hourly) {
        $inputs['InpSizingMode'] = if ($cash) { '2' } else { '1' }
        $inputs['InpFixedRiskMoney'] = if ($cash) { $inputs['InpPortfolioFixedUSD'] } else { '100.0' }
        $inputs['InpAllowRealAccount'] = 'true'
    }
    return $inputs
}
function Assert-ChartInputs([string]$Path, [object[]]$Items) {
    Test-ManagedProfile $Path $Items 'Chart audit'
    for ($index=0; $index -lt $Items.Count; $index++) {
        $text = Get-Content -LiteralPath (Join-Path $Path ('chart{0:D2}.chr' -f ($index+1))) -Raw
        $inputs = Get-EffectiveInputs $Items[$index]
        foreach ($key in $inputs.Keys) {
            if (-not ($text -match ('(?m)^' + [regex]::Escape("$key=$($inputs[$key])") + '\r?$'))) { throw "Risk/settings verification failed for $($Items[$index].Label): $key" }
        }
    }
}
function Get-PreviousProfile([string]$DataRoot) {
    $config = Join-Path $DataRoot 'config\common.ini'
    if (Test-Path -LiteralPath $config) {
        $section = ''
        foreach ($line in Get-Content -LiteralPath $config) {
            if ($line -match '^\[(.+)\]') { $section=$matches[1] }
            if ($section -ieq 'Charts' -and $line -match '^ProfileLast=(.+)$') {
                $name=$matches[1].Trim()
                if ($name -notmatch '[\\/:<>"\r\n]' -and $name -notin @('.', '..') -and (Test-Path -LiteralPath (Join-Path $DataRoot "MQL5\Profiles\Charts\$name"))) { return $name }
            }
        }
    }
    return 'Default'
}
function Start-Profile([string]$Terminal, [string]$Name) {
    if ($Name -match '["\r\n]') { throw 'Invalid profile name.' }
    [void](Start-Process -FilePath $Terminal -ArgumentList ('/profile:"{0}"' -f $Name) -WindowStyle Hidden -PassThru)
}
function Test-Loaded([string]$CommonFiles, [object[]]$Items) {
    $ready = 0
    foreach ($item in $Items) {
        $marker = Join-Path $CommonFiles ("CalyxCurrent14ORB05-$($item.Magic).tsv")
        if (-not (Test-Path -LiteralPath $marker)) { continue }
        try {
            $parts = (Get-Content -LiteralPath $marker -Raw).Trim() -split "`t"
            $now=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
            $mode=if ($RiskMode -eq 'FIXED_USD') { '1' } else { '0' }
            $cash=if ($RiskMode -eq 'FIXED_USD') { $RiskValue } else { 50.0 }
            if ($parts.Count -eq 8 -and [Math]::Abs($now-[long]$parts[0]) -le 120 -and $parts[1] -ceq [string]$ActiveLogin -and $parts[2] -ceq $ActiveServer -and $parts[3] -ceq $item.BrokerSymbol -and $parts[4] -ceq [string]$item.Magic -and $parts[5] -ceq $InstallNonce -and $parts[6] -eq $mode -and [Math]::Abs([double]::Parse($parts[7],[Globalization.CultureInfo]::InvariantCulture)-$cash) -lt 0.00000001) { $ready++ }
        } catch { }
    }
    return $ready -eq @($Items).Count
}

function Main {
    $package = Test-Package
    . (Join-Path $PackageRoot 'Installer-Helpers.ps1')
    # A failure must unwind the transaction instead of terminating from a helper.
    function Stop-WithMessage([string]$Message) { throw $Message }
    $ProfileName = [string]$package.profile
    $ExpertFolderName = $ProfileName
    if ($ValidateOnly) {
        if ($RiskMode) { Assert-Risk $RiskMode $RiskValue }
        Write-Host 'Validated all selected compiled EAs, presets and installer files. No MT5/API/account accessed.' -ForegroundColor Green
        return
    }
    if (-not $RiskMode) { $script:RiskMode='PERCENT' }   # owner 2026-12-08: always a percentage of the current balance
    # Calyx Live 2026-12-29 (owner: "make it ask for risk max and min"): risk follows the closed-balance drawdown, MAX at the peak -> MIN at 15% below it.
    function Read-LivePercent([string]$Question, [double]$Default) {
        $a=(Read-Host ("$Question [{0}]" -f $Default.ToString([Globalization.CultureInfo]::InvariantCulture))).Trim().Replace(',','.')
        $v=0.0; if (-not $a) { return $Default }
        if (-not [double]::TryParse($a,[Globalization.NumberStyles]::Float,[Globalization.CultureInfo]::InvariantCulture,[ref]$v)) { throw 'Type a number, e.g. 1 or 3' }
        return $v
    }
    Write-Host ''
    Write-Host 'RISK PER TRADE - % of the CURRENT balance, the same for every EA, DYNAMIC:' -ForegroundColor Cyan
    Write-Host '  At the account high (highest closed balance) every trade risks the MAX %.'
    Write-Host '  As the closed balance falls below that high, risk steps down in a straight line and reaches the MIN % at 15% below the high (MIN below that).'
    Write-Host '  Back at a new high = MAX again. Tested: MIN 1, MAX 3 (Live Profile 10K study, Exness 2020-2026, simulation).'
    if ($RiskMin -le 0) { $script:RiskMin = Read-LivePercent 'Risk MIN % per trade' 1.0 }
    if ($RiskMax -le 0) { $script:RiskMax = Read-LivePercent 'Risk MAX % per trade' 3.0 }
    if ($script:RiskMin -le 0 -or $script:RiskMax -lt $script:RiskMin -or $script:RiskMax -gt 10) { throw 'Risk MIN must be above 0 and no higher than MAX; MAX at most 10.' }
    $script:RiskValue=$script:RiskMax
    Write-Host ('CALYX - LIVE PROFILE (13 EAs, NO PROP GUARD): risk {0}% (at the high) down to {1}% (15% below the high) of the CURRENT BALANCE per trade on every EA' -f $RiskMax, $RiskMin) -ForegroundColor Green
    Write-Host ('ACCOUNT RULES: total open risk (all stop losses) max {0}% of the balance (a new trade is cut to fit, or skipped below 0.5%); no new entries after a {1}% closed loss in a day; max {2} per trade (0 = no cap).' -f $OpenRiskCap, $DailyStop, $MaxRiskMoney) -ForegroundColor Green
    Assert-Risk $RiskMode $RiskValue
    Write-Host 'Lots round DOWN to the risk; the broker minimum lot is used only when it risks at most 1.5x the target, otherwise the trade is skipped. Gaps, slippage and costs can exceed the target.' -ForegroundColor Yellow
    Write-Host 'Pending orders are checked when placed (not again when they fill). No prop-firm limits. This is a high-risk setting: the simulation dropped up to 45% from a high.' -ForegroundColor Yellow
    $NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion $false
    $WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat $false   # Calyx Weekend Flat (2026-11-11)
    $script:NoOpposite=Read-CalyxNoOpposite $NoOpposite $false   # Calyx No Opposite (2026-11-17)
    $script:NewsGuard=Read-CalyxNewsGuard $NewsGuard $false '5'   # Calyx News Guard (2026-11-18): 5 min covers FTMO funded / The5ers (2) and FundingPips (5)
    $script:NasdaqRiskFactor=1   # Live profile: Nasdaq 5M at full risk (as simulated)
    $package.entries=@(Select-CalyxEntries @($package.entries) $SkipEAs $false 'key' 'label' 'canonical')   # owner 2026-11-11: one by one
    foreach ($parameter in @('NasdaqDIFilter','UsdJpyDIFilter')) {
        if (-not (Get-Variable -Name $parameter -ValueOnly)) {
            $label=if ($parameter -eq 'NasdaqDIFilter') {'Nasdaq 5M'} else {'USDJPY London'}
            $tested='ON'; $answer=(Read-Host "$label DI filter ON or OFF (recommended $tested) [$tested]").Trim().ToUpperInvariant(); if (-not $answer) { $answer=$tested }
            if ($answer -notin @('ON','OFF')) { throw 'Choose ON or OFF.' }; Set-Variable -Scope Script -Name $parameter -Value $answer
        }
    }
    Write-Host 'Tested: Nasdaq 5M DI ON and USDJPY London DI ON.' -ForegroundColor Yellow
    $candidates=@(Get-Mt5Candidates | Where-Object { $_.Running })
    if ($candidates.Count -eq 0) { throw 'Open your normal MT5 terminal and log into the target account first.' }
    if ($TargetTerminal -and -not @($candidates | Where-Object { [IO.Path]::GetFullPath($_.Path) -ieq [IO.Path]::GetFullPath($TargetTerminal) }).Count) { throw 'The requested target terminal is not running.' }
    $selected=Select-Mt5Candidate $candidates
    Assert-RunningTerminal $selected
    $probe=Invoke-AccountProbe $selected.Path
    Assert-Account $probe $selected $RiskMode
    $portfolio=@(Get-Portfolio $package $probe)
    $ActiveLogin=[string]$probe.account.login
    $ActiveServer=[string]$probe.account.server
    $InstallNonce=[guid]::NewGuid().ToString('N')
    $startFile=Join-Path (Join-Path $probe.terminal.commondata_path 'Files') ("CalyxLive13-start-{0}.txt" -f $ActiveLogin)
    if ((Test-Path -LiteralPath $startFile) -and -not $ResetPeak) { $script:LiveStart=[long]((Get-Content -LiteralPath $startFile -Raw).Trim()); $peakNote='kept from the first install (run with -ResetPeak to start again)' }
    else { $script:LiveStart=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds(); $peakNote='starts now (first install or -ResetPeak)' }
    Write-Host ("Account high tracking from {0} UTC - {1}." -f [DateTimeOffset]::FromUnixTimeSeconds($script:LiveStart).UtcDateTime.ToString('yyyy-MM-dd HH:mm'), $peakNote) -ForegroundColor Cyan
    Write-Host ("Active account: {0} / {1} / {2}" -f $ActiveLogin,$ActiveServer,$probe.account.currency) -ForegroundColor Cyan
    $bal=[double]$probe.account.balance   # 2026-12-09 owner: approximate risk of every EA before applying
    Write-Host ''
    Write-Host ("RISK PER TRADE (approx. loss if the stop loss is hit) on the current balance {0:N2} {1}: at the high {2}%, at 15% below the high {3}%:" -f $bal,$probe.account.currency,$RiskMax,$RiskMin) -ForegroundColor Cyan
    foreach ($item in $portfolio) { $hi=$bal*$RiskMax/100; $lo=$bal*$RiskMin/100; if ($MaxRiskMoney -gt 0) { $hi=[Math]::Min($hi,$MaxRiskMoney); $lo=[Math]::Min($lo,$MaxRiskMoney) }
        Write-Host ("  {0,-40} {1,-10} {2,4} min   approx {3,10:N2} (high) / {4,10:N2} (low) {5}" -f $item.Label,$item.BrokerSymbol,$item.Period,$hi,$lo,$probe.account.currency) }
    Write-Host ('The total of all open trades is capped at {0}% of the balance. Answer N below and run the BAT again to choose another risk.' -f $OpenRiskCap) -ForegroundColor Yellow
    Write-Host ("Chosen risk: MIN {0}% / MAX {1}% per trade. Nasdaq DI=$NasdaqDIFilter; USDJPY DI=$UsdJpyDIFilter." -f $RiskMin,$RiskMax)
    Write-Host ("A separate 13-chart profile will replace current chart management, not delete it. {0} open position(s) will NOT be closed. EAs excluded from this profile will stop managing their trades." -f $probe.account.open_positions) -ForegroundColor Yellow
    Write-Host 'MT5 will restart once. Algo Trading preferences stay unchanged; profile-change protection may switch it OFF. Check the toolbar afterwards.' -ForegroundColor Yellow
    if ($PreflightOnly) { Write-Host 'Preflight complete; no terminal restart or MT5 data-folder writes. Symbol inspection may subscribe Market Watch symbols.'; return }
    if (-not $Yes -and (Read-Host 'Apply these selected EAs to this account? [y/N]') -notin @('y','Y','yes','YES')) { Write-Host 'Cancelled. No portfolio installed.'; return }
    Assert-RunningTerminal $selected
    $latest=Invoke-AccountProbe $selected.Path
    Assert-Account $latest $selected $RiskMode
    if ([string]$latest.account.login -cne $ActiveLogin -or [string]$latest.account.server -cne $ActiveServer) { throw 'The account changed during setup. Nothing installed; run again.' }
    $dataRoot=[IO.Path]::GetFullPath($selected.DataRoot)
    $stage=Assert-ChildPath $dataRoot (Join-Path $dataRoot "MQL5\Profiles\CalyxLive13Setup\$InstallNonce")
    [void](New-Item -ItemType Directory -Path $stage)
    $targets=@(
        @{Name='Experts'; Path=(Join-Path $dataRoot "MQL5\Experts\$ProfileName")},
        @{Name='Settings'; Path=(Join-Path $dataRoot "MQL5\Profiles\Tester\$ProfileName")},
        @{Name='Charts'; Path=(Join-Path $dataRoot "MQL5\Profiles\Charts\$ProfileName")}
    )
    foreach ($target in $targets) {
        $target.Path=Assert-ChildPath $dataRoot $target.Path
        [void](New-Item -ItemType Directory -Path (Join-Path $stage $target.Name))
    }
    $previousProfile=Get-PreviousProfile $dataRoot
    for ($index=0; $index -lt $portfolio.Count; $index++) {
        $item=$portfolio[$index]
        Copy-Item -LiteralPath $item.ExpertFullPath -Destination (Join-Path $stage "Experts\$($item.Expert)")
        $inputs=Get-EffectiveInputs $item
        $setText=@($inputs.Keys | ForEach-Object { "$_=$($inputs[$_])" }) -join "`r`n"
        [IO.File]::WriteAllText((Join-Path $stage "Settings\$($item.Key).set"), $setText+"`r`n", [Text.Encoding]::Unicode)
        $chart=New-ChartText $item $item.BrokerSymbol ([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()+$index) $index
        [IO.File]::WriteAllText((Join-Path $stage ('Charts\chart{0:D2}.chr' -f ($index+1))), $chart, [Text.Encoding]::Unicode)
    }
    [IO.File]::WriteAllText((Join-Path $stage 'Charts\order.wnd'), ((1..$portfolio.Count | ForEach-Object { 'chart{0:D2}.chr' -f $_ }) -join "`r`n")+"`r`n", [Text.Encoding]::Unicode)
    Assert-ChartInputs (Join-Path $stage 'Charts') $portfolio
    Add-CalyxWeekendFlatChart $WeekendFlat (Join-Path $stage 'Charts') $dataRoot ([string]$portfolio[0].BrokerSymbol) $PackageRoot   # Calyx Weekend Flat (2026-11-11)
    Add-CalyxNewsGuardChart $script:NewsGuard (Join-Path $stage 'Charts') $dataRoot ([string]$portfolio[0].BrokerSymbol) $PackageRoot   # Calyx News Guard (2026-11-18)
    $moved=@(); $installed=@(); $closed=$false
    try {
        Close-TargetTerminal $selected.Path
        $closed=$true
        foreach ($target in $targets) {
            if (Test-Path -LiteralPath $target.Path) {
                $backup=Join-Path $stage ("Backup-"+$target.Name)
                [void](Assert-ChildPath $dataRoot $backup)
                Move-Item -LiteralPath $target.Path -Destination $backup
                $moved+=$target
            }
            [void](New-Item -ItemType Directory -Path ([IO.Path]::GetDirectoryName($target.Path)) -Force)
            Move-Item -LiteralPath (Join-Path $stage $target.Name) -Destination $target.Path
            $installed+=$target
        }
        Assert-ChartInputs $targets[2].Path $portfolio
        $receipt=@{Version=$package.version; Account=$ActiveLogin; Server=$ActiveServer; RiskMode=$RiskMode; RiskValue=$RiskValue; RiskMin=$RiskMin; RiskMax=$RiskMax; OpenRiskCap=$OpenRiskCap; DailyStop=$DailyStop; MaxRiskMoney=$MaxRiskMoney; LiveStart=$script:LiveStart; NasdaqDI=$NasdaqDIFilter; UsdJpyDI=$UsdJpyDIFilter; Profile=$ProfileName; PreviousProfile=$previousProfile; CreatedUtc=[DateTime]::UtcNow.ToString('o'); Nonce=$InstallNonce; Entries=$portfolio; Status='Awaiting initialization'; Backups=$stage}
        $receipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $stage 'Receipt.json') -Encoding UTF8
        if (-not (Test-Path -LiteralPath $startFile) -or $ResetPeak) { [IO.File]::WriteAllText($startFile, [string]$script:LiveStart) }   # Calyx Live: keep the high start for re-runs
        Start-Profile $selected.Path $ProfileName
        $commonFiles=Join-Path $probe.terminal.commondata_path 'Files'
        $deadline=[DateTime]::UtcNow.AddSeconds(120)
        do { Start-Sleep -Milliseconds 1000; $loaded=Test-Loaded $commonFiles $portfolio } while (-not $loaded -and [DateTime]::UtcNow -lt $deadline)
        if (-not $loaded) { throw 'All selected EA initialization confirmations were not received. Check MT5 Experts/Journal for missing market history or EA load errors.' }
        $after=Invoke-AccountProbe $selected.Path
        Assert-Account $after $selected $RiskMode
        if ([string]$after.account.login -cne $ActiveLogin -or [string]$after.account.server -cne $ActiveServer) { throw 'MT5 restarted on a different account. The account-bound EAs will not trade it.' }
        $receipt.Status='All selected initialized'; $receipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $stage 'Receipt.json') -Encoding UTF8
        Write-Host 'SUCCESS: all selected EAs initialized on the selected account. Check Algo Trading is ON if you want live trading.' -ForegroundColor Green
        Write-Host "Backup/settings receipt: $stage"
    } catch {
        $failure=$_.Exception.Message
        if ($closed) {
            try {
                Close-TargetTerminal $selected.Path
                foreach ($target in $installed) {
                    [void](Assert-ChildPath $dataRoot $target.Path)
                    if (Test-Path -LiteralPath $target.Path) { Move-Item -LiteralPath $target.Path -Destination (Join-Path $stage ('Failed-'+$target.Name)) }
                }
                foreach ($target in $moved) { Move-Item -LiteralPath (Join-Path $stage ('Backup-'+$target.Name)) -Destination $target.Path }
                Start-Profile $selected.Path $previousProfile
                Write-Host 'Previous profile/files restored. No positions were closed; trades could have occurred while the new profile was running.' -ForegroundColor Yellow
            } catch { Write-Host "Automatic recovery could not finish. Files are recoverable in $stage. Restore the previous profile in MT5; do not run duplicate EAs." -ForegroundColor Red }
        }
        throw $failure
    }
}
try { Main; exit 0 } catch { Write-Host $_.Exception.Message -ForegroundColor Red; exit 1 }
