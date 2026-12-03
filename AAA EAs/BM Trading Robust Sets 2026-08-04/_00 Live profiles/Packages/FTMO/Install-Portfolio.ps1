[CmdletBinding()]
param(
    [string]$TargetTerminal,
    [ValidateSet('FTMO17','PROP_READY9')][string]$PortfolioVariant='FTMO17',
    [ValidateSet('PERCENT','FIXED_USD')][string]$RiskMode='FIXED_USD',
    [double]$RiskValue=75,   # 2026-11-25 owner: 0.75% of $10k
    [ValidateSet('ON','OFF')][string]$UsdJpyDIFilter='ON',
    [ValidateSet('Challenge','Verification','Funded')][string]$Phase='Challenge',
    [ValidateSet('ON','OFF')][string]$NasdaqDIFilter='ON',
    [ValidateSet('','ON','OFF')][string]$WeekendFlat='',
    [ValidateSet('','NEW','OLD')][string]$NasdaqStopVersion='',
    [switch]$PromptNasdaqDIFilter,
    [switch]$ValidateOnly,
    [switch]$PreflightOnly
)
Set-StrictMode -Version Latest
. (Join-Path $PSScriptRoot '..\..\Calyx-InstallChoices.ps1')
$ErrorActionPreference='Stop'
# Legacy direct PROP_READY9 calls must use the broker-neutral package too.
if($PortfolioVariant -eq 'PROP_READY9'){
    $forward=@{};foreach($key in $PSBoundParameters.Keys){if($key -ne 'PortfolioVariant'){$forward[$key]=$PSBoundParameters[$key]}}
    & (Join-Path $PSScriptRoot '..\PropReady\Install-Portfolio.ps1') @forward
    exit $LASTEXITCODE
}
$PackageRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$StudyRoot=$PSScriptRoot
$Package=Join-Path $StudyRoot 'package'
$manifest=Get-Content -Raw -LiteralPath (Join-Path $StudyRoot 'PACKAGE.json') | ConvertFrom-Json
. (Join-Path $StudyRoot 'Profile-Selection.ps1')
$Unicode=New-Object System.Text.UnicodeEncoding($false,$true)

# Import only pure helper declarations. NEVER execute the ordinary portfolio installer:
# that path starts the separate Gold News V9 service and enables automatic trading.
$tokens=$null;$parseErrors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile(
    (Join-Path $PackageRoot '_Auto Deploy\Install-BMTradingPortfolio.ps1'),[ref]$tokens,[ref]$parseErrors)
if($parseErrors.Count){throw 'Shared installer parse failure'}
$helpers=@('Stop-WithMessage','Get-Mt5Candidates','Select-Mt5Candidate','Normalize-Symbol',
           'Find-BrokerSymbol','Read-SetInputs','New-ChartText','Test-ManagedProfile',
           'Set-IniValue','Close-TargetTerminal')
