"""2026-12-29 owner: "make sure the guard works as we agreed before, show its rules for each phase". The FTMO 1-Step rule / guard lines of the firm installers were computed from
today's balance ($initial) and still said 4.5% (agreed 4.9%) and did not mention the US100 2% symbol cap. The guard itself already uses the account size (FTMOInitialBalance),
the highest end-of-day balance seed, 4.9%, US100 2% and shrink-to-fit. This rewrites only the two screen lines (text) with the real numbers, per phase."""
OLD_A = '''if($Firm -eq 'FTMO_1S'){Write-Host "FTMO 1-Step rules: target $($initial*1.10) (+10%); daily loss $($initial*0.03) (3%) from each midnight balance; max loss 10% below the highest end-of-day balance (floor starts at $($initial*0.90) and only rises); best day <= 50% of total profit."'''
NEW_A = ('''if($Firm -eq 'FTMO_1S'){$fs=[double]$firmState.Size;if($fs -le 0){$fs=$initial};$fh=[Math]::Max([double]$firmState.HighWater,$fs);$bal=[double]$probe.account.balance;$fl=$fh-0.10*$fs
Write-Host ''
Write-Host ("FTMO 1-STEP RULES - {0} (account size {1:N2}; highest end-of-day balance {2:N2}; balance now {3:N2})" -f $Phase.ToUpperInvariant(),$fs,$fh,$bal) -ForegroundColor Cyan
Write-Host ("  daily loss limit {0:N2} (3% of the size) from each 00:00 Prague balance | max loss: floor {1:N2} (10% below the highest end-of-day balance; it only rises) | best day <= 50% of total profit" -f ($fs*0.03),$fl)
if($Phase -eq 'Challenge'){Write-Host ("  target {0:N2} (+10%) | weekend holding and news trading ALLOWED by FTMO in the challenge" -f ($fs*1.10))}else{Write-Host '  funded: no target | positions must be closed before breaks > 2 h | no trades 2 min before / after high-impact news'}''')
OLD_B = '''Write-Host "Guard: total open risk <= 2.5% of the current balance if every stop loss is hit ($([math]::Round([double]$probe.account.balance*0.025,2)) now); per symbol $(Get-CalyxCapText $SymbolRiskCap ($initial*$capPercent/100)); new entries stop $($initial*0.02) above the trailing floor (starts at $($initial*0.92)) and at a $($initial*0.025) daily loss (2.5%); no new entries after a $($initial*0.045) (4.5%) day; Challenge stops at +10% once the best-day rule holds."}'''
NEW_B = ('''Write-Host ("GUARD RULES - {0} (agreed 2026-12-24; risk amounts follow the CURRENT balance)" -f $Phase.ToUpperInvariant()) -ForegroundColor Cyan
Write-Host ("  risk per trade {0}% of the balance (now {1:N2}) | total open risk <= 2.5% if every stop is hit (now {2:N2}), pending stops included, Gold Breakout buy + sell pair counted once" -f $capPercent,($bal*$capPercent/100),($bal*0.025))
if($SymbolRiskCap -eq 'NONE'){Write-Host '  per symbol: no cap (total cap only)'}else{Write-Host ("  per symbol: US100 2% (now {0:N2}) | gold, USDJPY, BTC 1.5% each (now {1:N2}) | an entry that does not fit opens SMALLER (shrink-to-fit; skipped below the minimum lot or 0.1%)" -f ($bal*0.02),($bal*0.015))}
Write-Host ("  new entries stop: at a {0:N2} loss today (2.5% of the size; FTMO limit 3%) | {1} | after a +{2:N2} day (4.9%, best-day rule) | max 7 entries / 3 losing trades a day" -f ($fs*0.025),$(if($FloorStop -eq 'OFF'){'floor buffer OFF: entries continue down to the FTMO floor (agreed 2026-12-04, as simulated)'}else{'below {0:N2} (2% above the FTMO floor)' -f ($fl+0.02*$fs)}),($fs*0.049))
if($Phase -eq 'Challenge'){Write-Host '  challenge: new entries stop at the +10% target once the best-day rule holds | news guard OFF | weekend / holiday flat ON (holding passed less in the tests)'}else{Write-Host '  funded: no target stop | reward withdrawals re-base the floor (same login) | news guard: no entries 2 min before / after high-impact news | weekend / holiday flat ON'}
Write-Host '  the guard only blocks / shrinks NEW entries; it never closes trades (weekend flat and news helpers close their own way). A gap can still break FTMO limits.' -ForegroundColor Yellow}''')


def apply(s):
    s = s.replace('\r\n', '\n')
    if 'FTMO 1-STEP RULES - ' in s:
        if OLD_FLOOR in s: s = s.replace(OLD_FLOOR, NEW_FLOOR)
        return s.replace('\n', '\r\n')
    assert s.count(OLD_A) == 1 and s.count(OLD_B) == 1, (s.count(OLD_A), s.count(OLD_B))
    return s.replace(OLD_A, NEW_A).replace(OLD_B, NEW_B).replace('\n', '\r\n')

OLD_FLOOR = 'Write-Host ("  new entries stop: at a {0:N2} loss today (2.5% of the size; FTMO limit 3%) | below {1:N2} (2% above the FTMO floor) | after a +{2:N2} day (4.9%, best-day rule) | max 7 entries / 3 losing trades a day" -f ($fs*0.025),($fl+0.02*$fs),($fs*0.049))'
NEW_FLOOR = 'Write-Host ("  new entries stop: at a {0:N2} loss today (2.5% of the size; FTMO limit 3%) | {1} | after a +{2:N2} day (4.9%, best-day rule) | max 7 entries / 3 losing trades a day" -f ($fs*0.025),$(if($FloorStop -eq \'OFF\'){\'floor buffer OFF: entries continue down to the FTMO floor (agreed 2026-12-04, as simulated)\'}else{\'below {0:N2} (2% above the FTMO floor)\' -f ($fl+0.02*$fs)}),($fs*0.049))'
