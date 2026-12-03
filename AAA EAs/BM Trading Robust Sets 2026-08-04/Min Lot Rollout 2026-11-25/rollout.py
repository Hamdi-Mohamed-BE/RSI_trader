"""Owner 2026-11-25: "0.75% + minimum lot up to 2x - apply this for all bats" (then: every BAT incl. no-guard; funded risk = whatever the user types).
1. Minimum-lot fallback in EVERY guard (Prop Ready family, FTMO 1-Step family, FTMO-only fixed guard, funded_v1, Turbo5). New input
   <Prefix>MinLotMaxMultiple, CODE default 0 = the old skip (tester / research parity); every package SET sets it to 2.0, so every installer applies 2x.
   When even the broker minimum lot risks more than the per-entry budget, the guard trades the minimum lot if it risks <= 2x that budget;
   every other guard limit still applies (funded_v1 / Turbo5: the min-lot risk must also fit their open / symbol / daily / buffer room).
   Best 1-Step already has it (build.py); its default moves from 3 to 2 there.
2. Risk default 0.75% wherever a BAT asks for a percentage (Enter = 0.75). Funded-stage prompts keep asking (owner: user chooses).
   FTMO-only guarded Current 14 (fixed-$ guard built for $10k): cap $50 -> $75 (= 0.75% of $10k), totals 4.5x / 3x kept.
   Ava is not touched (kept separate). current14_orb05.bat is a self-contained bundle: rebuilt from Current14 by its own tool if needed (not here).
Stages: python rollout.py patch | compile [<name>|all] | finish
Backups of every original: before/ (same relative path). sha map: sha-map.json."""
import hashlib, json, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent; B = ROOT.parent; LIVE = B / '_00 Live profiles'
EDITOR = B / '_Backtests' / 'MT5-DMC-20260811' / 'MetaEditor64.exe'
SHAMAP = ROOT / 'sha-map.json'
FTMO_FAMILY = {'PropReady': LIVE / 'Packages/PropReady', 'FTMO-AnyBroker': LIVE / 'Packages/FTMO-AnyBroker', 'BP9': LIVE / 'Best Prop Portfolio 2026-10-20',
               'BP15': LIVE / 'Best Prop 15 Portfolio 2026-10-29', 'F1S': LIVE / 'ftmo 1_step', 'C9-1': LIVE / 'Core 9/1-Step', 'C9-2': LIVE / 'Core 9/2-Step',
               'P4-1': LIVE / 'P4/1-Step', 'P4-2': LIVE / 'P4/2-Step'}
OTHER = {'FTMO': (LIVE / 'Packages/FTMO', 'CalyxFTMOGuard.mqh'), 'FundedV1': (LIVE / 'Packages/FundedV1', 'CalyxFundedGuard.mqh'),
         'Turbo5': (LIVE / 'Packages/Turbo5', 'CalyxTurboGuard.mqh')}
ALL_PKGS = {**{k: (v, 'CalyxFTMOGuard.mqh') for k, v in FTMO_FAMILY.items()}, **OTHER}
INPUT_NAME = {'FundedV1': 'FundedMinLotMaxMultiple', 'Turbo5': 'TurboMinLotMaxMultiple'}


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def backup(p):
    dest = ROOT / 'before' / Path(p).relative_to(B)
    if not dest.exists(): dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dest)


def patch(p, reps, marker):
    p = Path(p); raw = p.read_bytes(); crlf = b'\r\n' in raw; bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw.decode('utf-8-sig').replace('\r\n', '\n')
    if marker and marker in text: print('already patched', p.relative_to(B)); return False
    for old, new in reps:
        assert text.count(old) == 1, (str(p), old[:110], text.count(old)); text = text.replace(old, new)
    backup(p); out = text.replace('\n', '\r\n') if crlf else text
    p.write_bytes((b'\xef\xbb\xbf' if bom else b'') + out.encode('utf-8')); print('patched', p.relative_to(B)); return True


MINLOT_INPUT = ('input double FTMOMinLotMaxMultiple=0.0; // 2026-11-25: if even the broker minimum lot risks more than the budget, trade the minimum lot when it '
                'risks at most this x the per-entry cap; 0 = skip (old rule). Every package SET sets 2.0 (owner: "minimum lot up to 2x for all bats")\n')
