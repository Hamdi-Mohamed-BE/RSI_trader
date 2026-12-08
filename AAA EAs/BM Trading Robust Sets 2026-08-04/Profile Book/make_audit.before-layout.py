"""Refresh the reviewer folder (book.json 'audit_dir', default C:/Users/hama101/Desktop/audit).

Layout
  audit/README.md                      what is where, how to rebuild
  audit/<profile book>.pdf             the PDF (copy)
  audit/MANIFEST.json                  sha256 + size of every file copied
  audit/EXCLUDED.txt                   what was left out and why
  audit/repo/AAA EAs/...               the files, at their real relative paths (so the scripts' relative imports still work):
      - Profile Book (generator, rules pages, config)
      - the profile package (_00 Live profiles/<profile>, Packages/<no-guard package>, helpers, shared installer scripts)
      - evidence studies listed in book.json + the simulation engines they load (traced from the scripts)
      - Calyx Research Pipeline (robustness, data split, pipeline rules)

Left out: backups (before*, *.before*), native tester dumps (native*/ except parity reports), Monte Carlo .npy caches,
account state / session / .env / credential files, client/owner folders, files > 40 MB. A text scan for secret-looking
lines removes any hit and lists it in EXCLUDED.txt.
Run: uv run python make_audit.py   (run build_book.py first; 'Make Book.bat' does both)."""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; BASE = HERE.parent; EAS = BASE.parent        # .../AAA EAs
CFG = json.loads((HERE / 'book.json').read_text(encoding='utf-8'))
AUDIT = Path(CFG['audit_dir']); REPO = AUDIT / 'repo' / 'AAA EAs'
MAX = 40 * 1024 * 1024
SKIP_DIR = re.compile(r'^(before.*|native.*|__pycache__|\.git|preview|logs?|state|cache|tmp)$', re.I)
KEEP_NATIVE_UNDER = ('parity',)                       # native parity reports are evidence
SKIP_FILE = re.compile(r'(^build\.seven\.py$|^before|\.before[-.]|\.npy$|\.pyc$|^\.env|\.env$|credential|secret|\.session|\.lock$|^~\$|telegram-user)', re.I)
SECRET = re.compile(r'(api[_-]?hash|api[_-]?id\s*=\s*\d|bot[_-]?token|password\s*[=:]\s*\S|TELEGRAM_[A-Z_]+\s*=\s*\S|BEGIN (RSA|OPENSSH) PRIVATE)', re.I)
TEXT = {'.md', '.json', '.py', '.ps1', '.bat', '.mq5', '.mqh', '.set', '.txt', '.csv', '.log', '.ini', '.html', '.sh', '.yml', '.yaml'}
copied, excluded = {}, []


def rel(p: Path) -> Path:
    return p.resolve().relative_to(EAS)


def ok_dir(d: Path) -> bool:
    for part in rel(d).parts:
        if SKIP_DIR.match(part) and not (part.lower().startswith('native') and any(k in rel(d).parts for k in KEEP_NATIVE_UNDER)):
            return False
        if part.lower() in ('_owner', 'clients'):
            return False
    return True


def add_file(p: Path, why: str):
    p = p.resolve()
    if not p.is_file() or p in copied: return
    if SKIP_FILE.search(p.name): excluded.append(f'{rel(p)}  (name rule)'); return
    if not ok_dir(p.parent): excluded.append(f'{rel(p)}  (folder rule)'); return
    if p.stat().st_size > MAX: excluded.append(f'{rel(p)}  (> 40 MB)'); return
    if p.suffix.lower() in TEXT:
        try:
            txt = p.read_text(encoding='utf-8', errors='ignore')
        except OSError:
            txt = ''
        if p.suffix.lower() != '.set' and SECRET.search(txt) and 'Profile Book' not in str(p):
            hit = SECRET.search(txt).group(0)[:20]
            excluded.append(f'{rel(p)}  (secret-looking text: "{hit}...")'); return
    dst = REPO / rel(p); dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, dst); copied[p] = why
    if p.suffix.lower() in TEXT | {'.htm', '.xml'}:
        redact(dst)


def add_tree(d: Path, why: str, top_only: bool = False, max_file: int | None = None):
    d = d.resolve()
    if d.is_file(): add_file(d, why); return
    if not d.exists(): excluded.append(f'{d}  (MISSING, listed in book.json)'); return
    it = d.iterdir() if top_only else d.rglob('*')
    for p in it:
        if p.is_file() and (max_file is None or p.stat().st_size <= max_file):
            add_file(p, why)
        elif p.is_file():
            excluded.append(f'{rel(p)}  (large study file, not needed for the book)')


