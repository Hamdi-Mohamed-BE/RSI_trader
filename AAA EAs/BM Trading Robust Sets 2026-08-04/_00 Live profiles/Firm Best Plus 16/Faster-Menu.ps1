# BEST PLUS 16 - FASTER VERSION risk menu (owner 2026-12-31: "faster challenge pass, as long as the pass rate is 50%+" -> "make its bat ask which risk and show its stats").
# Shows the tested challenge stats for each risk, asks for a choice, then runs the normal one-click installer with that risk:
#   -Step 2 -> Ready-BestPlus16-FTMO2S.ps1 -Phase Phase1 | Phase2      (stats: Best Plus 16 Out Of Sample 2026-12-30/FAST2S.json, fast2s.py)
#   -Step 1 -> Ready-BestPlus16-FTMO.ps1   -Phase Challenge             (stats: FAST1S.json, fast1s.py; looser open cap FAST1S_OPEN.json = no change)
# Stats = $25k, every weekday start; "2022-25" = FTMO prices (in-sample), "2020-21" = data never used to build the profile. Funded is NOT in this menu:
# use the normal FUNDED one-click BAT (2-Step 0.25%, 1-Step 0.20%). Everything else (guard rules, weekend flat, news, caps) = the normal one-click BAT.
[CmdletBinding()]
param([Parameter(Mandatory = $true)][ValidateSet('1', '2')][string]$Step, [ValidateSet('Phase1', 'Phase2', 'Challenge')][string]$Phase = 'Phase1', [switch]$ValidateOnly)
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$inv = [Globalization.CultureInfo]::InvariantCulture

# risk, pass rate 2022-25 / 2020-21, passed within 30 days, median days to pass, challenges lost   (pass = both phases for the 2-Step)
if ($Step -eq '2') {
    $script = Join-Path $here 'Ready-BestPlus16-FTMO2S.ps1'
    if ($Phase -eq 'Challenge') { $Phase = 'Phase1' }
    $rows = @(
        @{ n = 1; r = 0.25; pass = '100% / 100%'; p30 = '18% / 10%'; med = '57 / 63'; lost = '0% / 0%';   note = 'normal BAT setting, slowest, safest' },
        @{ n = 2; r = 0.40; pass = '77% / 95%';   p30 = '40% / 42%'; med = '30 / 34'; lost = '23% / 5%';  note = 'middle' },
        @{ n = 3; r = 0.50; pass = '75% / 78%';   p30 = '50% / 53%'; med = '24 / 23'; lost = '25% / 22%'; note = 'RECOMMENDED faster version' },
        @{ n = 4; r = 0.60; pass = '66% / 62%';   p30 = '53% / 48%'; med = '18 / 20'; lost = '34% / 38%'; note = 'faster, 1 in 3 lost' },
        @{ n = 5; r = 0.75; pass = '50% / 53%';   p30 = '47% / 47%'; med = '14 / 16'; lost = '50% / 47%'; note = 'coin flip, at your 50% limit' })
    $def = 3
    $title = 'FTMO 2-STEP ' + $(if ($Phase -eq 'Phase2') { 'PHASE 2 (Verification)' } else { 'PHASE 1 (Challenge)' })
    $passText = 'pass = BOTH phases passed (Phase 1 +10% then Phase 2 +5%), same risk in both phases'
} else {
    $script = Join-Path $here 'Ready-BestPlus16-FTMO.ps1'
    $Phase = 'Challenge'
    $rows = @(
        @{ n = 1; r = 0.25; pass = '99% / 100%'; p30 = '28% / 27%'; med = '45 / 48'; lost = '1% / 0%';   note = 'RECOMMENDED: also the FASTEST on the 1-Step' },
        @{ n = 2; r = 0.40; pass = '88% / 100%'; p30 = '20% / 15%'; med = '47 / 59'; lost = '12% / 0%';  note = 'not faster' },
        @{ n = 3; r = 0.50; pass = '80% / 97%';  p30 = '27% / 17%'; med = '38 / 63'; lost = '20% / 3%';  note = 'faster only in 2022-25, slower in 2020-21' },
        @{ n = 4; r = 0.60; pass = '75% / 95%';  p30 = '27% / 11%'; med = '38 / 74'; lost = '25% / 5%';  note = 'not faster' })
    $def = 1
    $title = 'FTMO 1-STEP CHALLENGE'
    $passText = 'pass = +10% reached (1-Step: 3% daily limit, 10% trailing max loss, best-day rule)'
}
foreach ($p in @($script)) { if (-not (Test-Path -LiteralPath $p)) { throw "Missing file: $p" } }