foreach($helper in $helpers){
    $def=@($ast.FindAll({param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst]},$true) |
           Where-Object Name -eq $helper)
    if($def.Count -ne 1){throw "Missing/ambiguous helper: $helper"}
    . ([scriptblock]::Create($def[0].Extent.Text))
}
function Get-EffectiveInputs([object]$Item){return $Item.EffectiveInputs}
function Get-FTMOPresetInputs([object]$Entry, [ValidateSet('ON','OFF')][string]$DIChoice='ON') {
    $inputs=Read-SetInputs (Join-Path $Package $Entry.settings)
    if($Entry.slug -eq 'nasdaq-5m-candle-momentum'){
        if(-not $inputs.Contains('InpRequireDIAgreement')){throw 'Nasdaq preset does not support DI selection.'}
        $inputs['InpRequireDIAgreement']=if($DIChoice -eq 'OFF'){'false'}else{'true'}
        Set-CalyxNasdaqVersion $inputs $NasdaqStopVersion
    }
    if($Entry.slug -eq 'usdjpy-london-open-momentum'){
        if(-not $inputs.Contains('InpRequireDIAgreement')){throw 'USDJPY does not support DI selection'}
        $inputs['InpRequireDIAgreement']=if($UsdJpyDIFilter -eq 'OFF'){'false'}else{'true'}
    }
    $inputs['FTMOAllocationMode']=if($RiskMode -eq 'FIXED_USD'){'0'}else{'1'}
    $inputs['FTMOAllocationValue']=$RiskValue.ToString('G17',[Globalization.CultureInfo]::InvariantCulture)
    return $inputs
}
function Get-CalyxFileHash([string]$Path) {
    $stream=[IO.File]::OpenRead($Path);$hash=[Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($hash.ComputeHash($stream))).Replace('-','').ToLowerInvariant() }
    finally { $hash.Dispose();$stream.Dispose() }
}
function Assert-Package {
    if((Get-CalyxFileHash (Join-Path $StudyRoot 'CalyxFTMOGuard.mqh')) -ine $manifest.guard_sha){
        throw 'Risk guard changed since compilation. Rebuild and verify the package first.'
    }
    if($manifest.news_enabled -or $manifest.risk_usd -ne 75 -or $manifest.entries.Count -ne 17){
        throw 'Unexpected portfolio policy'
    }
    if(@($manifest.entries | Where-Object slug -match 'news').Count){throw 'News must stay OFF'}
    foreach($file in $manifest.files.PSObject.Properties){
        $path=Join-Path $Package $file.Name
        if(-not(Test-Path -LiteralPath $path)){throw "Missing package file: $($file.Name)"}
        if((Get-CalyxFileHash $path) -ine $file.Value){throw "Changed package file: $($file.Name)"}
    }
    foreach($entry in $manifest.entries){
        $inputs=Read-SetInputs (Join-Path $Package $entry.settings)
        if($inputs['FTMOExpectedLogin'] -ne '0'){throw 'Distributed settings must be unarmed'}
        if($inputs['InpRiskPercent'] -ne '0.5'){throw 'Unexpected risk input'}
        if($inputs['InpAdaptivePortfolioControls'] -ne 'false'){throw 'Adaptive risk must be OFF'}
        if(-not(Test-Path -LiteralPath (Join-Path $Package $entry.expert))){throw 'Missing compiled EA'}
    }
}
if([double]::IsNaN($RiskValue) -or [double]::IsInfinity($RiskValue) -or $RiskValue -le 0 -or ($RiskMode -eq 'PERCENT' -and $RiskValue -gt 10)){throw 'Invalid risk selection'}
Write-Host "Requested risk: $RiskValue $RiskMode. FTMO hard maximum stays USD75 per trade (0.75% of 10k); the broker minimum lot is used when it risks <= USD150; aggregate/daily guards remain." -ForegroundColor Yellow
Assert-Package
$selectedEntries=@(Get-FTMOProfileEntries $manifest $PortfolioVariant)
$isPropReady=$PortfolioVariant -eq 'PROP_READY9'
$portfolioLabel=if($isPropReady){'Prop ready - Core 4 + five ORBs 0.5R'}else{'FTMO guarded - Current 14 + ORB 0.5R'}
Write-Host ("Selected portfolio: {0}; {1} EAs; phase {2}." -f $portfolioLabel,$selectedEntries.Count,$Phase) -ForegroundColor Cyan
foreach($entry in $selectedEntries){
    $inputs=Get-FTMOPresetInputs $entry $NasdaqDIFilter
    if($entry.slug -match '-orb-' -and $inputs['InpRewardRisk'] -ne '0.5'){throw 'All selected ORBs must retain their 0.5R target.'}
}
$NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion ([bool]$ValidateOnly)
if($PromptNasdaqDIFilter -and -not $PSBoundParameters.ContainsKey('NasdaqDIFilter') -and -not $ValidateOnly){
    $diChoice=(Read-Host 'Nasdaq 5M DI14 filter ON or OFF [ON]').Trim().ToUpperInvariant()
    if(-not $diChoice){$diChoice='ON'}
    if($diChoice -notin @('ON','OFF')){throw 'Nasdaq DI filter must be ON or OFF.'}
    $NasdaqDIFilter=$diChoice
}
$NasdaqStopVersion=Read-CalyxNasdaqVersion $NasdaqStopVersion ([bool]$ValidateOnly)
$WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat ([bool]$ValidateOnly)   # Calyx Weekend Flat (2026-11-11)
Write-Host ('Nasdaq 5M: '+(Get-CalyxNasdaqVersionText $NasdaqStopVersion))
Write-Host ("Nasdaq 5M DI14 filter: {0}; wider stop and ATR trailing unchanged." -f $NasdaqDIFilter)
Write-Host ("USDJPY London DI filter: {0}; ADX >=20 stays enabled." -f $UsdJpyDIFilter)
if($NasdaqDIFilter -eq 'OFF'){Write-Host 'DI OFF is a custom selection; published DI-ON results do not describe it.' -ForegroundColor Yellow}
if($UsdJpyDIFilter -eq 'OFF'){Write-Host 'USDJPY DI OFF is a custom selection; published DI-ON results do not describe it.' -ForegroundColor Yellow}
if($ValidateOnly){
    foreach($entry in $selectedEntries){$null=Get-FTMOPresetInputs $entry $NasdaqDIFilter}
    Write-Host ('PASS: {0} integrity-checked guarded EAs; all five ORBs at 0.5R; selected risk with fixed $75 maximum stop risk (minimum lot up to $150), no news. No account accessed.' -f $selectedEntries.Count);exit 0
}

