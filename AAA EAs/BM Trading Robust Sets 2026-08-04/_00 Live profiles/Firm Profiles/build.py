"""Firm profiles (owner 2026-12-24: "build all profiles" -> option 3: Current 12, A, B, C on EVERY firm, guarded + no guard,
folders "AAA EAs/New Profiles/<profile>/<firm>/").

One guarded package per profile = the Best 1-Step guarded build (Best 1-Step/build.py, all its patches) + firm_rules.py (new guard inputs, defaults = the
installed FTMO 1-Step guard) under its own state key, written to "_00 Live profiles/Firm <profile>/1-Step" (same folder depth as Best 1-Step/1-Step, so the
installer's relative paths stay valid). Its installer gets -Firm <key> and -Step 1/2 and reads FIRM_PRESETS.json: firm limits (official pages 2026-12-24,
Three Profiles 2026-12-24/firm_guards/RULES_CHECK_2026-12-24.md) + the guard picks of the firm guard search (SEARCH-<profile>.json) per phase.
FTMO 1-Step = the installed guard settings (the guarded.py simulation used them).

python build.py CUR            build the Current 12 guarded firm package + presets + New Profiles folders
python build.py presets CUR    presets + folders only (no recompile)
Offline: MetaEditor compile only, no MT5 terminal.
"""
import importlib.util, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; LIVE = HERE.parent; ROOT = LIVE.parent; AAA = ROOT.parent
NEWP = AAA / 'New Profiles'; STUDY = ROOT / 'Three Profiles 2026-12-24'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


FR = load('firm_rules', HERE / 'firm_rules.py')
PROFILES = {'CUR': dict(name='Current 12', folder='Firm Current 12', tag='C12', token='Current12', script='Install-Current12-Firms.ps1', ng=LIVE / 'Packages/Best1Step', word='eleven', n=11),   # 2026-12-29: 11 EAs (RSI VWAP + Selective out, NightFollow B in); name kept
            'PA': dict(name='Profile A', folder='Firm Profile A', tag='PAF', token='ProfileA', script='Install-ProfileA-Firms.ps1', ng=LIVE / 'Packages/ProfileA', word='eleven', n=11),
            'PB': dict(name='Profile B', folder='Firm Profile B', tag='PBF', token='ProfileB', script='Install-ProfileB-Firms.ps1', ng=LIVE / 'Packages/ProfileB', word='seven', n=7),
            'AGG': dict(name='Aggressive Top EAs', folder='Firm Aggressive', tag='AGF', token='Aggressive', script='Install-Aggressive-Firms.ps1', ng=LIVE / 'Packages/Aggressive', word='twelve', n=12),
            'STD': dict(name='Steady 12', folder='Firm Steady 12', tag='STF', token='Steady12', script='Install-Steady12-Firms.ps1', ng=LIVE / 'Packages/Steady12', word='fourteen', n=14),   # 2026-12-29: old Steady + Nasdaq 5M (14 charts); name kept
            'PLS': dict(name='Best Plus 16', folder='Firm Best Plus 16', tag='P16', token='BestPlus16', script='Install-BestPlus16-Firms.ps1', ng=LIVE / 'Packages/BestPlus16', word='eighteen', n=18)}   # profile_plus16.py (was Best Plus 14 = profile_plus14.py) (2026-12-26, FTMO + Exness no guard)   # profile_steady.py (2026-12-25, FTMO only)   # profile_agg.py (2026-12-24, FTMO only)   # profile_b.py   # profile_a.py
