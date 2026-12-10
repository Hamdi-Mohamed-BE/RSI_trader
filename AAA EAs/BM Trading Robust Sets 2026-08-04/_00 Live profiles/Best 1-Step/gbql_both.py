"""Owner 2026-12-10: "apply both sided on the breakout now and push it to all profiles". Gold Breakout QL InpSide 1 (long only) -> 0 (buy + sell stops).
Input-only change (no recompile): same EX5s; SET files + manifests + checksums updated; build.py GB_PICK so rebuilds keep it.
Evidence: ../../Gold Breakout Sides 2026-12-10/RESULTS.json. Backups in <profile>/before-gbqlboth/.  python gbql_both.py"""
import hashlib, json, shutil
from pathlib import Path

L = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731


def backup(p, root):
    d = root / 'before-gbqlboth' / p.relative_to(root); d.parent.mkdir(parents=True, exist_ok=True)
    if not d.exists(): shutil.copy2(p, d)


def fix_set(p, root):
    backup(p, root); b = p.read_bytes(); assert b.count(b'\r\nInpSide=1\r\n') == 1, p
    p.write_bytes(b.replace(b'\r\nInpSide=1\r\n', b'\r\nInpSide=0\r\n'))


def jload(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def jsave(p, d): p.write_text(json.dumps(d, indent=2) + '\n', encoding='utf-8')


def guarded(root, prefix):
    pk = root / 'PACKAGE.json'; backup(pk, root); d = jload(pk); e = next(x for x in d['entries'] if x['slug'] == 'gold-breakout-ql')
    sets = [root / sub / e['settings'] for sub in ('package', 'Sets') if (root / sub / e['settings']).exists()]; assert sets, root
    for s in sets: fix_set(s, root)
    assert len({sha(s) for s in sets}) == 1; new = sha(sets[0]); e['settings_sha'] = new; e['side'] = 'both (InpSide 0, 2026-12-10)'
    assert e['settings'] in d['files']; d['files'][e['settings']] = new; jsave(pk, d); print('guarded', root.name, e['settings'], new[:12])


def noguard(root):
    pk = root / 'Package.json'; ck = root / 'Checksums.json'; backup(pk, root); backup(ck, root); d = jload(pk); c = jload(ck)
    e = next(x for x in d['entries'] if x['key'] == 'gold-breakout-ql'); s = root / e['settings']; fix_set(s, root)
    assert e['inputs']['InpSide'] == '1'; e['inputs']['InpSide'] = '0'; jsave(pk, d)
    keys = [k for k in c if k.replace('\\', '/') == e['settings']]; assert len(keys) == 1, keys
    c[keys[0]] = sha(s); c['Package.json'] = sha(pk); jsave(ck, c); print('noguard', root.name, sha(s)[:12])


def main():
    b = L / 'Best 1-Step/build.py'; backup(b, L / 'Best 1-Step'); t = b.read_text(encoding='utf-8')
    a = "InpTrailMode='1', InpSide='1', InpD1Trend='true'"; assert t.count(a) == 1
    b.write_text(t.replace(a, "InpTrailMode='1', InpSide='0', InpD1Trend='true'"), encoding='utf-8')
    guarded(L / 'Best 1-Step/1-Step', 'B1O'); guarded(L / 'Good Health/1-Step', 'GHO')
    noguard(L / 'Packages/Best1Step'); noguard(L / 'Good Health/No guard')


if __name__ == '__main__':
    main()