$candidates=@(Get-Mt5Candidates | Where-Object {
    $_.Running -and $_.Path -notmatch '(?i)\\(_Backtests|Tester|temp)\\|Ava'
})
if($candidates.Count -eq 0){throw 'Open your FTMO terminal and log in first. Research and Ava terminals are excluded.'}
if($TargetTerminal -and -not @($candidates | Where-Object Path -eq $TargetTerminal).Count){
    throw 'Target must be an already running normal MT5 terminal.'
}
$selected=Select-Mt5Candidate $candidates
$terminalPath=[IO.Path]::GetFullPath($selected.Path)
$python=(Get-Command python.exe -ErrorAction Stop).Source
$probeText=(& $python (Join-Path $StudyRoot 'probe_ftmo.py') --terminal $terminalPath) -join "`n"
if($LASTEXITCODE -ne 0){throw 'Account preflight failed; nothing installed.'}
$probe=$probeText | ConvertFrom-Json
if(-not $probe.ok -or -not $probe.terminal.connected){throw 'Terminal is not connected.'}
if($probe.account.company -notmatch '(?i)FTMO' -or $probe.account.currency -ne 'USD'){
    throw 'This launcher only accepts an FTMO USD account.'
}
if([int]$probe.account.margin_mode -ne 2){throw 'Separate-EA portfolio requires hedging mode.'}
if(-not $probe.account.trade_allowed -or -not $probe.account.trade_expert){throw 'Account does not permit EA trading.'}
if($probe.terminal.trade_allowed){throw 'Turn Algo Trading OFF in the selected MT5 terminal, then run again.'}
if($probe.positions -ne 0 -or $probe.orders -ne 0){throw 'Account must be flat with no pending orders; nothing will be closed automatically.'}
if($probe.account.balance -lt 9200 -or $probe.account.balance -gt 15000){
    throw 'Balance outside this $10K profile range. Confirm account size separately.'
}
if($probe.account.leverage -gt 30){throw 'Account leverage does not match the intended Swing profile (up to 1:30).'}
$dataRoot=[IO.Path]::GetFullPath([string]$probe.terminal.data_path)
if(-not(Test-Path -LiteralPath (Join-Path $dataRoot 'MQL5'))){throw 'Invalid terminal data folder'}
$login=[string]$probe.account.login
$server=[string]$probe.account.server
if($server -match '[\r\n<>]'){throw 'Unsupported server name'}
$phaseNumber=@{Challenge=1;Verification=2;Funded=3}[$Phase]
$aliasMap=@{
    XAUUSD=@('XAUUSD','GOLD')
    USTEC=@('USTEC','US100','NAS100','NDX100','UT100','NASDAQ100')
    USDJPY=@('USDJPY')
}
$resolved=@{}
foreach($symbol in $aliasMap.Keys){
    $match=Find-BrokerSymbol $probe.symbols $aliasMap[$symbol]
    if(-not $match -or [int]$match.trade_mode -ne 4){throw "No fully tradeable cash symbol for $symbol"}
    if($match.volume_min -le 0 -or $match.volume_step -le 0){throw "Invalid volume rules: $($match.name)"}
    $resolved[$symbol]=$match.name
}
$profilePrefix=if($isPropReady){'Calyx-PropReady9-'}else{'Calyx-FTMO14-'}
$ProfileName=$profilePrefix+$login+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss')
$ExpertFolderName=$ProfileName
$portfolio=@()
foreach($entry in $selectedEntries){
    $inputs=Get-FTMOPresetInputs $entry $NasdaqDIFilter
    $inputs['FTMOExpectedLogin']=$login
    $inputs['FTMOExpectedServer']=$server
    $inputs['FTMOExpectedSymbol']=$resolved[$entry.symbol]
    $inputs['FTMOPhase']=[string]$phaseNumber
    if($inputs.Contains('InpExpectedLogin')){$inputs['InpExpectedLogin']=$login;$inputs['InpExpectedServer']=$server}
    $tf=[string]$entry.timeframe
    $minutes=if($tf.StartsWith('H')){60*[int]$tf.Substring(1)}elseif($tf.StartsWith('M')){[int]$tf.Substring(1)}else{throw 'Unsupported timeframe'}
    $portfolio+=[pscustomobject]@{
        Label=$entry.label;Expert=$entry.expert;Period=$minutes;BrokerSymbol=$resolved[$entry.symbol]
        ExpertFullPath=(Join-Path $Package $entry.expert);EffectiveInputs=$inputs
    }
}
Write-Host "FTMO $Phase / login $login / $server / $($probe.account.balance) USD"
Write-Host ('{0} EAs; ALL five ORBs at 0.5R; News Pulse and Gold News V9 OFF. $75 maximum stop risk per trade, rounded DOWN; minimum lot used when it risks <= $150.' -f $portfolio.Count)
Write-Host 'Limits: $337.50 open risk; $225 per symbol; $300 daily reserved loss; $9,200 equity buffer.'
Write-Host 'Seven entries/day maximum; no new entries after three net losing positions; 80% margin cap.'
Write-Host 'These are entry guards, not guaranteed protection from gaps, outages or FTMO rule breaches.'
Write-Host ("Nasdaq: DI14 {0} + ATR14 x6 initial stop + ATR6 trail from +1R, no TP; overnight/weekend holding." -f $NasdaqDIFilter)
Write-Host 'Historical screens are not future pass guarantees. Custom risk/DI choices do not inherit the screened results.'
$portfolio | Select-Object Label,BrokerSymbol,Period | Format-Table -AutoSize
if($PreflightOnly){Write-Host 'Preflight complete. Nothing installed or restarted.';exit 0}
Write-Host 'Use ONE terminal only for this account. Disable all other copies/VPS/manual trading.'
Write-Host 'Only select this profile for a USD $10,000 FTMO 2-Step Swing account; MT5 cannot prove the purchased product.'
$expected="FTMO SWING 10000 $login $Phase"
if((Read-Host "Type exactly: $expected") -cne $expected){throw 'Confirmation mismatch. Nothing installed.'}