# firm limits (p values of the simulations) + install defaults per phase
FIRMS = {
    'FTMO_1S': dict(name='FTMO 1-Step', steps=1, targets=[10.0], ml=10.0, dl=3.0, static=False, eq=False, server=False, mind=0, minp=0, news={'ch': 'OFF', 'fu': '2'}),
    'FTMO_2S': dict(name='FTMO 2-Step', steps=2, targets=[10.0, 5.0], ml=10.0, dl=5.0, static=True, eq=False, server=False, mind=4, minp=0, news={'ch': 'OFF', 'fu': '2'}),
    'FP_STD': dict(name='FundingPips 2-Step Standard', steps=2, targets=[8.0, 5.0], ml=10.0, dl=5.0, static=True, eq=True, server=True, mind=3, minp=0, news={'ch': 'OFF', 'fu': '5'}),
    'FP_PRO': dict(name='FundingPips 2-Step Pro', steps=2, targets=[6.0, 6.0], ml=6.0, dl=3.0, static=True, eq=True, server=True, mind=0, minp=0, news={'ch': 'OFF', 'fu': '5'}),
    'T5_HS': dict(name='The5ers High Stakes', steps=2, targets=[10.0, 5.0], ml=8.0, dl=4.0, static=True, eq=True, server=True, mind=0, minp=3, news={'ch': '2', 'fu': '2'}),
    'FN_2S25': dict(name='FundedNext Stellar 2-Step 25K', steps=2, targets=[8.0, 5.0], ml=10.0, dl=5.0, static=True, eq=False, server=True, mind=5, minp=0, news={'ch': 'OFF', 'fu': 'OFF'}),
}
FOLDER = {'FTMO_1S': 'FTMO 1-Step', 'FTMO_2S': 'FTMO 2-Step', 'FP_STD': 'FundingPips Standard', 'FP_PRO': 'FundingPips Pro', 'T5_HS': 'The5ers High Stakes', 'FN_2S25': 'FundedNext 25K'}
NOTES = {
    'FTMO_1S': 'FTMO 1-Step: 10% target, 3% daily, 10% max loss trailing the highest end-of-day balance, best day <= 50%. Funded: news +-2 min and no holding through breaks > 2 h (weekend flat ON).',
    'FTMO_2S': 'FTMO 2-Step: 10% / 5% targets, 4 trading days per phase, 5% daily from the Prague-midnight balance, 10% static max loss. Funded: news +-2 min, no holding through breaks > 2 h.',
    'FP_STD': 'FundingPips Standard: 8% / 5%, 3 trading days, 5% daily from the higher of day-start balance / equity, 10% static. Master: trades are AUTO-CLOSED daily unless the Swing add-on is bought; news +-5 min. VPS NOT permitted (FundingPips email 2026-12-24): run the EAs on your own PC. Swing add-on = +10% of the price, $10 / lot on FX and metals, leverage 1:5 on metals and indices (not in the simulation).',
    'FP_PRO': 'FundingPips Pro: 6% / 6%, 3% daily (higher of balance / equity), 6% static. Master: Swing add-on needed to hold overnight (+10% of the price, $10 / lot FX and metals, leverage 1:5); news +-5 min. VPS NOT permitted (email 2026-12-24): own PC only.',
    'T5_HS': 'The5ers High Stakes $100k: 10% / 5%, 3 profitable days (>= 0.5%), 4% daily (higher of balance / equity, server time), 8% max loss (static assumed, asked). News +-2 min in every phase. Funded payout cap $4,000 shown on their page (asked).',
    'FN_2S25': 'FundedNext Stellar 2-Step $25k: 8% / 5%, 5 trading days, 5% daily, 10% static. EAs only below $50k with the paid EA add-on; one account per strategy (no identical trades across FundedNext accounts).',
}