FTMO_FAMILY_REPS = [
    ('input double FTMOSymbolRiskMultiple=3.0;', MINLOT_INPUT + 'input double FTMOSymbolRiskMultiple=3.0;'),
    ('   if(volume<SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN)-1e-9)return FTMOReject(result,"minimum lot exceeds budget");\n   double risk=unit*volume;\n'
     '   if(risk>FTMORiskCap()+1e-7)return FTMOReject(result,"risk rounding");',
     '   double vmin=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN),cap_used=FTMORiskCap();\n'
     '   if(volume<vmin-1e-9) {   // 2026-11-25: broker minimum lot fallback; every other guard limit below still applies\n'
     '      if(FTMOMinLotMaxMultiple<=0 || FTMOAllocationBudget()<=0 || vmin<=0 || r.volume<vmin-1e-9 || unit*vmin>FTMOMinLotMaxMultiple*FTMORiskCap()+1e-7)\n'
     '         return FTMOReject(result,"minimum lot exceeds budget");\n'
     '      volume=vmin;cap_used=FTMOMinLotMaxMultiple*FTMORiskCap();\n'
     '      Print("Calyx guard: minimum lot ",DoubleToString(vmin,2)," used, risk ",DoubleToString(unit*vmin,2)," vs budget ",DoubleToString(FTMOAllocationBudget(),2));\n'
     '   }\n'
     '   double risk=unit*volume;\n   if(risk>cap_used+1e-7)return FTMOReject(result,"risk rounding");'),
]
FTMO13_REPS = [
    ('const double FTMO_RISK=50.0, FTMO_TOTAL_RISK=225.0, FTMO_SYMBOL_RISK=150.0;',
     'const double FTMO_RISK=75.0, FTMO_TOTAL_RISK=337.5, FTMO_SYMBOL_RISK=225.0;   // 2026-11-25 owner: 0.75% of the $10k FTMO account (was $50 / 225 / 150); 4.5x / 3x kept\n'
     + MINLOT_INPUT.rstrip('\n')),
    ('   if(volume<SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN)-1e-9)\n      return FTMOReject(result,"minimum lot exceeds budget");\n   double risk=unit*volume;\n'
     '   if(risk>FTMO_RISK+1e-7)return FTMOReject(result,"risk rounding");',
     '   double vmin=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN),cap_used=FTMO_RISK;\n'
     '   if(volume<vmin-1e-9) {   // 2026-11-25: broker minimum lot fallback; every other guard limit below still applies\n'
     '      if(FTMOMinLotMaxMultiple<=0 || vmin<=0 || r.volume<vmin-1e-9 || unit*vmin>FTMOMinLotMaxMultiple*FTMO_RISK+1e-7)\n'
     '         return FTMOReject(result,"minimum lot exceeds budget");\n'
     '      volume=vmin;cap_used=FTMOMinLotMaxMultiple*FTMO_RISK;\n'
     '      Print("Calyx guard: minimum lot ",DoubleToString(vmin,2)," used, risk ",DoubleToString(unit*vmin,2)," vs budget ",DoubleToString(FTMO_RISK,2));\n'
     '   }\n'
     '   double risk=unit*volume;\n   if(risk>cap_used+1e-7)return FTMOReject(result,"risk rounding");'),
]


def ft_reps(prefix, anchor_input):
    name = prefix + 'MinLotMaxMultiple'; rej, log = prefix + 'Reject', prefix + 'RejectLog'
    return [
        (anchor_input, anchor_input + '\ninput double ' + name + '=0.0;   // 2026-11-25: trade the broker minimum lot when the budget rounds to 0 lots and the minimum '
         'lot risks <= this x the budget AND fits the open / symbol / daily / buffer room; 0 = skip (old). Package SETs set 2.0'),
        ('   if(volume<SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN)-1e-9){' + rej + '(result,"minimum lot exceeds budget");' + log
         + '("minlot","budget="+DoubleToString(risk,2)+" unit="+DoubleToString(unit,4)+" "+state);return false;}',
         '   double vmin=SymbolInfoDouble(r.symbol,SYMBOL_VOLUME_MIN);\n'
         '   if(volume<vmin-1e-9) {   // 2026-11-25: broker minimum lot fallback\n'
         '      if(' + name + '>0 && vmin>0 && r.volume>=vmin-1e-9 && unit*vmin<=' + name + '*risk+1e-7 && unit*vmin<=fit+1e-7) {\n'
         '         volume=vmin;Print("Calyx guard: minimum lot ",DoubleToString(vmin,2)," used, risk ",DoubleToString(unit*vmin,2)," vs budget ",DoubleToString(risk,2));\n'
         '      } else {' + rej + '(result,"minimum lot exceeds budget");' + log + '("minlot","budget="+DoubleToString(risk,2)+" unit="+DoubleToString(unit,4)+" "+state);return false;}\n'
         '   }'),
    ]


# ---- risk defaults 0.75% (Enter) ------------------------------------------------------------------------------------------
ONE_STEP_PROMPT = [("'Risk per trade, % of current equity: 0.5 (tested best) / 0.75 / 1.0 (max 2) [0.5]'", "'Risk per trade, % of current equity: 0.5 / 0.75 (default) / 1.0 (max 2) [0.75]'"),
                   ("elseif($RiskMode -eq 'PERCENT'){0.5}", "elseif($RiskMode -eq 'PERCENT'){0.75}")]
