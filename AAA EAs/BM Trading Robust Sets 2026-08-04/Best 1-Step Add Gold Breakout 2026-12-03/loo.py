"""Owner 2026-12-03: "what EA or EAs worth removing now from the profile that actually will improve the results fully". Leave-one-out on the installed
11-EA profile (INPUTS_N75_GBA = Best 1-Step BEST1STEP-20261203 stream). Same engine (sim_crb.py), MC + history + 0.05R cost. In-sample: dropping an EA on
these results is a selection on the same data. Run from AAA EAs/EA store: uv run python "<this>" build | sim <tag> | table"""
import json, os, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent; MF = H.parent / 'Multi Firm Funded 2026-11-17'
sys.path.insert(0, str(H)); import build as BB  # noqa: E402


def eas():
    return sorted({c['ea'] for c in json.loads((MF / 'INPUTS_N75_GBA.json').read_text())['candidates']})


def tag(ea): return 'B11_NO_' + ''.join(ch for ch in ea.upper() if ch.isalnum())[:14]


def build():
    D = json.loads((MF / 'INPUTS_N75_GBA.json').read_text()); meta = {k: v for k, v in D.items() if k != 'candidates'}
    for ea in eas():
        C = [c for c in D['candidates'] if c['ea'] != ea]; (MF / f'INPUTS_{tag(ea)}.json').write_text(json.dumps(dict(meta, candidates=C), separators=(',', ':')), encoding='utf-8')
        print(tag(ea), ea, len(C))


def sim(t):
    env = dict(os.environ, VARIANT=f'_{t}')
    for a in (['days'], ['run'], ['run', '0.05']): subprocess.run([sys.executable, str(MF / 'sim_crb.py')] + a, cwd=MF, env=env, check=True, stdout=subprocess.DEVNULL)
    print('SIM DONE', t, flush=True)


def table():
    W = {'all': ('2021-10-07', '2026-10-06'), 'dev': ('2021-10-07', '2023-10-06'), 'val': ('2023-10-06', '2024-10-06'), 'oos': ('2024-10-06', '2026-10-06')}
    g = lambda d, x: d.get(str(x), d.get(x)); out = {}
    for name, t in [('NONE (11 EAs)', 'N75_GBA')] + [(ea, tag(ea)) for ea in eas()]:
        D = json.loads((MF / f'INPUTS_{t}.json').read_text()); t1 = D['year_end_exclusive_epoch']
        st = {w: BB.stats_of(D['candidates'], *v, t1) for w, v in W.items()}
        R = json.loads((MF / f'TYPES_{t}.json').read_text()); C = json.loads((MF / f'TYPES_{t}_cost0.05.json').read_text())
        row = dict(stats=st)
        for k in ('FTMO_1S@0.5', 'FTMO_1S@0.75', 'FTMO_2S@0.75', 'FP_STD@0.75', 'FP_PRO@0.75'):
            m, h, c = R[k]['mc'], R[k]['hist'], C[k]['mc']
            row[k] = dict(first=m['one_attempt_share'], hist=h['one_attempt_share'], w60=g(m['funded_within'], 60), med=m['first_funded_day_median'], month=m['monthly_median'], cost_first=c['one_attempt_share'])
        out[name] = row
        print(name, {w: (s['trades'], s['r'], s['pf'], s['closed_dd_r'], s['worst_day_r']) for w, s in st.items()}, {k: v for k, v in row.items() if k != 'stats'})
    (H / 'LOO.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    {'build': build, 'table': table}.get(sys.argv[1], lambda: sim(sys.argv[2]))()