def rules_inputs(p, firm, phase):
    """sim guard rule vector p (r, Ld, Dr, Oc, B, Hc, Hf, Tg, ...) -> guard inputs (strings)."""
    Ld, Dr, Oc, B, Hc, Hf, Tg = p[1:8]; f = FIRMS[firm]
    assert Hf == 0, 'hard floor stop not built (never picked)'
    v = dict(FTMO1MaxLossPercent=f['ml'], FTMO1DailyLossPercent=f['dl'], FirmFloorStatic=f['static'], FirmDailyEquityBasis=f['eq'], FirmServerDay=f['server'],
             FirmBestDayRule=False, FTMO1BestDayCapPercent=0.0, FirmMinTradingDays=f['mind'], FirmMinProfitableDays=f['minp'], FirmProfitableDayPercent=0.5,
             FTMO1DailyReservePercent=round(Dr * 100, 4), FirmDayLatchPercent=round(Ld * 100, 4), FirmHardDayClosePercent=round(Hc * 100, 4),
             FirmCloseAtTarget=bool(Tg > 0 and phase != 'fu'), FTMOOpenRiskPercent=round(Oc * 100, 4), FTMO1FloorStop=bool(B > 0), FTMO1FloorBufferPercent=round(B * 100, 4) if B > 0 else 2.0,
             FTMOSymbolRiskMultiple=0.0, FirmMaxEntriesPerDay=0, FirmMaxLossesPerDay=0,
             FTMOShrinkToFit=firm.startswith('FTMO'))   # 2026-12-24 owner: shrink-to-fit on FTMO accounts; other firms keep their searched (refuse) rules
    if Oc == 0: v['FTMOTotalRiskMultiple'] = 0.0
    return {k: (('true' if x else 'false') if isinstance(x, bool) else str(x)) for k, x in v.items()}


def presets(prof):
    S = json.loads((STUDY / 'firm_guards' / f"SEARCH-{'CUR' if prof in ('AGG', 'STD', 'PLS') else prof}.json").read_text(encoding='utf-8')); out = {}   # AGG: no firm search of its own -> Current 12 picks (disclosed)
    for firm, f in FIRMS.items():
        if prof in ('AGG', 'STD', 'PLS') and not firm.startswith('FTMO'): continue   # owner: FTMO 1-Step / 2-Step only for now
        if firm == 'FTMO_1S':   # the installed FTMO 1-Step guard settings (guarded.py / the Best 1-Step simulations)
            phase = lambda n: dict(target=10.0, inputs={}, news=f['news'][n], rules='installed FTMO 1-Step guard (2.5% open risk, 2.5% daily reserve, best-day cap 4.9%, symbol cap 1.5% (USTEC 2%), shrink-to-fit, 7 entries / 3 losses a day)')  # noqa: E731
            out[firm] = dict(name=f['name'], steps=1, note=NOTES[firm], phase1=phase('ch'), funded=phase('fu')); continue
        ch = S[firm]['challenge_pick']; fu = S[firm]['funded_pick']; e = dict(name=f['name'], steps=f['steps'], note=NOTES[firm])
        for i, t in enumerate(f['targets']):
            inp = rules_inputs(ch['p'], firm, 'ch'); inp['FTMO1TargetPercent'] = str(t)
            e[f'phase{i + 1}'] = dict(target=t, inputs=inp, news=f['news']['ch'], rules=describe(ch['p']), sim=dict(pass_180=ch['pass_180'], lost=ch['lost'], median_days=ch['median_days']))
        inp = rules_inputs(fu['p'], firm, 'fu'); inp['FTMO1TargetPercent'] = '10.0'
        e['funded'] = dict(target=None, inputs=inp, news=f['news']['fu'], rules=describe(fu['p']), sim=dict(median_3y=fu['median_3y'], lost_36m=fu['lost_36m']))
        if prof in ('CUR', 'AGG', 'STD', 'PLS') and firm == 'FTMO_2S':   # 2026-12-24 bug survey fix: funded = the dedicated FTMO 2-Step study pick (Best 1-Step FTMO 2-Step 2026-12-23 FINAL.json 'FU guard 0.4 (3y pick)')
            p4 = [0.004, 0.0, 0.03, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]; inp = rules_inputs(p4, firm, 'fu'); inp['FTMO1TargetPercent'] = '10.0'
            e['funded'] = dict(target=None, inputs=inp, news=f['news']['fu'], risk=0.4, rules=describe(p4) + ' (FTMO 2-Step study pick; risk 0.4% default)', sim=dict(median_3y=126800, lost_36m=44.8, source='Best 1-Step FTMO 2-Step 2026-12-23 FINAL.json'))
        if prof == 'PLS' and firm == 'FTMO_2S':   # 2026-12-30 owner: Best Plus 16 on FTMO 2-Step = own search (Best Plus 16 Out Of Sample 2026-12-30/ftmo2step.py, FTMO2S_25.json)
            pc = [0.0025, 0, 0, 0, 0, 0, 0, 1, 0.0]; pf = [0.0025, 0, 0, 0, 0, 0, 0, 0, 0.0]
            for i, t in enumerate(f['targets']):
                inp = rules_inputs(pc, firm, 'ch'); inp['FTMO1TargetPercent'] = str(t); inp['FTMOSymbolRiskMultiple'] = '3.0'
                e[f'phase{i + 1}'] = dict(target=t, inputs=inp, news=f['news']['ch'], risk=0.25, rules='risk 0.25%, close all at the target, per symbol 3x the risk (US100 2%), firm limits (Best Plus 16 2-Step search pick)',
                                          sim=dict(pass_180=95.0, lost=0.0, median_days=57, source='FTMO2S_25.json IN all 2022-25, $25k'))
            inp = rules_inputs(pf, firm, 'fu'); inp['FTMO1TargetPercent'] = '10.0'; inp['FTMOSymbolRiskMultiple'] = '3.0'
            e['funded'] = dict(target=None, inputs=inp, news=f['news']['fu'], risk=0.25, rules='risk 0.25%, per symbol 3x the risk (US100 2%), firm limits only (Best Plus 16 2-Step search pick)',
                               sim=dict(paid_12m_median_25k=16971, lost_12m=5.3, source='FTMO2S_25.json IN all 2022-25, $25k'))
        out[firm] = e
    return out