NOGUARD_PROMPT = [("'Percentage per trade [0.5]'", "'Percentage per trade [0.75]'"), ("$answer='0.5'", "$answer='0.75'")]
RISK_FILES = {
    LIVE / 'ftmo 1_step/Install-FTMO1Step.ps1': ONE_STEP_PROMPT, LIVE / 'Core 9/1-Step/Install-Core9-1Step.ps1': ONE_STEP_PROMPT,
    LIVE / 'P4/1-Step/Install-P4-1Step.ps1': ONE_STEP_PROMPT,
    LIVE / 'Best Prop 15 Portfolio 2026-10-29/Install-BestProp15.ps1': [("e.g. 0.25 / 0.5 / 1.0 / 2.0 (max 2) [1.0]'", "e.g. 0.25 / 0.5 / 0.75 / 1.0 / 2.0 (max 2) [0.75]'"),
                                                                        ("elseif($RiskMode -eq 'PERCENT'){1.0}", "elseif($RiskMode -eq 'PERCENT'){0.75}")],
    B / 'Current14 Plus ORB05 Portfolio 2026-10-08/Install-Portfolio.ps1': NOGUARD_PROMPT,
    **{LIVE / f'Packages/{n}/Install-Portfolio.ps1': NOGUARD_PROMPT for n in ('Best1Step', 'Core9', 'Edge10', 'Mixed22', 'ORB-only', 'P4')},
    LIVE / 'Packages/FundedV1/Install-FundedV1.ps1': [("$risk=Read-Number 'Risk per trade % of account size' 0.5 0.01 5", "$risk=Read-Number 'Risk per trade % of account size' 0.75 0.01 5")],
    B / '_Auto Deploy/Start-Dynamic-Portfolio.ps1': [("'  [1] Percentage of current equity (default: 1%)'", "'  [1] Percentage of current equity (default: 0.75%)'"),
                                                     ("'Risk per trade in percent [1]'", "'Risk per trade in percent [0.75]'"),
                                                     ("if (-not $raw -and $RiskMode -eq 'PERCENT') { $raw = '1' }", "if (-not $raw -and $RiskMode -eq 'PERCENT') { $raw = '0.75' }")],
    B / '_Auto Deploy/Start-Reviewed-Portfolio.ps1': [("Read-PositiveNumber 'Normal risk per trade in percent [1]' '1'", "Read-PositiveNumber 'Normal risk per trade in percent [0.75]' '0.75'")],
}


def bp9_reps():
    p = LIVE / 'Best Prop Portfolio 2026-10-20/Install-BestProp.ps1'; t = p.read_text(encoding='utf-8-sig')
    i = t.index("Read-Host 'Risk per trade, % of current equity, e.g. 0.5 / 1.0 / 2.0 (max 2) [1.0]'"); seg = t[i:i + 400]
    print('BP9 risk block:', seg.replace('\n', ' | ')[:400])
    return p