Write-Host ''
Write-Host ("BEST PLUS 16 - FASTER VERSION - {0} - 18 EAs" -f $title) -ForegroundColor Green
Write-Host 'Same EAs and guard rules as the normal one-click BAT; only the risk per trade changes. Choose it below.' -ForegroundColor Yellow
Write-Host ''
Write-Host 'TESTED CHALLENGE STATS ($25k, every weekday start; first number 2022-2025 FTMO prices, second 2020-2021 = data never used to build the profile)' -ForegroundColor Cyan
Write-Host ('  ' + $passText)
Write-Host ''
Write-Host ('  {0,-3} {1,-7} {2,-13} {3,-15} {4,-17} {5,-12} {6}' -f '#', 'Risk', 'Pass rate', 'Passed <=30 d', 'Median days', 'Lost', '')
Write-Host ('  ' + ('-' * 108))
foreach ($x in $rows) {
    $line = '  {0,-3} {1,-7} {2,-13} {3,-15} {4,-17} {5,-12} {6}' -f $x.n, ($x.r.ToString('0.00', $inv) + '%'), $x.pass, $x.p30, $x.med, $x.lost, $x.note
    if ($x.n -eq $def) { Write-Host $line -ForegroundColor Green } else { Write-Host $line }
}
Write-Host ''
if ($Step -eq '2') {
    Write-Host '  Use the SAME number for Phase 1 and Phase 2. Once funded, run the normal "FTMO 2-Step FUNDED (one click)" BAT at 0.25% (funded lost 0-5% in 12 months).' -ForegroundColor Yellow
} else {
    Write-Host '  On the 1-Step more risk does NOT pass faster: the 3% daily limit, the 2.5% daily reserve and the best-day rule block the extra trades (a looser open-risk cap was also tested: no change).' -ForegroundColor Yellow
    Write-Host '  For a faster pass use the 2-Step faster version. Once funded, run the normal "FTMO FUNDED 0.20 (one click)" BAT.' -ForegroundColor Yellow
}
Write-Host '  Simulations on FTMO prices, not a promise: a lost challenge means buying a new one.'
Write-Host ''

$pick = $null
if ($ValidateOnly) { $pick = $rows | Where-Object { $_.n -eq $def } }
else {
    while (-not $pick) {
        $a = (Read-Host ('Choose 1-{0} [{1}]' -f $rows.Count, $def)).Trim()
        if (-not $a) { $a = [string]$def }
        $pick = $rows | Where-Object { [string]$_.n -eq $a }
        if (-not $pick) { Write-Host ('Type a number from 1 to {0}.' -f $rows.Count) -ForegroundColor Red }
    }
}
$risk = [double]$pick.r
Write-Host ('Selected: {0}% per trade  |  pass {1}  |  passed within 30 days {2}  |  median {3} days  |  lost {4}' -f $risk.ToString('0.00', $inv), $pick.pass, $pick.p30, $pick.med, $pick.lost) -ForegroundColor Green

$a2 = @('-Phase', $Phase, '-Risk', $risk.ToString('0.###', $inv))
if ($ValidateOnly) { $a2 += '-ValidateOnly' }
& powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File $script @a2
$code = $LASTEXITCODE
if ($code -eq 0 -and -not $ValidateOnly -and $Step -eq '2' -and $Phase -eq 'Phase1') {
    Write-Host 'Faster version: on the Phase 2 login run "Best Plus 16 - FTMO 2-Step PHASE 2 FASTER" and pick the same number.' -ForegroundColor Yellow
}
exit $code