def describe(p):
    Ld, Dr, Oc, B, Hc, Hf, Tg = p[1:8]; parts = []
    if Oc: parts.append(f'open risk <= {Oc * 100:g}%')
    if Dr: parts.append(f'daily reserve {Dr * 100:g}%')
    if Ld: parts.append(f'day latch at -{Ld * 100:g}%')
    if Hc: parts.append(f'close all at -{Hc * 100:g}% today')
    if B: parts.append(f'floor buffer {B * 100:g}%')
    if Tg: parts.append('close all at target')
    return ', '.join(parts) or 'firm limits only (no extra guard rule)'


FIRM_PS = r'''
# <<< Firm presets (Firm Profiles/build.py 2026-12-24) <<<
$FirmPresets=Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'FIRM_PRESETS.json') | ConvertFrom-Json
$fp0=$FirmPresets.$Firm
if(-not $fp0){throw "Unknown firm '$Firm'. Valid: $((@($FirmPresets.PSObject.Properties.Name)) -join ', ')"}
Write-Host ''
Write-Host ('FIRM: '+$fp0.name) -ForegroundColor Cyan
Write-Host $fp0.note -ForegroundColor Yellow
function Get-FirmPhasePreset{ if($Phase -eq 'Funded'){return $fp0.funded}; if($Step -eq '2'){return $fp0.phase2}; return $fp0.phase1 }
# >>> Firm presets >>>
'''

PHASE_OLD = """    if(-not $PSBoundParameters.ContainsKey('Phase')){
        $answer=(Read-Host 'Phase: 1 = 1-Step Challenge (stops at +10% once the best-day rule is met), 2 = Funded / continuous (no target) [1]').Trim()
        if(-not $answer){$answer='1'}
        $Phase=@{'1'='Challenge';'2'='Funded'}[$answer]
        if(-not $Phase){throw 'Phase must be 1 or 2.'}
    }"""