def do_patch():
    for name, d in FTMO_FAMILY.items():
        for g in (d / 'CalyxFTMOGuard.mqh', d / 'package' / 'CalyxFTMOGuard.mqh'): patch(g, FTMO_FAMILY_REPS, 'FTMOMinLotMaxMultiple')
        assert sha(d / 'CalyxFTMOGuard.mqh') == sha(d / 'package' / 'CalyxFTMOGuard.mqh'), name
    d = OTHER['FTMO'][0]
    for g in (d / 'CalyxFTMOGuard.mqh', d / 'package' / 'CalyxFTMOGuard.mqh'): patch(g, FTMO13_REPS, 'FTMOMinLotMaxMultiple')
    for name, anchor in (('FundedV1', 'input double FundedMinRiskPercent=0.05;'), ('Turbo5', 'input bool   TurboTesterRewards=false;')):
        d, fn = OTHER[name]
        for g in (d / fn, d / 'package' / fn):
            text = g.read_text(encoding='utf-8-sig'); a = next(l for l in text.splitlines() if l.startswith(anchor))
            patch(g, ft_reps(name.replace('V1', '').replace('5', ''), a), INPUT_NAME[name])
    # SETs: switch the fallback ON at 2x in every package preset (code default stays 0 = parity)
    for name, (d, _) in ALL_PKGS.items():
        key = INPUT_NAME.get(name, 'FTMOMinLotMaxMultiple')
        for s in sorted(list((d / 'package').glob('*.set')) + list((d / 'Sets').glob('*.set')) if (d / 'Sets').exists() else (d / 'package').glob('*.set')):
            raw = s.read_bytes(); txt = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
            if key + '=' in txt: continue
            backup(s); nl = '\r\n' if '\r\n' in txt else '\n'; txt = txt.rstrip('\r\n') + nl + key + '=2.0' + nl
            s.write_bytes(txt.encode('utf-16') if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else ((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + txt.encode('utf-8')))
        print('SETs', name, 'min lot 2x')
    for p, reps in RISK_FILES.items(): patch(p, reps, None)
    p = bp9_reps()
    # Profiles.json: Enter = 0.75% everywhere; FTMO-only stays fixed-$ (its guard is $10k-only) with $75
    pj = LIVE / 'Profiles.json'; raw = pj.read_bytes(); d = json.loads(raw.decode('utf-8-sig'))
    profs = d['profiles']; items = profs.items() if isinstance(profs, dict) else enumerate(profs)
    backup(pj)
    for k, pr in items:
        pr['default_percent'] = 0.75
        if 'FTMO guarded - Current 14 + ORB 0.5R' == pr.get('name'): pr['default_usd'] = 75
        elif pr.get('default_mode') == 'FIXED_USD': pr['default_mode'] = 'PERCENT'
    pj.write_bytes((b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + (json.dumps(d, indent=2, ensure_ascii=False) + ('\r\n' if b'\r\n' in raw else '\n')).replace('\n', '\r\n' if b'\r\n' in raw else '\n').encode('utf-8'))
    print('Profiles.json defaults -> 0.75%')


def compile_ea(path):
    log = path.with_suffix('.compile.log'); started = time.time()
    subprocess.run(f'"{EDITOR}" /portable /compile:"{path}" /log:"{log}"', creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    raw = log.read_bytes(); text = raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig', errors='replace')
    assert '0 errors, 0 warnings' in text, text[-2000:]
    ex5 = path.with_suffix('.ex5'); assert ex5.is_file() and ex5.stat().st_mtime >= started - 2, path
    print('COMPILED', path.stem, flush=True)


def do_compile(which):
    m = json.loads(SHAMAP.read_text()) if SHAMAP.exists() else {}
    for name, (d, _) in ALL_PKGS.items():
        if which not in ('all', name): continue
        for w in sorted((d / 'package').glob('*.mq5')):
            ex5 = w.with_suffix('.ex5')
            if any(v.get('file') == str(ex5) for v in m.values()): continue
            old = sha(ex5); backup(ex5); compile_ea(w)
            m[old] = dict(new=sha(ex5), file=str(ex5)); SHAMAP.write_text(json.dumps(m, indent=1))


def do_finish():
    m = {k: v['new'] for k, v in json.loads(SHAMAP.read_text()).items()}
    for f in (ROOT / 'before').rglob('*'):                    # every patched text file: old hash -> new hash
        if f.is_file() and f.suffix in ('.mqh', '.set', '.ps1', '.json'):
            cur = B / f.relative_to(ROOT / 'before')
            if cur.exists() and sha(f) != sha(cur): m.setdefault(sha(f), sha(cur))
    # EAs/ and Sets/ copies next to each profile = package files
    for name, (d, _) in ALL_PKGS.items():
        for sub, ext in (('EAs', '*.ex5'), ('Experts', '*.ex5')):
            for f in (d / sub).glob(ext) if (d / sub).exists() else []:
                src = d / 'package' / f.name
                if src.is_file() and sha(src) != sha(f): backup(f); m.setdefault(sha(f), sha(src)); shutil.copy2(src, f)
    skip = ('superseded', 'before', 'INVALID')
    for f in [p for p in LIVE.rglob('*') if p.suffix in ('.json', '.md', '.txt') and p.is_file() and not any(s in str(p) for s in skip)]:
        raw = f.read_bytes()
        try: t = raw.decode('utf-8')
        except UnicodeDecodeError: continue
        n = 0
        for old, new in m.items():
            if old in t: n += t.count(old); t = t.replace(old, new)
        if n: backup(f); f.write_bytes(t.encode('utf-8')); print('rehashed', f.relative_to(LIVE), n)
    json.dump(m, open(ROOT / 'sha-map-all.json', 'w'), indent=1)
    for name, (d, guard) in ALL_PKGS.items():
        pj = d / 'PACKAGE.json'
        if not pj.exists(): print('no PACKAGE.json', name); continue
        man = json.loads(pj.read_text(encoding='utf-8-sig'))
        if 'guard_sha' in man: assert man['guard_sha'] == sha(d / guard), (name, 'guard_sha')
        for fn, digest in man.get('files', {}).items(): assert sha(d / 'package' / fn) == digest, (name, fn)
        for e in man.get('entries', []):
            if 'expert_sha' in e: assert sha(d / 'package' / e['expert']) == e['expert_sha'], (name, e['expert'])
        print('manifest OK', name)


if __name__ == '__main__':
    {'patch': do_patch, 'compile': lambda: do_compile(sys.argv[2] if len(sys.argv) > 2 else 'all'), 'finish': do_finish}[sys.argv[1]]()
