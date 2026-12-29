"""2026-12-29 owner: "why 3 losers? ... simulate if we remove it" -> HARDSTOP.json (Profiles Swap NightFollow 2026-12-29): without the 7 entries / 3 losers a day limit Steady 12 passes
95.0 vs 94.2% (0% lost both), 3 y median $182.4k vs $175.8k; owner: "do it and push". Firm installers get -DailyLimits ON|OFF ('' = ON = old behaviour); OFF writes the guard inputs
FirmMaxEntriesPerDay=0 / FirmMaxLossesPerDay=0 (the guard already treats 0 as off). Everything else unchanged (2.5% open-risk / daily reserve check stays)."""
P_OLD = "    [ValidateSet('','ON','OFF')][string]$FloorStop='',\n"
P_NEW = P_OLD + "    [ValidateSet('','ON','OFF')][string]$DailyLimits='',\n"
I_OLD = "    foreach($fpi in (Get-FirmPhasePreset).inputs.PSObject.Properties){$inputs[$fpi.Name]=[string]$fpi.Value}"
I_NEW = I_OLD + "\n    if($DailyLimits -eq 'OFF'){$inputs['FirmMaxEntriesPerDay']='0';$inputs['FirmMaxLossesPerDay']='0'}   # 2026-12-29 owner: no 7 entries / 3 losers a day limit"
T_OLD = " | max 7 entries / 3 losing trades a day\" -f "
T_NEW = " | {3}\" -f "
T_OLD2 = "($fs*0.049))"
T_NEW2 = "($fs*0.049),$(if($DailyLimits -eq 'OFF'){'no daily entry / loser count limit'}else{'max 7 entries / 3 losing trades a day'}))"
S_OLD = "Write-Host 'Seven entries / three losing positions maximum per Prague day; 80% protected-equity margin cap.'"
S_NEW = "if($DailyLimits -eq 'OFF'){Write-Host 'No daily entry / loser count limit; 80% protected-equity margin cap.'}else{Write-Host 'Seven entries / three losing positions maximum per Prague day; 80% protected-equity margin cap.'}"


def apply(s):
    s = s.replace('\r\n', '\n')
    if '$DailyLimits' in s: return s.replace('\n', '\r\n')
    for a in (P_OLD, I_OLD, S_OLD): assert s.count(a) == 1, a[:50]
    s = s.replace(P_OLD, P_NEW).replace(I_OLD, I_NEW).replace(S_OLD, S_NEW)
    i = s.find(T_OLD)
    if i >= 0:
        j = s.find(T_OLD2, i); assert j > i; s = s[:i] + T_NEW + s[i + len(T_OLD):j] + T_NEW2 + s[j + len(T_OLD2):]
    return s.replace('\n', '\r\n')
