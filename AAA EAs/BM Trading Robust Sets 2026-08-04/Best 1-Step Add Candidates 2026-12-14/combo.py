"""Combinations of the add-one CANDIDATES (TABLE.json) on the NEW default base = Nasdaq 5M DI ON, current roster minus US100 Selective ORB V3
(challenge: Best 1-Step Nasdaq DI ON 2026-12-14/INPUTS-A12_ON minus Selective; funded: INPUTS-A13_ON minus Selective, + Relative Strength funded only).
Sets fixed from the add-one ranking (MC pass <= 180 d first, then <= 60 d) BEFORE running them. Same engine (study.run). In-sample.
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" build | ch [workers] | fu [workers] names.."""
import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; DI = B / 'Best 1-Step Nasdaq DI ON 2026-12-14'
sys.path.insert(0, str(H)); import study as ST   # noqa: E402
SEL = 'us100-selective-orb-v3'
RANK = ['3-way-gold#930930100', 'xau-squeeze-momentum-standard', 'us100-month-end-flow', 'fomc-gold', 'us100-orb-new-york-m30', 'uk100-monday-dip', 'dmc-fresh-reaction-us100', 'orb-volume-profile']
SETS = {'N0': [], 'N3': RANK[:3], 'N4': RANK[:4], 'N5': RANK[:4] + ['uk100-monday-dip'], 'N5V': RANK[:4] + ['orb-volume-profile'], 'N8': RANK,
        'NOWN3': ['fomc-gold', 'turnaround-tuesday', 'orb-volume-profile']}


def lanes():
    out = {}; names = json.loads((H / 'LANES.json').read_text(encoding='utf-8'))['names']
    base_ids = {c['id'] for c in json.loads(ST.BASEF.read_text(encoding='utf-8'))['candidates']}
    for k, ea in names.items():
        p = H / f'INPUTS-X_{k}.json'
        if p.exists(): out[ea] = [c for c in json.loads(p.read_text(encoding='utf-8'))['candidates'] if c['id'] not in base_ids]
    return out


def build():
    L = lanes()
    for kind, roster in (('C', 'A12_ON'), ('F', 'A13_ON')):
        b = json.loads((DI / f'INPUTS-{roster}.json').read_text(encoding='utf-8')); meta = {k: v for k, v in b.items() if k != 'candidates'}
        core = [c for c in b['candidates'] if c['ea'] != SEL]
        for n, add in SETS.items():
            cs = core + [c for ea in add for c in L[ea]]
            (H / f'INPUTS-{kind}{n}.json').write_text(json.dumps(dict(meta, candidates=cs), separators=(',', ':')), encoding='utf-8'); print(kind + n, len(cs), len({c['ea'] for c in cs}))


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'build': build()
    elif a == 'ch': ST.go('ch', int(sys.argv[2]) if len(sys.argv) > 2 else 7, ['C' + n for n in SETS])
    elif a == 'fu': ST.go('fu', int(sys.argv[2]), sys.argv[3:])