LOGIN = re.compile(r'((?:"?\b(?:login|account_login|Login|LOGIN)\b"?\s*[:=]\s*"?))(\d{6,})')
FAKE = {'12345678', '123456', '998877'}
REDACTED = []
SEEN = set()


def redact_all():
    """Second pass: every login number seen anywhere is removed from every copied file (any encoding)."""
    for dst in REPO.rglob('*'):
        if not dst.is_file() or dst.stat().st_size > MAX: continue
        raw = dst.read_bytes(); new = raw
        for n in SEEN:
            for enc in ('ascii', 'utf-16-le'):
                new = new.replace(n.encode(enc), ('X' * len(n)).encode(enc))   # same length: safe in any file type
        if new != raw:
            dst.write_bytes(new); REDACTED.append(str(dst.relative_to(REPO)))


def redact(dst: Path):
    """Account login numbers are private account telemetry: replaced in the COPY only (originals untouched)."""
    raw = dst.read_bytes()
    enc = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8'
    try:
        txt = raw.decode(enc)
    except UnicodeDecodeError:
        return
    for m in LOGIN.finditer(txt):
        if m.group(2) not in FAKE: SEEN.add(m.group(2))
    new = LOGIN.sub(lambda m: m.group(0) if m.group(2) in FAKE else m.group(1) + 'REDACTED', txt)
    if new != txt:
        dst.write_bytes(new.encode(enc)); REDACTED.append(str(dst.relative_to(REPO)))


PY_LIT = re.compile(r"'([^'\n]+\.py)'")