PHASE_NEW = """    if(-not $PSBoundParameters.ContainsKey('Phase')){
        if([int]$fp0.steps -eq 2){
            $answer=(Read-Host ("Phase: 1 = Challenge phase 1 (target {0}%), 2 = Challenge phase 2 (target {1}%), 3 = Funded (no target) [1]" -f $fp0.phase1.target,$fp0.phase2.target)).Trim()
            if(-not $answer){$answer='1'}
            if($answer -eq '1'){$Phase='Challenge';$Step='1'}elseif($answer -eq '2'){$Phase='Challenge';$Step='2'}elseif($answer -eq '3'){$Phase='Funded'}else{throw 'Phase must be 1, 2 or 3.'}
        } else {
            $answer=(Read-Host ("Phase: 1 = Challenge (target {0}%), 2 = Funded (no target) [1]" -f $fp0.phase1.target)).Trim()
            if(-not $answer){$answer='1'}
            $Phase=@{'1'='Challenge';'2'='Funded'}[$answer]
            if(-not $Phase){throw 'Phase must be 1 or 2.'}
        }
    }
    $pp=Get-FirmPhasePreset;Write-Host ('Guard rules for this phase: '+$pp.rules) -ForegroundColor Cyan"""


def firm_installer(s, prof):
    P = PROFILES[prof]; s = s.replace('\r\n', '\n')
    s = FR.sub1(s, "    [ValidateSet('Challenge','Funded')][string]$Phase='Challenge',", "    [ValidateSet('Challenge','Funded')][string]$Phase='Challenge',\n    [string]$Firm='FTMO_2S',\n    [ValidateSet('','1','2')][string]$Step='',")
    s = FR.sub1(s, "Assert-BestPropPackage\n", "Assert-BestPropPackage\n" + FIRM_PS)
    s = FR.sub1(s, PHASE_OLD, PHASE_NEW)
    s, nh = re.subn(r"(?m)^    Write-Host 'BEST 1-STEP, FTMO 1-STEP - \w+ guarded EAs; FTMO 1-Step rules:.*$", "    Write-Host ('" + P['name'].upper() + " - " + P['word'] + " guarded EAs on '+$fp0.name) -ForegroundColor Cyan", s, count=1); assert nh == 1
    s = FR.sub1(s, "$prompt=if($RiskMode -eq 'PERCENT'){'Risk per trade, % of current equity: 0.5 / 0.75 (default) / 1.0 (max 2) [0.75]'}", "$prompt=if($RiskMode -eq 'PERCENT'){'Risk per trade, % of the current balance: 0.5 (default, as simulated) / 0.75 / 1.0 (max 2) [0.5]'}")
    s = FR.sub1(s, "elseif($RiskMode -eq 'PERCENT'){0.75}else{500.0}", "elseif($RiskMode -eq 'PERCENT'){$(if((Get-FirmPhasePreset).PSObject.Properties.Name -contains 'risk'){[double](Get-FirmPhasePreset).risk}else{0.5})}else{500.0}")   # per-phase default risk (FTMO 2-Step funded 0.4)
    s = FR.sub1(s, "0.5 (default, as simulated) / 0.75 / 1.0 (max 2) [0.5]'}", "0.5 (default, as simulated) / 0.75 / 1.0 (max 2) ['+$(if((Get-FirmPhasePreset).PSObject.Properties.Name -contains 'risk'){[string](Get-FirmPhasePreset).risk}else{'0.5'})+']'}")
    s, nb = re.subn(r'(?m)^Write-Host "FTMO 1-Step rules: target ', 'if($Firm -eq \'FTMO_1S\'){Write-Host "FTMO 1-Step rules: target ', s, count=1); assert nb == 1   # 2026-12-24 bug survey: banner per firm
    s, nb = re.subn(r'(?m)^(Write-Host "Guard: total open risk.*)$', lambda m: m.group(1) + "}else{Write-Host ($fp0.name+': '+$fp0.note);Write-Host ('Guard rules for this phase: '+(Get-FirmPhasePreset).rules)}", s, count=1); assert nb == 1
    s = FR.sub1(s, "$NewsGuard=Read-CalyxNewsGuard $NewsGuard ([bool]$ValidateOnly) $(if($Phase -eq 'Funded'){'2'}else{'OFF'})",
                "$NewsGuard=Read-CalyxNewsGuard $NewsGuard ([bool]$ValidateOnly) ([string](Get-FirmPhasePreset).news)")
    s = FR.sub1(s, "$WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat ([bool]$ValidateOnly)", "if(-not $WeekendFlat){$WeekendFlat='ON'}   # every firm simulation used the weekend / holiday flat stream\n$WeekendFlat=Read-CalyxWeekendFlat $WeekendFlat ([bool]$ValidateOnly)")
    s = FR.sub1(s, "$FloorStop=Read-CalyxFloorStop $FloorStop ([bool]$ValidateOnly)", "if(-not $FloorStop -and $Firm -ne 'FTMO_1S'){$FloorStop=if(((Get-FirmPhasePreset).inputs.PSObject.Properties.Name -contains 'FTMO1FloorStop') -and (Get-FirmPhasePreset).inputs.FTMO1FloorStop -eq 'true'){'ON'}else{'OFF'}}\n$FloorStop=Read-CalyxFloorStop $FloorStop ([bool]$ValidateOnly)")
    s = FR.sub1(s, "$SymbolRiskCap=Read-CalyxSymbolRiskCap $SymbolRiskCap ([bool]$ValidateOnly)", "if(-not $SymbolRiskCap -and $Firm -ne 'FTMO_1S'){$SymbolRiskCap='NONE'}   # firm simulations: no symbol cap\n$SymbolRiskCap=Read-CalyxSymbolRiskCap $SymbolRiskCap ([bool]$ValidateOnly)")
    s = FR.sub1(s, "if($Phase -eq 'Challenge' -and @($selectedEntries", "if($false -and $Phase -eq 'Challenge' -and @($selectedEntries")   # firm sims include every EA in both phases
    s = FR.sub1(s, "    $inv=[Globalization.CultureInfo]::InvariantCulture;$inputs['FTMOInitialBalance']",
                "    foreach($fpi in (Get-FirmPhasePreset).inputs.PSObject.Properties){$inputs[$fpi.Name]=[string]$fpi.Value}   # firm limits + simulated guard rules for this phase\n"
                "    $inv=[Globalization.CultureInfo]::InvariantCulture;$inputs['FTMOInitialBalance']")
    for a, b in [('Calyx-Best1Step-', f"Calyx-{P['token']}-'+$Firm+'-"), ('BEST1STEP', P['token'].upper()), ('.best1step-backup-', '.' + P['token'].lower() + '-backup-')]:
        assert a in s, a; s = s.replace(a, b)
    s = FR.sub1(s, 'Phase: $Phase`r`n', 'Firm: $Firm; phase: $Phase $Step; guard rules: $((Get-FirmPhasePreset).rules)`r`n')
    s = FR.sub1(s, f"PASS: {P['n']} integrity-checked guarded EAs (FTMO 1-Step rules;", f"PASS: {P['n']} integrity-checked guarded EAs ({P['name']}, firm presets for $Firm in FIRM_PRESETS.json;")
    # 2026-12-29 fix: PowerShell variable names ignore case, so '$firm=' overwrote the typed [string]$Firm parameter ('.Mode' not found on a real run)
    DLM = load('daily_limits', HERE / 'daily_limits.py')   # 2026-12-29 -DailyLimits ON|OFF
    RT = load('rules_text', HERE / 'rules_text.py'); s = RT.apply(s.replace('\n', '\r\n')).replace('\r\n', '\n')   # 2026-12-29 per-phase FTMO rule / guard lines
    s = DLM.apply(s.replace('\n', '\r\n')).replace('\r\n', '\n')
    if prof == 'STD':   # 2026-12-30 owner: P5 priority close (-PriorityClose ON|OFF, '' = OFF); Steady ranking
        PRC = load('priority_close', HERE / 'priority_close.py'); s = PRC.installer(s.replace('\n', '\r\n'), PRC.STEADY_RANK).replace('\r\n', '\n')
        PND = load('pending_rule', HERE / 'pending_rule.py'); s = PND.installer(s.replace('\n', '\r\n')).replace('\r\n', '\n')   # 2026-12-30 -PendingRule ON|OFF
    s, n1 = re.subn(r'\$firm=Read-CalyxFirmState', '$firmState=Read-CalyxFirmState', s); s, n2 = re.subn(r'\$firm\.(Mode|Size|HighWater|BestDay)\b', r'$firmState.\1', s); assert n1 == 1 and n2 >= 4, (n1, n2)
    return s.replace('\n', '\r\n')


