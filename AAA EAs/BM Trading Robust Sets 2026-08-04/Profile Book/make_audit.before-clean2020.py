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
    # simulation inputs / results
    for k in ('stream', 'single_results', 'live_replay'): put(BASE / CFG[k], D / 'simulation results' / Path(CFG[k]).name)
    if CFG.get('rs_stream'): put(BASE / CFG['rs_stream'], D / 'simulation results' / ('with relative strength ' + Path(CFG['rs_stream']).name))   # 2026-12-15 RS removed
    for k in ('challenge', 'funded', 'challenge_noguard', 'challenge_frozen', 'funded_frozen', 'challenge_rs', 'funded_rs', 'funded_no_rs'):   # 2026-12-15: keys present in book.json only
        if k in CFG['guarded']: put(BASE / CFG['guarded'][k], D / 'simulation results' / Path(CFG['guarded'][k]).name)
    fin = BASE / 'Best 1-Step Final 13 2026-12-08'
    for k in ('f13', 'f14', 'f13_cost', 'f14_cost'): put(BASE / CFG['noguard'][k], D / 'simulation results' / ('no guard ' + Path(CFG['noguard'][k]).name))
    for f in ('INPUTS-F13.json', 'INPUTS-F14.json', 'FREEZE_DISCLOSURE.json'): put(fin / f, D / 'simulation results' / ('final 13 2026-12-08 ' + f))   # 2026-12-15: name clash with the since-2019 INPUTS-F13.json
    # 2026-12-11 CoTrader audit step 8: corrected streams + the scripts that rebuild them
    fix = BASE / 'Best 1-Step Audit Fixes 2026-12-11'
    for f in ('INPUTS-A12.json', 'INPUTS-A13.json', 'CHECK.json', 'RESULTS.md', 'streams.py', 'guard_a.py', 'native.py', 'NATIVE_PLAN.json', 'RUN_STATUS.json'): put(fix / f, D / 'simulation results' / 'audit fixes' / f)
    # 2026-12-14 audit 2: with / without the guard (current-balance risk), tester checks of the fixes, charts
    a2 = D / 'audit 2 results'
    for f in ('curves.py', 'audit2.py', 'CURVES.json', 'AUDIT2_RESULTS.json', 'compare.py', 'guard_a.py'): put(fix / f, a2 / f)
    for f in sorted((BASE / CFG['out_dir'] / 'charts').glob('audit2_*.png')): put(f, a2 / 'charts' / f.name)
    up = D / 'update 2026-12-15 results'; cand = BASE / 'Best 1-Step Add Candidates 2026-12-14'   # DI ON default, roster cuts, add-on screen
    for f in ('UPDATE_RESULTS.json', 'TABLE.json', 'TABLE.md', 'LANES.json', 'RESULTS.md', 'study.py', 'table.py', 'combo.py', 'nog.py', 'curves_all.py', 'update.py'): put(cand / f, up / f)
    for f in sorted(cand.glob('F1[PF]-*.json')) + sorted(cand.glob('CURVES-*.json')): put(f, up / 'sims' / f.name)
    for sub in ('Best 1-Step Nasdaq DI ON 2026-12-14', 'Best 1-Step Roster Cut 2026-12-14'):
        for f in sorted((BASE / sub).glob('*')):
            if f.is_file() and not f.name.startswith('INPUTS-'): put(f, up / sub / f.name)
    for f in sorted((BASE / CFG['out_dir'] / 'charts').glob('update_*.png')): put(f, up / 'charts' / f.name)
    s19 = BASE / 'Best 1-Step 13 Since 2019 2026-12-15'; d19 = D / 'since 2019 results'   # 2026-12-15 revert: 13-EA native runs 2019 -> now + FTMO sims
    put(BASE / 'Best 1-Step Since 2019 2026-12-15' / 'export_bars.py', d19 / 'export_bars.py')
    for f in ('run.py', 'build.py', 'sims.py', 'LANES.json'): put(s19 / f, d19 / f)
    for f in sorted(s19.glob('F1[PF]-*.json')): put(f, d19 / 'sims' / f.name)
    for sub in sorted(x for x in (s19 / 'native').iterdir() if x.is_dir()):
        for f in sorted(sub.iterdir()):
            if f.is_file(): put(f, d19 / 'native MT5 runs' / sub.name / f.name)
    cur = D / 'current build results 2026-12-22'   # 2026-12-22: Donchian build, data from 2020, 30-day rewards
    for sub, pats in (('Best 1-Step Add Donchian 2026-12-21', ('README.md', 'study.py', 'control.py', 'table.py', 'RESULTS.json', 'FREEZE_DISCLOSURE.json', 'F1P-S_3WG-0.50.json', 'F1F-S_3WG-0.50-REINSTALL.json', 'F1P-N3WG-0.50.json', 'F1F-N3WG-0.50-REINSTALL.json')),
                      ('Best 1-Step Payout 30 Days 2026-12-21', ('study.py', 'FREEZE_DISCLOSURE.json', 'F1F-CUR-0.50-REINSTALL.json')),
                      ('Best 1-Step Cut Under 50R 2026-12-21', ('study.py', 'F1P-CURNG-0.50.json')),
                      ('Best 1-Step Add RS Donchian 2026-12-21', ('study.py', 'STREAMS.json', 'F1P-CURRS-0.50.json', 'F1P-CURRSNG-0.50.json', 'F1F-CURRS-0.50-REINSTALL.json')),
                      ('Best 1-Step 2024 Path 2026-12-21', ('path.py', 'ten_k.py', 'hundred_k.py', 'fullpath_now.py', 'compare10k.py', 'TEN_K.json', 'HUNDRED_K.json', 'NOGUARD_10K.json', 'NOGUARD_100K.json', 'FULLPATH_NOW.json', 'COMPARE_10K.json')),
                      ('Best 1-Step Nasdaq DI Off vs On 2026-12-22', ('run.py', 'run_uj.py', 'study.py', 'uj_profile.py', 'path10k.py', 'path10k_uj.py', 'STREAMS.json', 'UJ_PROFILE.json', 'UJ_DI.json', 'VERSIONS.json', 'PATH_10K.json', 'PATH_10K_UJ.json', 'UJ_DI.png', 'N5_NOW_DI.png'))):
        for f in pats:
            if (BASE / sub / f).exists(): put(BASE / sub / f, cur / sub / f)
            else: excluded.append(f'{sub}/{f}: not present when the pack was built')
    dn = BASE / 'Donchian Scalper Raw 2026-12-20' / 'native' / 'nw-XAUUSD-MAIN-all'
    for f in sorted(dn.iterdir()):
        if f.is_file(): put(f, cur / 'native MT5 run Gold Donchian Scalper' / f.name)
    vw = BASE / 'XAU RSI VWAP Audit Fix Diff 2026-12-15'; dv = D / 'xau rsi vwap audit fix diff'   # 2026-12-15: before / after audit fix H10
    for f in ('README.md', 'RESULTS.json', 'run.py', 'EA/Sources/rsi/Calyx RSI VWAP Audit Diff Research.mq5', 'EA/Sources/rsi/src_6f70cb4a7f2f.mqh'): put(vw / f, dv / Path(f).name)
    for sub in sorted(x for x in (vw / 'native').iterdir() if x.is_dir()):
        for f in sorted(sub.iterdir()):
            if f.is_file(): put(f, dv / 'native MT5 runs' / sub.name / f.name)
    sc = LP / 'Best 1-Step' / 'parity' / 'step-checks'
    for f in ('GuardHarness.mq5', 'step_checks.py', 'STEP_CHECKS.json', 'STEP_CHECKS_GUARD2.json', 'STEP_CHECKS_RUN1.json', 'step_checks.log', 'step_checks_run1.log'):
        if (sc / f).exists(): put(sc / f, a2 / 'tester checks' / f)
    for f in ('audit_fixes.py', 'gbql_stop.py', 'risk_preview.py', 'build.py'): put(LP / 'Best 1-Step' / f, a2 / 'build scripts' / f)
    # parity / sizing checks
    for f in sorted((LP / 'Best 1-Step' / 'parity').glob('*.json')): put(f, D / 'parity checks' / f.name)
    # simulation engines (scripts that produced the numbers)
    # the guard replay engine guard_f13.py / guard_a.py load (MOMD / 'guard.py') and the no-guard engine (CoTrader audit step 8: they were missing)
    for f in engines(fin / 'guard_f13.py') + engines(BASE / 'Best 1-Step Add Morning Momentum 2026-12-04' / 'guard.py') + engines(BASE / 'Multi Firm Funded 2026-11-17' / 'sim_crb.py'): put(f, D / 'simulation engines' / f.name)
    put(BASE.parent / 'Calyx Research Pipeline' / 'robustness.py', D / 'simulation engines' / 'robustness.py')
    for f in ('build_book.py', 'book.json'): put(HERE / f, D / 'report generator' / f)
    for f in sorted((HERE / 'rules').glob('*.md')): put(f, D / 'report generator' / 'rules' / f.name)
    (AUDIT / 'README.md').write_text(f"""# Best 1-Step profile: audit files

Start with **{CFG['pdf_name']}** (the report). Everything it shows comes from the files here.

## New: Donchian build, all results from 2020 (2026-12-22)
- Profile = BEST1STEP-20261221-DONCHIAN-12EA: Gold Donchian Scalper replaced 3 Way Gold in both builds (guarded FTMO and no guard). Nasdaq 5M and USDJPY London DI filters ON (re-checked 2026-12-22: OFF is worse on FTMO).
- The report's numbers, per-EA trades and year tables now use the trades from 2020-01-01 to 2026-12-14 (`simulation results/INPUTS-S_3WG.json`). Funded results pay the first reward after 30 days and then every 30 days.
- `data/current build results 2026-12-22/`: the FTMO challenge / funded sims of the current build, the no-guard challenge, Relative Strength re-check, the account-path replays ($10k / $100k, with and without the guard), the DI ON vs OFF studies and the native MT5 run of the Gold Donchian Scalper.
- Sections that still show an earlier roster or earlier data are labelled as such in the report.

## 13-EA version restored + since-2019 rebuild (2026-12-15)
- The profile is back to the 13-EA version of 2026-12-15 00:09 (challenge 12 EAs, Relative Strength funded only), Nasdaq 5M DI filter ON by default. The 19-EA "all 8" test build was withdrawn; its evidence stays in `data/update 2026-12-15 results/`.
- Every EA re-run natively in MT5 from 2019-01-01 to 2026-12-14 (installed no-guard package, Model 4, $100k, 0.5%): `data/since 2019 results/native MT5 runs/` (report, trades, journal, inputs per EA).
- The report's numbers, per-EA trades and year tables now come from these runs (`simulation results/INPUTS-F13.json`); FTMO sims replay the guard as installed, plus the old guard model as a check (`since 2019 results/sims/`).
- Questions for the reviewer are at the end of the report.

## New in audit 2 (2026-12-14)
- All CoTrader fixes (steps 1-8) built into both packages, plus the Gold Breakout QL rejected-entry retry (step 7) and one guard bug found by the tester checks (H3: trailing high-water mark after a reward).
- Risk is now 0.5% of the CURRENT balance per trade in BOTH builds (guarded: per-trade, 2.5% open-risk and per-symbol caps scale with the balance; FTMO limits stay % of the account size).
- `data/update 2026-12-15 results/`: Nasdaq DI ON default, roster cuts (11 / 9 EAs), every website / research EA added alone, sets of the 8 that passed (FTMO 1-Step with and without the guard, funded), 5-year backtests of every version, correlation (UPDATE_RESULTS.json; replay streams are not included, rebuild them with study.py / combo.py `build`).
- `data/audit 2 results/`: the with / without guard replay (CURVES.json, AUDIT2_RESULTS.json, scripts, charts) and `tester checks/` (harness EA, script, logs; 21/21 PASS on the final run, first run kept).
- Report section "Profile results with and without the guard" (best / worst days, equity charts, equity of every EA, tester checks).

## EAs (one folder each)
| # | EA | Chart | Magic | Phase | Trades in results |
|---|---|---|---|---|---|
{chr(10).join(rows)}

Each EA folder holds:
- `guarded/`: the prop-account build (FTMO 1-Step guard compiled in): wrapper source, the strategy source it includes, the shared guard files, compiled EX5, settings (.set), compile log.
- `no guard/`: the own-account build (0.5% of the current balance per trade): same layout.
- `original/`: the tested research version the build starts from (where one exists; older EAs start from the production source shown in `guarded/`).
- `results/`: `trades.csv` (every trade in the 2020-2026 tester ledger, 1R = planned loss to the initial stop), `stats.json` (per window and per year), `equity.png`.

## data/
- `guard and sizing/`: FTMO 1-Step guard, order layer, no-opposite rule, no-guard risk sizing.
- `helpers/`: Weekend Flat and News Guard helper EAs.
- `installers/`: install scripts for both versions (validated offline; they ask for confirmation before touching MT5).
- `simulation results/`: the combined trade stream and the FTMO challenge / funded results used in the report (13 EAs and 13 + Relative Strength).
- `parity checks/`: tester comparisons of each profile build against its tested research version, and the $104k sizing check.
- `simulation engines/`: the Python scripts that replay the guard and the FTMO rules.
- `report generator/`: the report builder and the rules pages (every [Input=value] in a rules page is checked against the installed settings).

`MANIFEST.json` = SHA-256 of every file. `EXCLUDED.txt` = what was left out and why.
Research only: backtests and simulations, not a forecast and not investment advice.
""", encoding='utf-8')
    (AUDIT / 'MANIFEST.json').write_text(json.dumps(manifest, indent=1), encoding='utf-8')
    (AUDIT / 'EXCLUDED.txt').write_text('\n'.join(excluded) + '\n', encoding='utf-8')
    bad = [str(p_) for p_ in AUDIT.rglob('*') if re.search(r'bm', p_.name, re.I)]
    print('audit', AUDIT, len(manifest), 'files; excluded', len(excluded), '; names with bm:', bad)


if __name__ == '__main__':
    main()
