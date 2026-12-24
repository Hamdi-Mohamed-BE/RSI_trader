"""Refresh the reviewer folder (book.json 'audit_dir'), flat layout requested by the owner 2026-12-08:
"don't create repo ... copy each EA build file and code with its set file ... with final results ... supplementary files in a folder called data ... don't use bm file names".

  audit/<report>.pdf
  audit/README.md
  audit/EAs/NN <EA name>/guarded/      wrapper .mq5, strategy source it includes, compiled .ex5, .set, compile log   (prop / FTMO version)
  audit/EAs/NN <EA name>/no guard/     the same for the own-account version (0.5% of the current balance)
  audit/EAs/NN <EA name>/original/     the tested research source (and its includes) the build starts from
  audit/EAs/NN <EA name>/results/      trades.csv (1R per trade), stats.json (per window / per year), equity.png
  audit/data/...                       guard + sizing + helpers, installers, simulation results, parity checks, simulation engines
  audit/MANIFEST.json, EXCLUDED.txt
No file or folder name contains 'BM'. Backups, tester dumps, caches, account / session / .env files are left out; a secret scan drops any hit.
Run: uv run python make_audit.py   (after build_book.py)."""
import csv
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; BASE = HERE.parent; LP = BASE / '_00 Live profiles'
sys.path.insert(0, str(HERE)); import build_book as BB   # noqa: E402  (stats / windows; no PDF is built on import)
CFG = BB.CFG; AUDIT = Path(CFG['audit_dir'])
SECRET = re.compile(r'(api[_-]?hash\s*[=:]|bot[_-]?token\s*[=:]|password\s*[=:]\s*\S|TELEGRAM_[A-Z_]+\s*=\s*\S|BEGIN (RSA|OPENSSH) PRIVATE)', re.I)
TEXT = {'.md', '.json', '.py', '.ps1', '.bat', '.mq5', '.mqh', '.set', '.txt', '.csv', '.log', '.ini', '.html', '.sh'}
SKIP = re.compile(r'(^before|\.before[-.]|\.npy$|\.pyc$|^\.env|credential|secret|\.session|state\.json$)', re.I)
manifest, excluded = {}, []


def clean(name: str) -> str:
    name = name.replace('BM Trading Robust Sets 2026-08-04', 'Calyx Research').replace('BMTrading', 'Calyx').replace('BM Trading', 'Calyx')
    assert not re.search(r'bm', name, re.I) or re.search(r'submit|ibm', name, re.I), name
    return name


def put(src: Path, dest: Path):
    if not src.exists(): excluded.append(f'MISSING {src}'); return
    if SKIP.search(src.name): excluded.append(f'skipped {src.name}'); return
    dest = dest.parent / clean(dest.name)
    if src.suffix.lower() in TEXT:
        try: t = src.read_text(encoding='utf-8', errors='strict')
        except UnicodeDecodeError: t = None
        if t is not None and SECRET.search(t): excluded.append(f'secret-like text, left out: {src.name}'); return
    dest.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dest)
    manifest[str(dest.relative_to(AUDIT)).replace('\\', '/')] = dict(sha256=hashlib.sha256(dest.read_bytes()).hexdigest(), bytes=dest.stat().st_size)


def includes(f: Path, seen=None):
    """Quoted #include files, recursively (relative to the including file)."""
    seen = seen if seen is not None else []
    if f in seen or not f.exists(): return seen
    seen.append(f)
    for m in re.finditer(r'^\s*#include\s+"([^"]+)"', f.read_text(encoding='utf-8', errors='ignore'), re.M):
        includes((f.parent / m.group(1)).resolve(), seen)
    return seen


def engines(f: Path, seen=None):
    """Python simulation scripts loaded by path ('<study>/<file>.py'), recursively."""
    seen = seen if seen is not None else []
    if f in seen or not f.exists(): return seen
    seen.append(f)
    for m in re.finditer(r"'([^'\n]+?\.py)'", f.read_text(encoding='utf-8', errors='ignore')):
        for root in (BASE, f.parent):
            c = (root / m.group(1)).resolve()
            if c.exists() and c.suffix == '.py': engines(c, seen); break
    return seen


