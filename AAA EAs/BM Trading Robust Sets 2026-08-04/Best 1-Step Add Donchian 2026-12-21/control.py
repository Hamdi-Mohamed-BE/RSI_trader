"""Control added 2026-12-21 AFTER the Donchian results (disclosed): N3WG = current profile minus 3 Way Gold, no Donchian. Separates the effect of removing 3WG from adding Donchian."""
import importlib.util, json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; s = importlib.util.spec_from_file_location('st', H / 'study.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
def run(j): return T.M.job(j)
if __name__ == '__main__':
    d = json.loads((T.REP / 'INPUTS-CUR.json').read_text(encoding='utf-8')); d['candidates'] = [c for c in d['candidates'] if c['ea'] != '3-way-gold#930930101']; assert len({c['ea'] for c in d['candidates']}) == 11
    (H / 'INPUTS-N3WG.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    with ProcessPoolExecutor(2) as ex:
        for j in ex.map(run, [('ch', 'N3WG'), ('fu', 'N3WG')]): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
