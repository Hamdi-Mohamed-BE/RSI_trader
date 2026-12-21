"""2026-12-21 owner: "FTMO challenge rules are different from funded rules? ... build better and different rules guard for each phase ... (for example we can hold over weekend
etc on the challenge phase) ... tell if that's worth it". FTMO pages read 2026-12-21 (RULES.md): weekend / >2 h break holding and the 2-minute news rule apply only to the
funded Standard FTMO Account; daily loss 3%, 10% EOD trailing max loss and the 50% best-day rule are the same in both 1-Step phases.
Test: the current Best 1-Step challenge roster (12 EAs, = INPUTS-C13S of Best 1-Step 13 Since 2019 2026-12-15) rebuilt WITHOUT the weekend / holiday flat
(frozen build.lane with a no-op flat calendar: trades keep their native exits; entries inside flat windows are kept). Parity first: the same builder with the real calendar
must reproduce INPUTS-C13S exactly (count + R per EA).
Profiles: CUR = C13S (weekend flat, as installed), HOLD = no weekend / holiday flat. FTMO 1-Step challenge only (funded must stay flat), $100k, 0.5% per EA, guard (as installed)
and no guard, frozen sims.py engines (MC 2,000).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" streams | sims [workers]"""
import importlib.util, json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; S13 = B / 'Best 1-Step 13 Since 2019 2026-12-15'


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


class NoFlat:
    @staticmethod
    def sym_class(sym): return 0
    @staticmethod
    def in_flat(t, cls): return False
    @staticmethod
    def first_flat(op, cl, cls): return None


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def streams():
    BD = load('b13', S13 / 'build.py'); BD.H = S13
    base = json.loads((S13 / 'INPUTS-C13S.json').read_text(encoding='utf-8')); t0 = base['year_begin_epoch']; eas = {c['ea'] for c in base['candidates']}
    W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BD.bars(); out = {'flat': [], 'hold': []}
    for key in BD.NAME:
        if not (S13 / 'native' / key / 'trades.json.gz').exists(): continue
        for tag, w in (('flat', W), ('hold', NoFlat)):
            cs, st, med = BD.lane(key, w, BR); out[tag] += [c for c in cs if c['ea'] in eas and c['op'] >= t0]
    def per(cs):
        d = defaultdict(lambda: [0, 0.0])
        for c in cs: d[c['ea']][0] += 1; d[c['ea']][1] += R(c)
        return {k: (v[0], round(v[1], 2)) for k, v in sorted(d.items())}
    pb, pf_, ph = per(base['candidates']), per(out['flat']), per(out['hold'])
    print('PARITY', 'PASS' if pb == pf_ else 'FAIL'); [print(f'{k:40s} base {pb.get(k)} flat {pf_.get(k)} hold {ph.get(k)}') for k in sorted(set(pb) | set(ph))]
    assert pb == pf_, 'parity failed'
    hold = sorted(out['hold'], key=lambda c: (c['op'], c['ea']))
    d = dict(base, candidates=hold, _note=base['_note'] + '; 2026-12-21 NO weekend / holiday flat (FTMO Phase Rules 2026-12-21/study.py)')
    (H / 'INPUTS-HOLD.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    (H / 'INPUTS-CUR.json').write_text(json.dumps(base, separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS.json').write_text(json.dumps(dict(parity='PASS', per_ea_flat=pb, per_ea_hold=ph), indent=1), encoding='utf-8')


def job(j):
    kind, name, risk = j; SM = load('s13', S13 / 'sims.py'); SM.H = H; SM.STREAM[name] = name.replace('NG', '')
    g, S, F1 = SM.engines(name); S.CANDIDATES[name]['risks'] = (risk,)
    F1.main(name, risk); return j


JOBS = [('ch', p, '0.50') for p in ('HOLD', 'HOLDNG')]


def sims(workers):
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(job, [j for j in JOBS if not (H / f'F1P-{j[1]}-{j[2]}.json').exists()]): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    {'streams': streams, 'sims': lambda: sims(int(sys.argv[2]) if len(sys.argv) > 2 else 2)}[sys.argv[1]]()