def main():
    if AUDIT.exists():
        if any(AUDIT.iterdir()) and not (AUDIT / 'MANIFEST.json').exists(): raise SystemExit(f'{AUDIT} exists and was not made by this script: not touching it')
        shutil.rmtree(AUDIT)
    AUDIT.mkdir(parents=True)
    pkg = json.loads((BASE / CFG['package_json']).read_text(encoding='utf-8')); pdir = BASE / CFG['package_dir']
    ng_dir = LP / 'Packages' / 'Best1Step'; ng = {e['key']: e for e in json.loads((ng_dir / 'Package.json').read_text(encoding='utf-8'))['entries']}
    eacfg = {e['slug']: e for e in CFG['eas']}; stream = BB.load_stream()
    put(BASE / CFG['out_dir'] / CFG['pdf_name'], AUDIT / CFG['pdf_name'])
    rows = []
    for i, e in enumerate(pkg['entries'], 1):
        slug = e['slug']; d = AUDIT / 'EAs' / clean(f"{i:02d} {e['label']}"); c = eacfg.get(slug, {})
        # guarded build
        w = pdir / e['expert'].replace('.ex5', '.mq5')
        for f in includes(w):
            put(f, d / 'guarded' / f.name)
        for ext in ('.ex5', '.compile.log'): put(pdir / e['expert'].replace('.ex5', ext), d / 'guarded' / (Path(e['expert']).stem + ext))
        put(pdir / e['settings'], d / 'guarded' / Path(e['settings']).name)
        # no-guard build
        n = ng.get(slug)
        if n:
            src = next(iter(sorted(ng_dir.glob(f"Sources/*/{Path(n['expert']).stem}.mq5"))), None)
            if src:
                for f in includes(src): put(f, d / 'no guard' / f.name)
                put(src.with_suffix('.compile.log') if src.with_suffix('.compile.log').exists() else src.parent / (src.stem + '.compile.log'), d / 'no guard' / (src.stem + '.compile.log'))
            else: excluded.append(f'no-guard source not found for {slug}')
            put(ng_dir / n['expert'], d / 'no guard' / Path(n['expert']).name); put(ng_dir / n['settings'], d / 'no guard' / Path(n['settings']).name)
        # original research source
        orig = e.get('source_expert')
        if orig and Path(orig).suffix == '.mq5' and Path(orig).exists():
            for f in includes(Path(orig)): put(f, d / 'original' / f.name)
        # results
        t = sorted([x for x in stream if x['ea'] == c.get('stream_key')], key=lambda x: x['op'])
        (d / 'results').mkdir(parents=True, exist_ok=True)
        with open(d / 'results' / 'trades.csv', 'w', newline='', encoding='utf-8') as fh:
            wr = csv.writer(fh); wr.writerow(['open_utc', 'close_utc', 'symbol', 'side', 'R'])
            for x in t: wr.writerow([BB.utc(x['op']).isoformat(sep=' '), BB.utc(x['cl']).isoformat(sep=' '), x['symbol'], x['side'], round(x['R'], 4)])
        st = {name: BB.stats(t, a, b) for name, a, b in BB.WIN}
        yr = {y: dict(trades=len(v), R=round(sum(v), 2)) for y in sorted({BB.utc(x['op']).year for x in t}) for v in [[x['R'] for x in t if BB.utc(x['op']).year == y]]}
        (d / 'results' / 'stats.json').write_text(json.dumps(dict(ea=e['label'], symbol=e['symbol'], timeframe=e['timeframe'], magic=e['magic'], funded_only=bool(c.get('funded_only')),
            note=CFG['stream_note'], windows={k: {kk: (round(float(vv), 4) if isinstance(vv, (int, float)) and vv is not None else vv) for kk, vv in s.items()} for k, s in st.items()}, years=yr),
            indent=1, default=float), encoding='utf-8')
        put(BASE / CFG['out_dir'] / 'charts' / f'{slug}.png', d / 'results' / 'equity.png')
        for p_ in (d / 'results' / 'trades.csv', d / 'results' / 'stats.json'):
            manifest[str(p_.relative_to(AUDIT)).replace('\\', '/')] = dict(sha256=hashlib.sha256(p_.read_bytes()).hexdigest(), bytes=p_.stat().st_size)
        rows.append(f"| {i:02d} | {e['label']} | {e['symbol']} {e['timeframe']} | {e['magic']} | {'funded only' if c.get('funded_only') else 'challenge + funded'} | {len(t)} |")
    D = AUDIT / 'data'
    # guard, sizing and helper code
    for f in ('CalyxFTMOGuard.mqh', 'FTMO_Trade.mqh', 'CalyxNoOpposite.mqh', 'GotobiDates.mqh'): put(pdir / f, D / 'guard and sizing' / f)
    put(ng_dir / 'RiskSupport.mqh', D / 'guard and sizing' / 'RiskSupport.mqh'); put(LP / 'Calyx No Opposite' / 'CNO_Trade.mqh', D / 'guard and sizing' / 'CNO_Trade.mqh')
    for h in ('Calyx Weekend Flat', 'Calyx News Guard'):
        for f in sorted((LP / h).glob('*')):
            if f.is_file() and f.suffix.lower() in ('.mq5', '.ex5', '.md', '.ps1', '.bat', '.json'): put(f, D / 'helpers' / h / f.name)
    # installers
    for f in ('Ready for FTMO.bat', 'Ready-For-FTMO.ps1', 'Best 1-Step - FTMO 1-Step guard.bat', 'Best 1-Step - no guard.bat', 'Setup Best 1-Step (all in one).bat', 'Setup-Best1Step.ps1', 'README.md', 'build.py'):
        put(LP / 'Best 1-Step' / f, D / 'installers' / f)
    for f in ('Install-Best1Step-1Step.ps1', 'Account-Helpers.ps1', 'PACKAGE.json'): put(LP / 'Best 1-Step' / '1-Step' / f, D / 'installers' / 'guarded' / f)
    for f in ('Install-Portfolio.ps1', 'Installer-Helpers.ps1', 'Package.json', 'Checksums.json'): put(ng_dir / f, D / 'installers' / 'no guard' / f)
    for f in ('Calyx-InstallChoices.ps1', 'Calyx-SelectEAs.ps1'): put(LP / f, D / 'installers' / f)
    # simulation inputs / results (2026-12-22 owner: current 12-EA roster only, every result from 2020)
    sr = D / 'simulation results'
    put(BASE / CFG['stream'], sr / 'trade stream 12 EAs from 2020.json')
    if CFG.get('rs_stream'): put(BASE / CFG['rs_stream'], sr / 'trade stream with relative strength (removed) from 2020.json')
    names = dict(challenge='FTMO 1-Step challenge guarded.json', funded='FTMO 1-Step funded guarded 30-day rewards.json', challenge_noguard='FTMO 1-Step challenge no guard.json',
                 challenge_rs='with relative strength - challenge guarded.json', funded_rs='with relative strength - funded guarded 30-day rewards.json')
    for k, n in names.items():
        if k in CFG['guarded']: put(BASE / CFG['guarded'][k], sr / n)
    fp = BASE / 'Best 1-Step 2024 Path 2026-12-21'; dp = D / 'new account replay'
    for f in ('path.py', 'ten_k.py', 'hundred_k.py', 'fullpath_now.py', 'TEN_K.json', 'HUNDRED_K.json', 'NOGUARD_10K.json', 'NOGUARD_100K.json', 'FULLPATH_NOW.json'): put(fp / f, dp / f)
    st = D / 'study scripts'
    for sub, fs in (('Best 1-Step Add Donchian 2026-12-21', ('study.py', 'README.md', 'FREEZE_DISCLOSURE.json')), ('Best 1-Step Payout 30 Days 2026-12-21', ('study.py', 'FREEZE_DISCLOSURE.json')),
                    ('Best 1-Step Cut Under 50R 2026-12-21', ('study.py',)), ('Best 1-Step Add RS Donchian 2026-12-21', ('study.py', 'STREAMS.json')),
                    ('Best 1-Step 13 Since 2019 2026-12-15', ('build.py', 'sims.py', 'run.py'))):
        for f in fs: put(BASE / sub / f, st / clean(sub.split(' 2026')[0]) / f)
    di = BASE / 'Best 1-Step Nasdaq DI Off vs On 2026-12-22'; dd = D / 'DI filter check 2026-12-22'
    for f in ('run.py', 'run_uj.py', 'study.py', 'uj_profile.py', 'path10k.py', 'path10k_uj.py', 'STREAMS.json', 'UJ_PROFILE.json', 'UJ_DI.json', 'PATH_10K.json', 'PATH_10K_UJ.json', 'UJ_DI.png', 'N5_NOW_DI.png'):
        put(di / f, dd / f)
    # native MT5 runs behind the stream (current EAs only; the report uses their trades from 2020-01-01)
    nm = D / 'native MT5 runs'; s19 = BASE / 'Best 1-Step 13 Since 2019 2026-12-15' / 'native'
    keep = {e['slug'] for e in CFG['eas']}
    for sub in sorted(x for x in s19.iterdir() if x.is_dir()):
        if sub.name not in keep: excluded.append(f'native run {sub.name}: EA not in the profile'); continue
        for f in sorted(sub.iterdir()):
            if f.is_file(): put(f, nm / sub.name / f.name)
    dn = BASE / 'Donchian Scalper Raw 2026-12-20' / 'native' / 'nw-XAUUSD-MAIN-all'
    for f in sorted(dn.iterdir()):
        if f.is_file(): put(f, nm / 'donchian-scalper' / f.name)
    vw = BASE / 'XAU RSI VWAP Audit Fix Diff 2026-12-15'; dv = D / 'xau rsi vwap audit fix diff'
    for f in ('README.md', 'RESULTS.json', 'run.py'): put(vw / f, dv / f)
    sc = LP / 'Best 1-Step' / 'parity' / 'step-checks'
    for f in ('GuardHarness.mq5', 'step_checks.py', 'STEP_CHECKS.json', 'STEP_CHECKS_GUARD2.json', 'STEP_CHECKS_RUN1.json', 'step_checks.log', 'step_checks_run1.log'):
        if (sc / f).exists(): put(sc / f, D / 'guard tester checks' / f)
    for f in ('audit_fixes.py', 'gbql_stop.py', 'risk_preview.py', 'donchian.py', 'clear_comments.py', 'build.py'): put(LP / 'Best 1-Step' / f, D / 'build scripts' / f)
    # parity / sizing checks
    for f in sorted((LP / 'Best 1-Step' / 'parity').glob('*.json')):
        t = f.read_text(encoding='utf-8', errors='ignore')
        if re.search(r'3-way-gold|3 Way Gold|3WG|rel-strength|relative-strength|ALL8|uk100', t, re.I) and 'DONCHIAN' not in f.name.upper(): excluded.append(f'parity {f.name}: about EAs no longer in the profile'); continue
        put(f, D / 'parity checks' / f.name)
    # simulation engines (scripts that produced the numbers)
    # the guard replay engine guard_f13.py / guard_a.py load (MOMD / 'guard.py') and the no-guard engine (CoTrader audit step 8: they were missing)
    for f in sorted(set(engines(BASE / 'Best 1-Step Add Donchian 2026-12-21' / 'study.py') + engines(BASE / 'Best 1-Step Payout 30 Days 2026-12-21' / 'study.py') + engines(BASE / 'Best 1-Step Cut Under 50R 2026-12-21' / 'study.py')
                        + engines(BASE / 'Best 1-Step 2024 Path 2026-12-21' / 'path.py'))): put(f, D / 'simulation engines' / clean(f.parent.name.split(' 2026')[0] + ' - ' + f.name))
    put(BASE.parent / 'Calyx Research Pipeline' / 'robustness.py', D / 'simulation engines' / 'robustness.py')
    for f in ('build_book.py', 'book.json'): put(HERE / f, D / 'report generator' / f)
    for f in [HERE / 'rules' / '_profile.md', HERE / 'rules' / '_guard.md'] + [HERE / e['rules'] for e in CFG['eas']]: put(f, D / 'report generator' / 'rules' / f.name)
    (AUDIT / 'README.md').write_text(f"""# Best 1-Step profile: audit files

Start with **{CFG['pdf_name']}** (the report). Everything it shows comes from the files here.

## This version
- Profile BEST1STEP-20261221-DONCHIAN-12EA: 12 EAs, the same in the challenge and once funded, for FTMO 1-Step (guarded build) and own accounts (no-guard build).
- New in this version: **Gold Donchian Scalper** (XAUUSD M1, folder `EAs/12 Gold Donchian Scalper`). It replaced 3 Way Gold, which is not installed any more and is not in this pack.
- Nasdaq 5M and USDJPY London run with their DI filters ON (re-checked 2026-12-22 in `data/DI filter check 2026-12-22/`).
- Every result uses trades from **2020-01-01** to 2026-12-14. Funded results pay the first reward after 30 days and then every 30 days.
- Questions for the reviewer are at the end of the report.

## EAs (one folder each)
| # | EA | Chart | Magic | Phase | Trades from 2020 |
|---|---|---|---|---|---|
{chr(10).join(rows)}

Each EA folder holds:
- `guarded/`: the prop-account build (FTMO 1-Step guard compiled in): wrapper source, the strategy source it includes, the shared guard files, compiled EX5, settings (.set), compile log.
- `no guard/`: the own-account build (0.5% of the current balance per trade): same layout.
- `original/`: the tested research version the build starts from (where one exists).
- `results/`: `trades.csv` (every trade from 2020-01-01, 1R = planned loss to the initial stop), `stats.json` (per window and per year), `equity.png`.

## data/
- `simulation results/`: the combined trade stream from 2020 and the FTMO 1-Step results used in the report (guarded challenge, guarded funded with 30-day rewards, no-guard challenge, and the Relative Strength comparison).
- `new account replay/`: a new FTMO account started on every weekday from 2020 ($10k and $100k, with and without the guard).
- `native MT5 runs/`: the strategy-tester runs behind the trade stream (report, trades, journal, inputs per EA). The runs start earlier for indicator history; the report uses only their trades from 2020-01-01.
- `DI filter check 2026-12-22/`: Nasdaq 5M and USDJPY London with DI ON vs OFF.
- `guard and sizing/`, `helpers/`, `installers/`: FTMO 1-Step guard, order layer, no-opposite rule, no-guard sizing, Weekend Flat and News Guard helpers, install scripts.
- `parity checks/`, `guard tester checks/`: tester comparisons of each profile build against its research version, and the guard harness checks.
- `simulation engines/`, `study scripts/`, `build scripts/`, `report generator/`: the scripts that produced the numbers, the builds and this report.
- `xau rsi vwap audit fix diff/`: before / after the H10 fix of XAU RSI VWAP.

`MANIFEST.json` = SHA-256 of every file. `EXCLUDED.txt` = what was left out and why.
Research only: backtests and simulations, not a forecast and not investment advice.
""", encoding='utf-8')
    (AUDIT / 'MANIFEST.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    (AUDIT / 'EXCLUDED.txt').write_text('\n'.join(excluded) + '\n', encoding='utf-8')
    bad = [str(p_) for p_ in AUDIT.rglob('*') if re.search(r'bm', p_.name, re.I)]
    print('audit', AUDIT, len(manifest), 'files; excluded', len(excluded), '; names with bm:', bad)


if __name__ == '__main__':
    main()