def bat(title, lines, call):
    t = '@echo off\nsetlocal\ntitle ' + title + '\necho.\n' + ''.join('echo  ' + re.sub(r'([<>|&^])', r'^\1', x.replace('%', '%%')) + '\n' for x in lines) + 'echo.\n' + call + '\nset "CALYX_EXIT=%ERRORLEVEL%"\nif /I not "%~1"=="-ValidateOnly" pause\nexit /b %CALYX_EXIT%\n'
    return t.replace('\n', '\r\n').encode('ascii', 'replace')


def folders(prof, pre):
    P = PROFILES[prof]; base = NEWP / P['name']; inst = f"{P['folder']}\\1-Step\\{P['script']}"
    for firm, e in pre.items():
        d = base / FOLDER[firm]; d.mkdir(parents=True, exist_ok=True)
        up = '..\\..\\..\\BM Trading Robust Sets 2026-08-04\\_00 Live profiles\\'
        if prof == 'CUR' and firm == 'FTMO_1S':   # the installed Best 1-Step guarded profile (Best FTMO profile yet)
            g = '"%~dp0..\\..\\Best FTMO profile yet\\Best FTMO - guard (Challenge or Funded).bat" %*'
        else:
            g = f'powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0{up}{inst}" -Interactive -Firm {firm} %*'
        info = [f"{P['name']} - {e['name']} - GUARDED", e['note'][:900], 'The installer asks the phase and applies that phase\'s firm limits + simulated guard rules. Risk asked (Enter = 0.5% per EA).']
        (d / f"{P['name']} - {FOLDER[firm]} - guard.bat").write_bytes(bat(f"Calyx - {P['name']} - {e['name']} (guard)", info, g))
        news = e['funded']['news']
        ng = f'powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0{up}Packages\\{P["ng"].name}\\Install-Portfolio.ps1" -WeekendFlat ON -NewsGuard {news} -NoOpposite ON %*'
        (d / f"{P['name']} - {FOLDER[firm]} - no guard.bat").write_bytes(bat(f"Calyx - {P['name']} - {e['name']} (no guard)", [f"{P['name']} - {e['name']} - NO GUARD (no prop limits; the firm can breach the account)", 'Weekend flat ON, no-opposite ON, news guard = this firm\'s funded rule. Risk asked (% of the current balance).'], ng))
        rows = ['| Phase | Target | Guard rules (simulated pick) | News | Sim (development years 2020-23) |', '|---|---|---|---|---|']
        for k in ('phase1', 'phase2', 'funded'):
            if k not in e: continue
            x = e[k]; sim = x.get('sim', {})
            rows.append(f"| {k} | {x['target'] if x['target'] else '-'}% | {x['rules']} | {x['news']} | {', '.join(f'{a} {b}' for a, b in sim.items()) or 'installed guard sims'} |")
        (d / 'README.md').write_text(f"# {P['name']} on {e['name']}\n\n{e['note']}\n\n" + '\n'.join(rows) + "\n\nSimulation numbers are in-sample (development starts 2020-23); final MC results: "
                                      "`BM Trading Robust Sets 2026-08-04/Three Profiles 2026-12-24/firm_guards/FINAL-" + prof + ".json`.\nNot installed on any terminal. Guard live paths are not testable in the MT5 tester (the guard refuses it).\n", encoding='utf-8')


