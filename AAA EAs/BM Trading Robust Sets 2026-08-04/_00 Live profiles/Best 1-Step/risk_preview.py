"""2026-12-09 owner: "show the users that he can select which risk to use and show the approx value when applying each EA on the bats".
Installer text only (no EA / SET change). guarded(): per-EA approximate risk table in the FTMO 1-Step installer.
noguard(): no-guard installer ASKS the risk % of the current balance (Enter = 0.5, tested) and lists the approximate risk per EA."""


def _sub(text, old, new):
    assert text.count(old) == 1, ('pattern not unique / missing', old[:90]); return text.replace(old, new)


def _nl(fn):
    def wrap(text):
        crlf = '\r\n' in text; t = fn(text.replace('\r\n', '\n')); return t.replace('\n', '\r\n') if crlf else t
    return wrap


@_nl
def guarded(t):
    t = _sub(t, "    $portfolio+=[pscustomobject]@{Label=$entry.label;",
             "    $portfolio+=[pscustomobject]@{Label=$entry.label;Factor=$(if([string]$entry.slug -eq 'nasdaq-5m-candle-momentum'){[double]$NasdaqRiskFactor}else{1.0});")
    t = _sub(t, "$portfolio | Select-Object Label,BrokerSymbol,Period | Format-Table -AutoSize\n",
             "$perEntry=$initial*$capPercent/100   # 2026-12-09 owner: show the approximate risk of every EA before applying\n"
             "Write-Host ''\n"
             "Write-Host (\"RISK PER TRADE (approx. loss if the stop loss is hit) = {0}% of the CURRENT balance (now about {1:N2} {2}; grows / shrinks with the balance)\" -f $capPercent,$initial,$currency) -ForegroundColor Cyan\n"
             "$portfolio | ForEach-Object { [pscustomobject]@{EA=$_.Label;Symbol=$_.BrokerSymbol;Minutes=$_.Period;'Approx risk / trade'=('{0:N2} {1}' -f ($perEntry*[double]$_.Factor),$currency)} } | Format-Table -AutoSize\n"
             "if(-not $ValidateOnly){try{& $python (Join-Path $PSScriptRoot '..\\..\\Calyx Weekend Flat\\clock_check.py') --terminal $terminalPath | Out-Host}catch{Write-Host 'Clock check unavailable.' -ForegroundColor Yellow}}   # 2026-12-31 owner: New York time from the broker after the risk\n"
             "$mlText=if($MinLot -eq 'OFF'){'skipped'}else{'traded only if it risks at most {0:N2} {1} ({2} x), else skipped' -f ($perEntry*[double]$MinLot),$currency,$MinLot}\n"
             "Write-Host (\"Lots round DOWN. If even the broker minimum lot risks more: {0}. Gold Breakout always places its order (selected risk, else the minimum lot). Total open risk if every stop is hit: at most {1:N2} {2} (2.5%).\" -f $mlText,($initial*0.025),$currency) -ForegroundColor Yellow\n"
             "Write-Host 'To use another risk: do NOT type the confirmation below (close this window) and run the BAT again; it asks the risk first.' -ForegroundColor Yellow\n")
    return t


@_nl
def noguard(t):
    t = _sub(t, "    if ($RiskValue -eq 0) { $script:RiskValue=0.5 }   # owner 2026-12-08: 0.5% per trade on every EA\n",
             "    if ($RiskValue -eq 0) {   # owner 2026-12-09: the user chooses the risk (Enter = 0.5%, the tested value)\n"
             "        Write-Host ''\n"
             "        Write-Host 'RISK PER TRADE - % of the CURRENT balance, the same for every EA (the lots follow the balance on every new trade):' -ForegroundColor Cyan\n"
             "        Write-Host '  0.25 = low    0.5 = recommended (tested)    1 = high    any value above 0 and up to 10'\n"
             "        $a=(Read-Host 'Risk % per trade [0.5]').Trim().Replace(',','.')\n"
             "        $v=0.0; if (-not $a) { $v=0.5 } elseif (-not [double]::TryParse($a,[Globalization.NumberStyles]::Float,[Globalization.CultureInfo]::InvariantCulture,[ref]$v)) { throw 'Type a number, e.g. 0.5' }\n"
             "        $script:RiskValue=$v\n"
             "    }\n")
    t = _sub(t, "    foreach ($item in $portfolio) { Write-Host (\"  {0}: {1}, {2} minutes\" -f $item.Label,$item.BrokerSymbol,$item.Period) }\n",
             "    $bal=[double]$probe.account.balance   # 2026-12-09 owner: approximate risk of every EA before applying\n"
             "    Write-Host ''\n"
             "    Write-Host (\"RISK PER TRADE (approx. loss if the stop loss is hit) = {0} {1} of the current balance {2:N2} {3}:\" -f $RiskValue,$(if ($RiskMode -eq 'PERCENT') {'%'} else {'USD'}),$bal,$probe.account.currency) -ForegroundColor Cyan\n"
             "    foreach ($item in $portfolio) { $f=if ($item.Key -eq 'nasdaq-5m-candle-momentum') { [double]$NasdaqRiskFactor } else { 1.0 }; $amt=if ($RiskMode -eq 'PERCENT') { $bal*$RiskValue/100*$f } else { $RiskValue*$f }\n"
             "        Write-Host (\"  {0,-40} {1,-10} {2,4} min   approx {3,12:N2} {4}\" -f $item.Label,$item.BrokerSymbol,$item.Period,$amt,$probe.account.currency) }\n"
             "    Write-Host 'Lots round UP to the broker step and the broker minimum lot is always traded, so a trade can risk a little more (native test at 0.5% on 104k: 490-616 USD).' -ForegroundColor Yellow\n"
             "    Write-Host 'NO GUARD: every open trade adds its own risk; nothing caps the total. Answer N below and run the BAT again to choose another risk.' -ForegroundColor Yellow\n")
    return t
