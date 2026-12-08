"""Owner 2026-12-08: "yes run the same 3 bots on ftmo" (ONB + Morning Momentum + Gold Breakout QL A, the best futures combo of `Ava Gold Topstep 2026-12-07/`).
Same engine and settings as `Best 1-Step Add Morning Momentum 2026-12-04/guard2.py` (guarded FTMO 1-Step $100k as built: floor buffer OFF, withdrawals accepted =
REINSTALL), stream = INPUTS-NEWNF.json of that study FILTERED to the three EAs (same CFD native ledgers, weekend / holiday flat applied, 2021-10-07 -> 2026-10-06).
Risks 0.50 / 0.75 / 1.00 per trade. Research only.  Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" [workers]"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; SRC = B / 'Best 1-Step Add Morning Momentum 2026-12-04'
KEEP = {'overnight-bias-orb', 'twin-mom', 'gold-breakout-ql-a'}
RISKS = ('0.50', '0.75', '1.00')
JOBS = [(k, r) for r in RISKS for k in ('ch', 'fu')]


def G():
    spec = importlib.util.spec_from_file_location('guard1', SRC / 'guard.py'); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    g.H = H; g.STREAMS = {'3B': H / 'INPUTS-3B.json'}; return g


def build():
    d = json.loads((SRC / 'INPUTS-NEWNF.json').read_text(encoding='utf-8')); rows = [c for c in d['candidates'] if c['ea'] in KEEP]
    assert {c['ea'] for c in rows} == KEEP
    txt = json.dumps(dict(d, candidates=rows), separators=(',', ':')); p = H / 'INPUTS-3B.json'
    if not p.exists() or p.read_text(encoding='utf-8') != txt: p.write_text(txt, encoding='utf-8')
    return len(rows)


def run(job):
    kind, r = job; g = G(); S, F1 = g.engines(); S.CANDIDATES['3B'] = dict(label='3B', guard=True, risks=RISKS, members=None); F1.FLOOR_BUFFER = -1.0
    if kind == 'ch': F1.main('3B', r)
    else: g.engines = lambda: (S, F1); g.funded('3B', r, 'REINSTALL')
    return job


if __name__ == '__main__':
    print('rows', build(), flush=True)
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for j in ex.map(run, JOBS): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
