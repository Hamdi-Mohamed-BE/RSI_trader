"""Live Profile (owner 2026-12-29: "build the live profile bat for exness make it ask for risk max and min!"). No-guard package Packages/Live13 = the 13 EAs of
Live Profile 10K 2026-12-29 (owner choice: 12 picked by the frozen rule + Nasdaq 5M), each from the SAME source as the natively tested EX5 (run.py: first package that has the
key; EMA3 = BestPlus16 EX5 1c53971a6ae1 = Best 1-Step before-rangebreak current14 source). Only two shared includes change:
  RiskSupport.mqh      + InpLiveRisk dynamic risk (max % at the closed-balance peak -> min % at 15% below it = study scheme DDL), $ cap per trade
  CalyxNoOpposite.mqh  + order gate: total open-risk cap 9%, daily closed-loss stop 6%, lots rounded down / min lot only <= 1.5x budget
InpLiveRisk=false (default) = old code path (parity: parity.py). Installer asks Risk MIN % and Risk MAX %.
python build.py            -> build package (compile 13 wrappers) + installer + checksums
python build.py installer  -> installer + checksums only (no recompile)"""
import hashlib, json, re, shutil, subprocess, sys, time
from pathlib import Path
H = Path(__file__).resolve().parent; LIVE = H.parent; P = LIVE / 'Packages'; OUT = P / 'Live13'; B = LIVE.parent
EDITOR = str(B / '_Backtests/MT5-DMC-20260811/MetaEditor64.exe'); NAME = 'Calyx Live13'
VERSION = 'LIVE13-20261229-NOGUARD'
CNO_OLD = 'e12a816361f7afec610209adb5cf150013c42fb08bd58f66edc956d7662d0f5d'; RS_OLD = '5ae72ae5ea653860ff235f881190e01cac75a5993211c661a5426d2d7337ca76'
EMA3_SRC = LIVE / 'Best 1-Step/before-rangebreak-Packages-Best1Step/Sources/current14'
# key -> (package with the tested EX5, source folder relative to Packages)   (Live Profile 10K 2026-12-29/run.py entries(), verified by EX5 hash)
ROSTER = {
    'nasdaq-efficiency-breakout': ('Best1Step', 'Best1Step/Sources/neb'),
    'usdjpy-breakout-nyc': ('Aggressive', 'Aggressive/Sources/ujn'),
    'nq-box-a1': ('Aggressive', 'Aggressive/Sources/nqa1'),
    'nq-box-b2': ('Steady12', 'Steady12/Sources/nqb2'),
    'overnight-bias-orb': ('Best1Step', 'Best1Step/Sources/p4'),
    'usdjpy-london-open-momentum': ('Best1Step', 'Best1Step/Sources/current14'),
    'usdjpy-gotobi': ('Best1Step', 'Best1Step/Sources/gotobi'),
    'gold-breakout-ql': ('Best1Step', 'Best1Step/Sources/gbql'),
    'relative-strength': ('ProfileB', 'ProfileB/Sources/rs'),
    'donchian-scalper': ('Best1Step', 'Best1Step/Sources/donchian'),
    'ema3': ('BestPlus16', None),
    'dax-5am-box': ('ProfileB', 'ProfileB/Sources/dax'),
    'nasdaq-5m-candle-momentum': ('Best1Step', 'Best1Step/Sources/current14'),
}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Owner 2026-12-29: "these live should not be same as ftmo eas ... should not effect each other". Own magic numbers (no FTMO / package magic reused; Common\Files
# heartbeat / state files are named by magic and shared by every MT5 terminal on the PC). Spaced by 10 (USDJPY merged slot 2 = magic + 1).
LIVE_MAGIC = {k: 72913010 + 10 * i for i, k in enumerate(ROSTER)}


def set_text(path, key):
    t = Path(path).read_text(encoding='utf-8-sig'); n = 0; out = []
    for line in t.splitlines():
        if line.startswith('InpMagic='): line = f'InpMagic={LIVE_MAGIC[key]}'; n += 1
        out.append(line)
    assert n == 1, key; return '\n'.join(out) + '\n'


def entry(key):
    pk = ROSTER[key][0]
    return pk, next(e for e in json.loads((P / pk / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] == key)


def compile_(p):
    log = p.with_suffix('.compile.log'); t0 = time.time()
    subprocess.run(f'"{EDITOR}" /portable /compile:"{p}" /log:"{log}"', timeout=300, creationflags=subprocess.CREATE_NO_WINDOW)
    b = log.read_bytes(); text = b.decode('utf-16', errors='replace') if b[:2] == b'\xff\xfe' else b.decode(errors='replace')
    assert '0 errors, 0 warnings' in text, text[-2500:]; assert p.with_suffix('.ex5').stat().st_mtime >= t0 - 2; print('COMPILED', p.stem, flush=True)


def build_eas():
    if OUT.exists(): shutil.rmtree(OUT)
    (OUT / 'Experts').mkdir(parents=True); (OUT / 'Sets').mkdir(); (OUT / 'Sources').mkdir()
    rs = (H / 'mql/RiskSupport.mqh'); assert sha(H / 'mql/RiskSupport.orig.mqh') == RS_OLD; shutil.copy2(rs, OUT / 'RiskSupport.mqh')
    assert sha(H / 'mql/CalyxNoOpposite.orig.mqh') == CNO_OLD
    for key, (pk, rel) in ROSTER.items():
        _, e = entry(key); tested = P / pk / e['expert']; wname = Path(e['expert']).stem
        src = (P / rel) if rel else EMA3_SRC; dest = OUT / 'Sources' / key; dest.mkdir()
        wrapper = src / f'{wname}.mq5'; assert wrapper.is_file(), wrapper
        assert sha(wrapper.with_suffix('.ex5')) == sha(tested), f'{key}: source EX5 is not the tested EX5'
        for f in src.iterdir():
            if f.is_file() and f.suffix == '.mqh': shutil.copy2(f, dest / f.name)
        assert sha(dest / 'CalyxNoOpposite.mqh') == CNO_OLD, key
        shutil.copy2(H / 'mql/CalyxNoOpposite.mqh', dest / 'CalyxNoOpposite.mqh')
        t = wrapper.read_text(encoding='utf-8'); assert t.count('#include "../../RiskSupport.mqh"') == 1 and 'CNO_Tick()' in t, key
        w = dest / f'{NAME} - {key}.mq5'; w.write_text(t, encoding='utf-8'); compile_(w)
        shutil.copy2(w.with_suffix('.ex5'), OUT / 'Experts' / w.with_suffix('.ex5').name)
        (OUT / 'Sets' / Path(e['settings']).name).write_text(set_text(P / pk / e['settings'], key), encoding='utf-8')


def package_json():
    ents = []
    for key in ROSTER:
        pk, e = entry(key); e = dict(e); e['expert'] = f'Experts/{NAME} - {key}.ex5'; e['tested_package'] = pk; e['tested_magic'] = e['magic']
        e['magic'] = LIVE_MAGIC[key]; e['inputs'] = dict(e['inputs'], InpMagic=str(LIVE_MAGIC[key])); ents.append(e)
    magics = [e['magic'] for e in ents]; assert len(set(magics)) == 13, magics
    used = set()   # every InpMagic in every other package SET (FTMO, prop and normal profiles)
    for f in P.rglob('*.set'):
        if 'Live13' in f.parts: continue
        for line in f.read_text(encoding='utf-8-sig', errors='replace').splitlines():
            if line.startswith('InpMagic=') and line[9:].strip().isdigit(): m = int(line[9:].strip()); used |= {m, m + 1}
    assert not (set(magics) | {m + 1 for m in magics}) & used, 'Live magic collides with another package'
    for key in ROSTER:
        pk, e = entry(key); (OUT / 'Sets' / Path(e['settings']).name).write_text(set_text(P / pk / e['settings'], key), encoding='utf-8')
    pkg = dict(version=VERSION, profile='Calyx LIVE13 NOGUARD', orb_keys=[], default_percent=3.0, required_margin_mode=2, news=False, ftmo_guard=False, shared_daily_stop=True,
               adaptive_governor=False, live_risk=dict(max=3.0, min=1.0, dd_span=15.0, open_risk_cap=9.0, daily_stop=6.0, max_risk_money=2500.0, min_cut=0.5, min_lot_multiple=1.5),
               selection='Live Profile 10K 2026-12-29 (Exness, in-sample): 12 EAs by the frozen 2020-23 rule + Nasdaq 5M (owner), scheme DDL dynamic 1-3% (owner choice).',
               compatibility='MT5 hedging accounts (Exness): USTEC, USDJPY, XAUUSD, DE30, US500 (Relative Strength reference). Percentage of the current balance.',
               no_live_installation=True, entries=ents)
    (OUT / 'Package.json').write_text(json.dumps(pkg, indent=2), encoding='utf-8')


def sub1(t, a, b):
    assert t.count(a) == 1, a[:90]; return t.replace(a, b, 1)


def installer():
    src = P / 'BestPlus16'
    for f in ('Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5'): shutil.copy2(src / f, OUT / f)
    t = (src / 'Install-Portfolio.ps1').read_text(encoding='utf-8-sig')
    t = sub1(t, '    [double]$RiskValue = 0,\n', '    [double]$RiskValue = 0,\n    [double]$RiskMin = 0,\n    [double]$RiskMax = 0,\n    [double]$OpenRiskCap = 9,\n'
             '    [double]$DailyStop = 6,\n    [double]$MaxRiskMoney = 2500,\n    [switch]$ResetPeak,\n')
    t = sub1(t, "if ($package.entries.Count -ne 15 -or @($package.entries.key | Sort-Object -Unique).Count -ne 15)", "if ($package.entries.Count -ne 13 -or @($package.entries.key | Sort-Object -Unique).Count -ne 13)")
    t = sub1(t, "if (@($package.entries.magic | Sort-Object -Unique).Count -ne 15)", "if (@($package.entries.magic | Sort-Object -Unique).Count -ne 13)")
    # effective inputs: live risk block
    t = sub1(t, "    $inputs['InpCalyxNewsBlock'] = if ($script:NewsGuard -ne 'OFF') { 'true' } else { 'false' }   # Calyx News Guard (2026-11-18)\n",
             "    $inputs['InpCalyxNewsBlock'] = if ($script:NewsGuard -ne 'OFF') { 'true' } else { 'false' }   # Calyx News Guard (2026-11-18)\n"
             "    $inv0 = [Globalization.CultureInfo]::InvariantCulture   # Calyx Live 2026-12-29: dynamic risk min..max + account caps (RiskSupport.mqh / CalyxNoOpposite.mqh)\n"
             "    $inputs['InpLiveRisk'] = 'true'; $inputs['InpLiveRiskMax'] = $script:RiskMax.ToString('G17', $inv0); $inputs['InpLiveRiskMin'] = $script:RiskMin.ToString('G17', $inv0)\n"
             "    $inputs['InpLiveDDSpan'] = '15.0'; $inputs['InpLiveOpenRiskCap'] = $OpenRiskCap.ToString('G17', $inv0); $inputs['InpLiveDailyStop'] = $DailyStop.ToString('G17', $inv0)\n"
             "    $inputs['InpLiveMaxRiskMoney'] = $MaxRiskMoney.ToString('G17', $inv0); $inputs['InpLiveMinCut'] = '0.5'; $inputs['InpLiveMinLotMultiple'] = '1.5'\n"
             "    $inputs['InpLiveStart'] = [string]$script:LiveStart\n")
    # risk questions: MIN and MAX instead of one %
    a = t.index("    if ($RiskValue -eq 0) {   # owner 2026-12-09"); b = t.index("    Write-Host ('CALYX - BEST PLUS 16 PORTFOLIO")
    t = t[:a] + r"""    # Calyx Live 2026-12-29 (owner: "make it ask for risk max and min"): risk follows the closed-balance drawdown, MAX at the peak -> MIN at 15% below it.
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
""" + t[b:]
    t = sub1(t, "    Write-Host ('CALYX - BEST PLUS 16 PORTFOLIO (NO GUARD): risk {0} {1} of the CURRENT BALANCE per trade on every EA (Nasdaq 5M factor {2})' -f $RiskValue, $(if ($RiskMode -eq 'PERCENT') {'%'} else {'USD'}), $NasdaqRiskFactor) -ForegroundColor Green\n",
             "    Write-Host ('CALYX - LIVE PROFILE (13 EAs, NO PROP GUARD): risk {0}% (at the high) down to {1}% (15% below the high) of the CURRENT BALANCE per trade on every EA' -f $RiskMax, $RiskMin) -ForegroundColor Green\n"
             "    Write-Host ('ACCOUNT RULES: total open risk (all stop losses) max {0}% of the balance (a new trade is cut to fit, or skipped below 0.5%); no new entries after a {1}% closed loss in a day; max {2} per trade (0 = no cap).' -f $OpenRiskCap, $DailyStop, $MaxRiskMoney) -ForegroundColor Green\n")
    t = sub1(t, "    Write-Host 'PER TRADE / PER EA, not a portfolio cap. Broker minimum/rounding, gaps and costs can exceed the target.' -ForegroundColor Yellow\n    Write-Host 'NO GUARD: no FTMO / prop limits, no shared daily stop, no adaptive governor. Risk is per trade per EA and stacks across open trades.' -ForegroundColor Yellow\n",
             "    Write-Host 'Lots round DOWN to the risk; the broker minimum lot is used only when it risks at most 1.5x the target, otherwise the trade is skipped. Gaps, slippage and costs can exceed the target.' -ForegroundColor Yellow\n"
             "    Write-Host 'Pending orders are checked when placed (not again when they fill). No prop-firm limits. This is a high-risk setting: the simulation dropped up to 45% from a high.' -ForegroundColor Yellow\n")
    t = sub1(t, "    $script:NasdaqRiskFactor=Read-CalyxNasdaqFactor $NasdaqRiskFactor $false   # asked; Enter = 0.75 (2026-11-19)\n", "    $script:NasdaqRiskFactor=1   # Live profile: Nasdaq 5M at full risk (as simulated)\n")
    t = sub1(t, "    Write-Host 'Best 1-Step default: Nasdaq DI ON and USDJPY DI ON (ADX20 kept).' -ForegroundColor Yellow\n", "    Write-Host 'Tested: Nasdaq 5M DI ON and USDJPY London DI ON.' -ForegroundColor Yellow\n")
    # peak tracking start: kept per login so a re-run does not reset the high (-ResetPeak starts a new high from today's balance)
    t = sub1(t, "    $InstallNonce=[guid]::NewGuid().ToString('N')\n",
             "    $InstallNonce=[guid]::NewGuid().ToString('N')\n"
             "    $startFile=Join-Path (Join-Path $probe.terminal.commondata_path 'Files') (\"CalyxLive13-start-{0}.txt\" -f $ActiveLogin)\n"
             "    if ((Test-Path -LiteralPath $startFile) -and -not $ResetPeak) { $script:LiveStart=[long]((Get-Content -LiteralPath $startFile -Raw).Trim()); $peakNote='kept from the first install (run with -ResetPeak to start again)' }\n"
             "    else { $script:LiveStart=[DateTimeOffset]::UtcNow.ToUnixTimeSeconds(); $peakNote='starts now (first install or -ResetPeak)' }\n"
             "    Write-Host (\"Account high tracking from {0} UTC - {1}.\" -f [DateTimeOffset]::FromUnixTimeSeconds($script:LiveStart).UtcDateTime.ToString('yyyy-MM-dd HH:mm'), $peakNote) -ForegroundColor Cyan\n")
    t = sub1(t, "    Write-Host (\"RISK PER TRADE (approx. loss if the stop loss is hit) = {0} {1} of the current balance {2:N2} {3}:\" -f $RiskValue,$(if ($RiskMode -eq 'PERCENT') {'%'} else {'USD'}),$bal,$probe.account.currency) -ForegroundColor Cyan\n",
             "    Write-Host (\"RISK PER TRADE (approx. loss if the stop loss is hit) on the current balance {0:N2} {1}: at the high {2}%, at 15% below the high {3}%:\" -f $bal,$probe.account.currency,$RiskMax,$RiskMin) -ForegroundColor Cyan\n")
    t = sub1(t, "    foreach ($item in $portfolio) { $f=if ($item.Key -eq 'nasdaq-5m-candle-momentum') { [double]$NasdaqRiskFactor } else { 1.0 }; $amt=if ($RiskMode -eq 'PERCENT') { $bal*$RiskValue/100*$f } else { $RiskValue*$f }\n        Write-Host (\"  {0,-40} {1,-10} {2,4} min   approx {3,12:N2} {4}\" -f $item.Label,$item.BrokerSymbol,$item.Period,$amt,$probe.account.currency) }\n",
             "    foreach ($item in $portfolio) { $hi=$bal*$RiskMax/100; $lo=$bal*$RiskMin/100; if ($MaxRiskMoney -gt 0) { $hi=[Math]::Min($hi,$MaxRiskMoney); $lo=[Math]::Min($lo,$MaxRiskMoney) }\n        Write-Host (\"  {0,-40} {1,-10} {2,4} min   approx {3,10:N2} (high) / {4,10:N2} (low) {5}\" -f $item.Label,$item.BrokerSymbol,$item.Period,$hi,$lo,$probe.account.currency) }\n")
    t = sub1(t, "    Write-Host 'Lots round UP to the broker step and the broker minimum lot is always traded, so a trade can risk a little more (native test at 0.5% on 104k: 490-616 USD).' -ForegroundColor Yellow\n    Write-Host 'NO GUARD: every open trade adds its own risk; nothing caps the total. Answer N below and run the BAT again to choose another risk.' -ForegroundColor Yellow\n",
             "    Write-Host ('The total of all open trades is capped at {0}% of the balance. Answer N below and run the BAT again to choose another risk.' -f $OpenRiskCap) -ForegroundColor Yellow\n")
    t = sub1(t, "    Write-Host (\"Chosen risk: {0} {1} per trade. Nasdaq DI=$NasdaqDIFilter; USDJPY DI=$UsdJpyDIFilter.\" -f $RiskValue,$RiskMode)\n",
             "    Write-Host (\"Chosen risk: MIN {0}% / MAX {1}% per trade. Nasdaq DI=$NasdaqDIFilter; USDJPY DI=$UsdJpyDIFilter.\" -f $RiskMin,$RiskMax)\n")
    t = sub1(t, 'A separate 11-chart profile', 'A separate 13-chart profile')
    t = sub1(t, 'MQL5\\Profiles\\CalyxBestPlus16Setup\\$InstallNonce', 'MQL5\\Profiles\\CalyxLive13Setup\\$InstallNonce')
    t = sub1(t, "$receipt=@{Version=$package.version; Account=$ActiveLogin; Server=$ActiveServer; RiskMode=$RiskMode; RiskValue=$RiskValue;",
             "$receipt=@{Version=$package.version; Account=$ActiveLogin; Server=$ActiveServer; RiskMode=$RiskMode; RiskValue=$RiskValue; RiskMin=$RiskMin; RiskMax=$RiskMax; OpenRiskCap=$OpenRiskCap; DailyStop=$DailyStop; MaxRiskMoney=$MaxRiskMoney; LiveStart=$script:LiveStart;")
    t = sub1(t, "        Start-Profile $selected.Path $ProfileName\n",
             "        if (-not (Test-Path -LiteralPath $startFile) -or $ResetPeak) { [IO.File]::WriteAllText($startFile, [string]$script:LiveStart) }   # Calyx Live: keep the high start for re-runs\n        Start-Profile $selected.Path $ProfileName\n")
    assert 'BEST PLUS 16' not in t and 'BestPlus16' not in t, [l for l in t.splitlines() if 'PLUS 16' in l or 'BestPlus16' in l][:5]
    (OUT / 'Install-Portfolio.ps1').write_text(t, encoding='utf-8-sig')
    files = ['Package.json', 'Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Probe-MT5.py', 'Calyx Weekend Flat.ex5'] + sorted(f'Experts/{p.name}' for p in (OUT / 'Experts').glob('*.ex5')) \
        + sorted(f'Sets/{p.name}' for p in (OUT / 'Sets').glob('*.set'))
    (OUT / 'Checksums.json').write_text(json.dumps({f: sha(OUT / f) for f in files}, indent=2), encoding='utf-8')
    bat_dir = B.parent / 'New Profiles/Live Profile/Exness (no guard)'; bat_dir.mkdir(parents=True, exist_ok=True)
    (bat_dir / 'Live Profile - Exness - no guard.bat').write_text(BAT, encoding='ascii'); print('installer + checksums + BAT written')


BAT = r"""@echo off
setlocal
title Calyx - Live Profile - Exness (no guard)
echo.
echo  LIVE PROFILE - 13 EAs for a normal Exness account (hedging). DYNAMIC RISK: you type a MIN and a MAX %% per trade (Enter = 1 and 3).
echo  Every trade risks the MAX %% at the account high, stepping down to the MIN %% at 15%% below the high.
echo  Account rules: all open trades together risk at most 9%% of the balance, no new entries after a 6%% closed loss in a day, max 2,500 per trade.
echo  EAs: Nasdaq Efficiency Breakout, USDJPY Breakout NYC, NQ Premarket Box A1 + B2, Nasdaq Overnight Bias ORB, USDJPY London, USDJPY Gotobi,
echo  Gold Channel Breakout, Nasdaq Relative Strength, Gold Donchian Scalper, Gold EMA3, DAX 5am Box, Nasdaq 5M (DI ON).
echo  Weekend / holiday flat ON, news guard OFF, no-opposite OFF (as simulated). HIGH RISK: the simulation fell up to 45%% from a high. Not financial advice.
echo  Before you continue: MT5 open and logged in on the Exness account, Algo Trading OFF. MT5 restarts into a new profile.
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\..\BM Trading Robust Sets 2026-08-04\_00 Live profiles\Packages\Live13\Install-Portfolio.ps1" -WeekendFlat ON -NewsGuard OFF -NoOpposite OFF -NasdaqStopVersion NEW -NasdaqDIFilter ON -UsdJpyDIFilter ON %*
set "CALYX_EXIT=%ERRORLEVEL%"
if /I not "%~1"=="-ValidateOnly" pause
exit /b %CALYX_EXIT%
""".replace('\n', '\r\n')

if __name__ == '__main__':
    if len(sys.argv) < 2: build_eas()
    package_json(); installer()
