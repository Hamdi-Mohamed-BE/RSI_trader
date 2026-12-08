"""Owner 2026-12-08: "is it better to run these EAs on the profile together or run each one alone on prop ftmo account by itself? and risk 1-1.5%".
Engine = Multi Firm Funded 2026-11-17/sim_crb.py (no guard, fixed % risk per trade, FTMO 1-Step / 2-Step rules, 5-minute marks, rebuy after a breach,
withdraw all every 14 days, MC 1,000 x 28-day blocks x 36 months + history starts every 14 days). Stream = Best 1-Step 13 EAs (INPUTS_B1S12_GT = B13, weekend flat),
Nasdaq 5M scaled back to 1.0x (the B13 file holds it at 0.75x; Ready for FTMO now installs factor 1). Single = one EA alone on its own $100k account.
In-sample, trades from 2021-10-07 -> 2026-10-06. Run from AAA EAs/EA store: uv run --with numpy python "<this>" [workers]"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'
RISKS = {'PROFILE': (0.005, 0.0075, 0.01, 0.015), 'single': (0.01, 0.0125, 0.015)}


def unscale(c):
    if not c['ea'].startswith('nasdaq-5m'): return c
    k = 1 / 0.75; c = dict(c)
    for f in ('unit_gross', 'unit_commission', 'unit_swap', 'entry_unit_cost'): c[f] = c[f] * k
    c['marks'] = [[m[0], m[1] * k] + list(m[2:]) for m in c['marks']]; return c


def build():
    src = json.loads((MF / 'INPUTS_B1S12_GT.json').read_text()); cands = [unscale(c) for c in src['candidates']]
    meta = {k: v for k, v in src.items() if k != 'candidates'}; names = ['PROFILE'] + sorted({c['ea'] for c in cands})
    for n in names:
        (H / f'INPUTS_{n}.json').write_text(json.dumps(dict(meta, candidates=cands if n == 'PROFILE' else [c for c in cands if c['ea'] == n])), encoding='utf-8')
    return names


def job(name):
    spec = importlib.util.spec_from_file_location('sim_' + name.replace('#', '_').replace('-', '_'), MF / 'sim_crb.py'); m = importlib.util.module_from_spec(spec)
    argv = sys.argv; sys.argv = ['sim_crb.py', 'run']; spec.loader.exec_module(m); sys.argv = argv
    m.H = H; m.SRC = H / f'INPUTS_{name}.json'; m.VAR = m.TAG = '_' + name; m.COST = 0.0
    m.RISKS = RISKS['PROFILE' if name == 'PROFILE' else 'single']; m.TYPES = {k: m.TYPES[k] for k in ('FTMO_1S', 'FTMO_2S')}
    m.build_days(); m.run(); return name


if __name__ == '__main__':
    names = build(); print(len(names), names, flush=True)
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for n in ex.map(job, names): print('DONE', n, flush=True)
