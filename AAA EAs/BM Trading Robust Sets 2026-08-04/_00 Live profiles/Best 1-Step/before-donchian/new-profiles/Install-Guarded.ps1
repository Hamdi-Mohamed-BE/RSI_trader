# Best FTMO profile yet - guarded installer (FTMO 1-Step). Asks Challenge or Funded and applies the best rules for that phase.
# The EAs, guard and installer are the tested Best 1-Step package (BM Trading Robust Sets 2026-08-04\_00 Live profiles\Best 1-Step); this folder must stay inside the repository.
#
# PHASE RULES (FTMO pages read 2026-12-21; 1-Step daily loss 3%, max loss 10% EOD trailing and best day 50% are the SAME in both phases and are always enforced):
#   Rule                         Challenge                                  Funded (FTMO Account, Standard)
#   News +-2 min (high impact)   OFF  - allowed in the evaluation           ON   - forbidden on the funded account
#   Weekend / holiday flat       see $ChallengeWeekendFlat below            ON   - funded must close before breaks > 2 h
#   Risk per trade               asked (Enter = 0.5%)                       asked (Enter = 0.5%)
# Challenge weekend flat stays ON: holding over weekends in the challenge was tested 2026-12-21 (FTMO Phase Rules 2026-12-21) - see README.md for the result.
param([ValidateSet('', 'Challenge', 'Funded')][string]$Phase = '', [switch]$ValidateOnly)
Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$ChallengeWeekendFlat = 'ON'
$ready = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Best 1-Step\Ready-For-FTMO.ps1'))
if (-not (Test-Path -LiteralPath $ready)) { throw "Missing the Best 1-Step package: $ready (keep this folder inside the repository)" }
$a = @('-ChallengeWeekendFlat', $ChallengeWeekendFlat)
if ($Phase) { $a += @('-Phase', $Phase) }
if ($ValidateOnly) { $a += '-ValidateOnly' }
& powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File $ready @a
exit $LASTEXITCODE