PLS_OLD = 'Write-Host ("Open-risk caps: total 2.5% of the current balance if every stop loss is hit (Gold Breakout buy + sell stop pair counted once); per symbol "+$(if($SymbolRiskCap -eq \'NONE\'){\'no cap\'}else{"$SymbolRiskCap R"}))'
PLS_NEW = '$orpi=(Get-FirmPhasePreset).inputs;$orp=if($null -ne $orpi -and $null -ne $orpi.PSObject.Properties[\'FTMOOpenRiskPercent\']){[string]$orpi.FTMOOpenRiskPercent}else{\'\'};Write-Host ("Open-risk caps: total "+$(if($Firm -ne \'FTMO_1S\' -and $orp -and [double]::Parse($orp,[Globalization.CultureInfo]::InvariantCulture) -le 0){\'no total cap (this phase: firm limits only)\'}else{\'2.5% of the current balance\'})+" if every stop loss is hit (every buy + sell pending pair counted once); per symbol "+$(if($SymbolRiskCap -eq \'NONE\'){\'no cap\'}else{"$SymbolRiskCap R"}))   # 2026-12-30 firm-aware text (Best Plus 16 2-Step)'


def build(prof, compile_=True):
    P = PROFILES[prof]; pre = presets(prof)
    if compile_ and prof == 'PA':
        PA = load('profile_a', HERE / 'profile_a.py'); PA.build_noguard(); PA.build_guarded()
    elif compile_ and prof == 'AGG':
        AG = load('profile_agg', HERE / 'profile_agg.py'); AG.build_noguard(); AG.build_guarded()
    elif compile_ and prof == 'STD':
        ST = load('profile_steady', HERE / 'profile_steady.py'); ST.build_noguard(); ST.build_guarded()
    elif compile_ and prof == 'PLS':
        PL = load('profile_plus16', HERE / 'profile_plus16.py'); PL.build_noguard(); PL.build_guarded()
    elif compile_ and prof == 'PB':
        PB = load('profile_b', HERE / 'profile_b.py'); PB.build_noguard(); PB.build_guarded()
    elif compile_:
        B1 = load('best1step_build', LIVE / 'Best 1-Step/build.py')
        B1.HERE = LIVE / P['folder']; B1.TAG = P['tag']; B1.VERSION = 'FIRM-' + P['token'].upper() + '-20261229'; B1.SCRIPT = P['script']   # 2026-12-26: Range Breakout Gold replaces EMA3 (Best 1-Step roster)
        orig = B1.guard_text; B1.guard_text = lambda: FR.guard(orig())
        anyb = json.loads(B1.read(B1.ANY / 'PACKAGE.json')); edge = json.loads(B1.read(B1.EDGE / 'Package.json'))
        B1.build_guarded(anyb, edge); B1.write_installers()
    root = LIVE / P['folder'] / '1-Step'; p = root / P['script']
    s = p.read_bytes().decode('utf-8')
    if 'Firm presets (Firm Profiles' not in s: p.write_bytes(firm_installer(s, prof).encode('utf-8'))
    if prof == 'PLS':   # 2026-12-30: firm-aware open-risk text (FTMO 2-Step pick has no total cap)
        s = p.read_bytes().decode('utf-8'); s2 = s.replace(PLS_OLD, PLS_NEW)
        if s2 != s: p.write_bytes(s2.encode('utf-8'))
    (root / 'FIRM_PRESETS.json').write_text(json.dumps(pre, indent=1), encoding='utf-8')
    folders(prof, pre); print('built', prof, flush=True)


if __name__ == '__main__':
    if sys.argv[1] == 'presets': build(sys.argv[2], False)
    else: build(sys.argv[1])
