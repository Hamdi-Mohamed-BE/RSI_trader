"""2026-12-30 clean-up (owner: "move into studies/"): move every dated research study folder of BM Trading Robust Sets 2026-08-04 into
BM Trading Robust Sets 2026-08-04/studies/ and rewrite the paths that pointed at them, so installers, website, builders and old research scripts keep working.

Rules (text files only: py ps1 psm1 bat cmd mq5 mqh json gitignore sh txt md; encoding / BOM / line endings preserved):
  R1  any file:            "...BM Trading Robust Sets 2026-08-04<sep><study>"  ->  "...BM Trading Robust Sets 2026-08-04<sep>studies<sep><study>"
  R1b study files only:    a literal that ENDS with "BM Trading Robust Sets 2026-08-04" (absolute research root) gets "<sep>studies" appended, so
                           ROOT / '<study>' and ROOT / '../_00 Live profiles' both stay right
  R2  study files only:    a relative path that leaves the study tree towards a non-study item (UP names: research-level product folders, AAA EAs
                           level, repo root) gets one more "..":  '_00 Live profiles/...'  ->  '../_00 Live profiles/...',  '..\\..\\_Shared' -> '..\\..\\..\\_Shared'
  R3  non-study files:     a relative path that reaches a study from the research root gets "studies<sep>":  / 'X 2026-..'  ->  / 'studies/X 2026-..',
                           '..\\..\\X 2026-..\\a'  ->  '..\\..\\studies\\X 2026-..\\a',  'X 2026-..\\a.set' -> 'studies\\X 2026-..\\a.set'
Markdown gets R1 only. python cleanup_move_studies.py plan | apply"""
import json, os, re, shutil, sys
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; BMN = 'BM Trading Robust Sets 2026-08-04'; BM = ROOT / 'AAA EAs' / BMN; ST = BM / 'studies'
DATED = re.compile(r' (19|20)\d{2}-\d{2}-\d{2}( |$)')
STUDIES = sorted([n for n in os.listdir(BM) if (BM / n).is_dir() and DATED.search(n)], key=len, reverse=True)
GENERIC = ('README.md', 'CLAUDE.md', 'Charts', 'Reports', 'Sets', 'Diagnostics', 'package', 'Sources', 'Experts', 'EA', 'tmp')
UP_BM = sorted([n for n in os.listdir(BM) if not DATED.search(n) and n != 'studies' and n not in GENERIC and len(n) >= 4], key=len, reverse=True)   # siblings of the studies before the move
UP_HI = sorted([n for n in set(os.listdir(ROOT / 'AAA EAs')) | set(os.listdir(ROOT)) if n not in GENERIC and n != BMN and len(n) >= 4], key=len, reverse=True)   # AAA EAs / repo level
UP = UP_BM + UP_HI
EXT = {'.py', '.ps1', '.psm1', '.bat', '.cmd', '.mq5', '.mqh', '.json', '.sh', '.txt', '.md', '.gitignore'}
SKIP_DIRS = {'.git', 'node_modules', '.venv', 'venv', '__pycache__', '_Backtests'}
S_ALT = '|'.join(re.escape(s) for s in STUDIES); U_ALT = '|'.join(re.escape(u) for u in UP); SEP = r'(?:\\\\|\\|/)'
R1 = re.compile(r'(' + re.escape(BMN) + r')(' + SEP + r')(?=(?:' + S_ALT + r')(?:' + SEP + r'|["\'`\s,)\]}]|$))')
R1B = re.compile(r'(' + re.escape(BMN) + r')(?=["\'])')
B_ALT = '|'.join(re.escape(u) for u in UP_BM); HI_ALT = '|'.join(re.escape(u) for u in UP_HI)
R2_START = re.compile(r'(["\'])(?=(?:' + B_ALT + r')(?:' + SEP + r'|["\']))')
R2_HI = re.compile(r'(\.parents?\b[^\n"\']*?/\s*)(["\'])(?=(?:' + HI_ALT + r')(?:' + SEP + r'|["\']))')   # only after a .parent / .parents[k] chain on the same line
R2_CHAIN = re.compile(r'((?:\.\.' + SEP + r')+)(?=(?:' + U_ALT + r')(?:' + SEP + r'|["\']))')
R3_START = re.compile(r'(["\'])(?=(?:' + S_ALT + r')(?:' + SEP + r'|["\']))')
R3_CHAIN = re.compile(r'((?:\.\.' + SEP + r')+)(?=(?:' + S_ALT + r')(?:' + SEP + r'|["\']))')