def trace(py: Path, seen: set):
    """Add a script and every engine script it loads by path (string literals ending in .py)."""
    py = py.resolve()
    if py in seen or not py.exists(): return
    seen.add(py); add_file(py, 'engine')
    for lit in PY_LIT.findall(py.read_text(encoding='utf-8', errors='ignore')):
        cands = [BASE / lit, EAS / lit, py.parent / lit] if '/' in lit else [py.parent / lit] + list(BASE.glob(f'*/{lit}'))
        for c in cands:
            if c.exists() and c.suffix == '.py': trace(c, seen)


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, 'rb') as fh:
        for b in iter(lambda: fh.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def main():
    if AUDIT.exists() and (AUDIT / 'repo').exists():
        shutil.rmtree(AUDIT / 'repo')            # only the folder this script itself creates
    AUDIT.mkdir(parents=True, exist_ok=True)
    lp = BASE / '_00 Live profiles'; prof = BASE / CFG['profile_folder']

    # 1. book
    add_tree(HERE, 'profile book')
    # 2. profile package + helpers + shared installer scripts
    add_tree(prof, 'profile package')
    for name in ('Calyx Weekend Flat', 'Calyx News Guard', 'Calyx No Opposite', 'Calyx-InstallChoices.ps1', 'Calyx-SelectEAs.ps1'):
        add_tree(lp / name, 'profile helper')
    for bat in prof.glob('*.ps1'):
        for m in re.findall(r"Packages[\\/]+([\w .-]+)", bat.read_text(encoding='utf-8', errors='ignore')):
            add_tree(lp / 'Packages' / m.strip(), 'no-guard package')
    # 3. evidence
    ev = set()
    for e in CFG['eas']:
        for x in e.get('evidence', []): ev.add(x)
    for x in (CFG['stream'], CFG['single_results'], CFG['guarded']['challenge'], CFG['guarded']['funded'], CFG['live_replay']):
        ev.add(x)
    for x in CFG.get('audit_extra', []): ev.add(x)
    seen = set()
    for x in sorted(ev):
        p = BASE / x
        folder = p.parent if p.is_file() else p
        add_file(p, 'evidence') if p.is_file() else None
        add_tree(folder, 'evidence', top_only=True, max_file=5 * 1024 * 1024)
        for py in folder.glob('*.py'): trace(py, seen)
    add_file(BASE / CFG['stream'], 'evidence: profile trade stream')
    # 4. pipeline
    add_tree(EAS / 'Calyx Research Pipeline', 'pipeline', top_only=True, max_file=5 * 1024 * 1024)
    for f in ('PIPELINE.md', 'OPTIMIZATION SEARCH SPACE.json', 'RESEARCH PLAN.md'):
        add_file(BASE / f, 'pipeline')

    redact_all()
    done = {str(rel(p)) for p in copied}
    excluded[:] = [x for x in excluded if x.split('  (')[0] not in done]
    pdf = BASE / CFG['out_dir'] / CFG['pdf_name']
    if pdf.exists(): shutil.copy2(pdf, AUDIT / pdf.name)
    man = {str(rel(p)).replace('\\', '/'): dict(sha256=sha(REPO / rel(p)), bytes=(REPO / rel(p)).stat().st_size, why=w) for p, w in sorted(copied.items())}
    (AUDIT / 'MANIFEST.json').write_text(json.dumps(dict(files=len(man), bytes=sum(v['bytes'] for v in man.values()), entries=man), indent=1), encoding='utf-8')
    (AUDIT / 'EXCLUDED.txt').write_text('\n'.join(sorted(set(excluded))) + '\n', encoding='utf-8')
    (AUDIT / 'REDACTED.txt').write_text('Account login numbers replaced by REDACTED in these copies:\n' + '\n'.join(sorted(REDACTED)) + '\n', encoding='utf-8')
    readme(pdf.name, man)
    print(f'audit: {len(man)} files, {sum(v["bytes"] for v in man.values()) / 1e6:.1f} MB, excluded {len(set(excluded))} -> {AUDIT}')
    for x in sorted(set(excluded)):
        if 'secret' in x: print('  EXCLUDED', x)


def readme(pdfname, man):
    pkg = json.loads((BASE / CFG['package_json']).read_text(encoding='utf-8'))
    prof = 'repo/AAA EAs/BM Trading Robust Sets 2026-08-04/' + CFG['profile_folder']
    lines = [f"# Review pack: {CFG['title']}", '',
             f"Package **{pkg['version']}**, {len(pkg['entries'])} EAs. {len(man)} files, sha256 of each in `MANIFEST.json`. Left out: see `EXCLUDED.txt`.",
             'MT5 account login numbers were masked with X in the copies listed in `REDACTED.txt` (tester configs, reports, scripts), so those few files hash differently from the originals. EX5 and SET files are unchanged.', '',
             '## Start here', f'1. `{pdfname}`: the whole profile. How each EA works, its rules as coded with the installed input values, 5-year results split',
             '   in-sample / validation / out-of-sample, Monte Carlo, the guard, and the guarded FTMO challenge / funded results.',
             f'2. `{prof}/README.md`: build history of the profile, every change with date and checks.',
             f'3. `{prof}/Ready for FTMO.bat` -> `Ready-For-FTMO.ps1`: the one-file installer the owner uses (asks Challenge / Funded, risk, NEW / CONTINUE).', '',
             '## Where things are (paths under `repo/AAA EAs/`, same layout as the owner\'s machine)',
             '| What | Path |', '|---|---|',
             f"| Guarded package: installed EX5, SET and the exact source code of every EA (wrapper `.mq5` + `src_*.mqh`), guard `CalyxFTMOGuard.mqh` | `BM Trading Robust Sets 2026-08-04/{CFG['package_dir']}` and `.../1-Step/` |",
             '| No-guard package | `BM Trading Robust Sets 2026-08-04/_00 Live profiles/Packages/Best1Step` |',
             '| Package builder (generates both packages from the research sources) | `.../Best 1-Step/build.py` |',
             '| Native parity tests (package EA = tested research EA) | `.../Best 1-Step/parity/` |',
             '| Helpers: weekend flat, news guard, no-opposite; shared installer questions | `.../_00 Live profiles/Calyx *`, `Calyx-InstallChoices.ps1`, `Calyx-SelectEAs.ps1` |',
             '| Profile book generator, rules pages, config | `BM Trading Robust Sets 2026-08-04/Profile Book/` |',
             '| Trade stream behind every table (all EAs, 2021-10 to 2026-10) | `BM Trading Robust Sets 2026-08-04/' + CFG['stream'] + '` |',
             '| Study reports per EA and the simulation engines | the study folders under `BM Trading Robust Sets 2026-08-04/` |',
             '| Research pipeline (gates, Monte Carlo code, data split) | `Calyx Research Pipeline/`, `BM Trading Robust Sets 2026-08-04/PIPELINE.md` |', '',
             '## Rebuild the PDF', '```', 'cd "repo/AAA EAs/BM Trading Robust Sets 2026-08-04/Profile Book"',
             'uv run --with reportlab --with matplotlib --with numpy python build_book.py', '```',
             'It reads the roster from the package, the rules from `rules/*.md`, the inputs from the package SET files, and compares every',
             '`[InpName=value]` written in the rules with the installed SET (result in `out/CHECKS.json`).', '',
             '## Evidence types (please keep them apart)',
             '- **Native MT5**: Strategy Tester runs (Model 4 / every tick unless stated). Ticks before 2026-01 are generated by MT5, not recorded.',
             '- **Python replay**: the native trade ledgers replayed under prop-firm rules and the guard rules (the guard refuses to run in the tester).',
             '- **Monte Carlo**: resampling of those trades. In-sample unless a table says otherwise; several EAs were chosen after the out-of-sample years had been seen.',
             '- Nothing here is a live-account record. Live account files, credentials and account telemetry are not included.']
    (AUDIT / 'README.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