# Confirm the account is still the one approved after the human prompt.
# A trade/account switch during that prompt must not evade the original flat-account checks.
$confirmationText=(& $python (Join-Path $StudyRoot 'probe_ftmo.py') --terminal $terminalPath) -join "`n"
if($LASTEXITCODE -ne 0){throw 'Final account check failed; nothing installed.'}
$confirmation=$confirmationText | ConvertFrom-Json
if(-not $confirmation.ok -or -not $confirmation.terminal.connected -or
   [string]$confirmation.account.login -cne $login -or [string]$confirmation.account.server -cne $server -or
   [string]$confirmation.terminal.data_path -ine [string]$probe.terminal.data_path -or
   $confirmation.terminal.trade_allowed -or $confirmation.positions -ne 0 -or $confirmation.orders -ne 0 -or
   -not $confirmation.account.trade_allowed -or -not $confirmation.account.trade_expert){
    throw 'Account or trading state changed during confirmation; nothing installed. Run the launcher again.'
}
# Clean close only; never force-kill a trading terminal.
Close-TargetTerminal $terminalPath
$mql=Join-Path $dataRoot 'MQL5'
$experts=Join-Path (Join-Path $mql 'Experts') $ExpertFolderName
$profilesRoot=Join-Path $mql 'Profiles\Charts'
$profile=Join-Path $profilesRoot $ProfileName
$sets=Join-Path (Join-Path $mql 'Profiles\Tester') $ProfileName
foreach($dest in @($experts,$profile,$sets)){
    if(Test-Path -LiteralPath $dest){throw "Refusing to overwrite existing directory: $dest"}
    [void](New-Item -ItemType Directory -Path $dest -Force)
}
for($i=0;$i -lt $portfolio.Count;$i++){
    $item=$portfolio[$i]
    Copy-Item -LiteralPath $item.ExpertFullPath -Destination (Join-Path $experts $item.Expert)
    $setText=(@($item.EffectiveInputs.Keys | ForEach-Object {"$_=$($item.EffectiveInputs[$_])"}) -join "`r`n")+"`r`n"
    [IO.File]::WriteAllText((Join-Path $sets ($item.Expert -replace '\.ex5$','.set')),$setText,[Text.UTF8Encoding]::new($false))
    $chart=New-ChartText $item $item.BrokerSymbol ([DateTime]::UtcNow.Ticks+$i) $i
    [IO.File]::WriteAllText((Join-Path $profile ('chart{0:D2}.chr' -f ($i+1))),$chart.TrimStart(),$Unicode)
}
$order=((1..$portfolio.Count | ForEach-Object {'chart{0:D2}.chr' -f $_}) -join "`r`n")+"`r`n"
[IO.File]::WriteAllText((Join-Path $profile 'order.wnd'),$order,$Unicode)
Test-ManagedProfile $profile $portfolio 'FTMO installed profile'
Add-CalyxWeekendFlatChart $WeekendFlat $profile $dataRoot ([string]$portfolio[0].BrokerSymbol) ''   # Calyx Weekend Flat (2026-11-11)
$commonIni=Join-Path $dataRoot 'config\common.ini'
if(-not(Test-Path -LiteralPath $commonIni)){throw 'Cannot locate common.ini. Files installed, but terminal NOT restarted.'}
Copy-Item -LiteralPath $commonIni -Destination ($commonIni+'.ftmo13-backup-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
# Deliberately do not arm trading from a BAT; user reviews active account and charts first.
Set-IniValue $commonIni 'Experts' 'Enabled' '0'
Set-IniValue $commonIni 'Experts' 'Account' '1'
Set-IniValue $commonIni 'Charts' 'ProfileLast' $ProfileName
[IO.File]::WriteAllText((Join-Path $profile 'DEPLOYMENT.txt'),
    "Portfolio: $portfolioLabel`r`nVariant: $PortfolioVariant`r`nEAs: $($portfolio.Count)`r`nAccount: $login`r`nServer: $server`r`nPhase: $Phase`r`nNews: OFF`r`nNasdaq DI14: $NasdaqDIFilter`r`nUSDJPY DI: $UsdJpyDIFilter`r`nRequested risk: $RiskMode $RiskValue`r`nRisk: max USD 50 stop risk; costs/gaps extra.`r`n",[Text.UTF8Encoding]::new($false))
Start-Process -FilePath $terminalPath -ArgumentList ('/profile:"'+$ProfileName+'"') -WindowStyle Hidden
Write-Host "Installed profile $ProfileName. Algo Trading remains OFF."
Write-Host ('Review all {0} charts and account details. Enable Algo Trading yourself only when satisfied.' -f $portfolio.Count)
Write-Host 'New phase/account requires running this launcher again. No automatic phase/account switching.'