def read(p):
    b = p.read_bytes()
    for enc, bom in (('utf-16', b'\xff\xfe'), ('utf-16', b'\xfe\xff'), ('utf-8-sig', b'\xef\xbb\xbf')):
        if b.startswith(bom): return b.decode(enc), enc
    try: return b.decode('utf-8'), 'utf-8'
    except UnicodeDecodeError: return None, None


def sepof(chain): return '\\\\' if '\\\\' in chain else ('\\' if '\\' in chain else '/')


def rewrite(text, in_study, is_md):
    c = Counter()
    def r1(m): c['R1'] += 1; return m.group(1) + m.group(2) + 'studies' + m.group(2)
    text = R1.sub(r1, text)
    if is_md: return text, c
    if in_study:
        def r1b(m): c['R1b'] += 1; return m.group(1) + '/studies'
        text = R1B.sub(r1b, text)
        def r2s(m): c['R2'] += 1; return m.group(1) + '../'
        def r2c(m): c['R2'] += 1; s = sepof(m.group(1)); return m.group(1) + '..' + s
        def r2h(m): c['R2hi'] += 1; return m.group(1) + m.group(2) + '../'
        text = R2_CHAIN.sub(r2c, text); text = R2_START.sub(r2s, text); text = R2_HI.sub(r2h, text)
    else:
        def r3s(m): c['R3'] += 1; return m.group(1) + 'studies/'
        def r3c(m): c['R3'] += 1; s = sepof(m.group(1)); return m.group(1) + 'studies' + s
        text = R3_CHAIN.sub(r3c, text); text = R3_START.sub(r3s, text)
    return text, c


def files():
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS and not d.startswith('.') and 'native' not in d.lower() and 'INVALID' not in d]
        for f in fns:
            p = Path(dp) / f
            if p.suffix.lower() in EXT or f == '.gitignore': yield p


if __name__ == '__main__':
    mode = sys.argv[1]; tot = Counter(); changed = []; samples = {}
    print(len(STUDIES), 'studies,', len(UP), 'up-names')
    for p in files():
        if p.stat().st_size > 30_000_000: continue
        text, enc = read(p)
        if text is None or not (BMN in text or any(x in text for x in STUDIES) or any(x in text for x in UP)): continue
        rel = p.relative_to(BM).parts if BM in p.parents else None
        in_study = bool(rel) and rel[0] in STUDIES
        new, c = rewrite(text, in_study, p.suffix.lower() == '.md')
        if new != text:
            tot.update(c); changed.append(str(p.relative_to(ROOT)))
            for k in c: samples.setdefault(k, []).append(str(p.relative_to(ROOT))) if len(samples.get(k, [])) < 4 else None
            if mode == 'apply':
                nl = '\r\n' if '\r\n' in text else None
                p.write_bytes((new.encode('utf-16') if enc == 'utf-16' else (new.encode('utf-8-sig') if enc == 'utf-8-sig' else new.encode('utf-8'))))
    print('rewrites', dict(tot), 'files', len(changed)); print(json.dumps(samples, indent=1))
    (ROOT / 'AAA EAs' / BMN / '_00 Live profiles' / f'cleanup_move_studies.{mode}.json').write_text(json.dumps(dict(totals=tot, files=changed), indent=1), encoding='utf-8')
    if mode == 'apply':
        ST.mkdir(exist_ok=True)
        for s in STUDIES: shutil.move(str(BM / s), str(ST / s))
        print('moved', len(STUDIES), 'studies into', ST)
