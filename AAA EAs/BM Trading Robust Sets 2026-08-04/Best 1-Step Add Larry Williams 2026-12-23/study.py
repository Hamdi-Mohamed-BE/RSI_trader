"""2026-12-23 owner: "i approve the raw version to go throw the ftmo sim like others" - raw Larry Williams Nasdaq breakout (YELLOW), YouTube Pair 2026-12-23 EA mode 1.
The raw rule has no stop; the FTMO guard refuses positions without one and the profile's lane() sizes on the initial stop -> PROTECTIVE STOP at the opposite breakout level
(1 x prior RTH range from entry; disclosed rule addition; engine 2020-26 +105.1R vs raw +98.6R). MT5 run LW Breakout Optimization 2026-12-23/native/nw-USTEC.dkm1-LW_STOP-all
(USTEC.dkm1 24 h copy, Model 1), built with the profile's own lane() (1R = initial stop, 5-minute marks, weekend / holiday flat), symbol mapped to USTEC, Exness commission added.
Base CUR = Best 1-Step Add Donchian 2026-12-21 INPUTS-S_3WG (12 EAs; result reused). Variants (fixed before any run): ADD_LW = CUR + LW (13 EAs); SW_LW = LW instead of US100 Selective ORB V3.
Rule (same as the NQ box study): eligible = MC pass <=180 d at most 1 point below CUR and MC lost at most 1 point above CUR; the highest funded 3-year median wins and must beat
CUR's $103.9k by more than 5%; otherwise the profile stays. In-sample.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims [workers]"""
import importlib.util, json, shutil, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; DON = B / 'Best 1-Step Add Donchian 2026-12-21'; REP = B / 'Best 1-Step USDJPY Replace 2026-12-21'; NQ = B / 'LW Breakout Optimization 2026-12-23'
V = {'LW_STOP': 'larry-williams-breakout'}
VAR = {'ADD_LW': ('LW_STOP', ()), 'SW_LW': ('LW_STOP', ('us100-selective-orb-v3',))}
COM = -0.625


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


M = load('rep', REP / 'study.py'); M.H = H
JOBS = [(k, v) for v in VAR for k in ('ch', 'fu')]


def stream():
    BD = load('b13', M.S13 / 'build.py'); BD.H = H; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BD.bars()
    orig = BD.positions; BD.positions = lambda k: [dict(p, sym='USTEC') for p in orig(k)]
    base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8')); lanes = {}; info = {}
    for k, ea in V.items():
        dst = H / 'native' / ea
        if not dst.exists(): shutil.copytree(NQ / f'native/nw-USTEC.dkm1-{k}-all', dst)
        BD.NAME[ea] = ea; cs, st, med = BD.lane(ea, W, BR); cs = [c for c in cs if c['op'] >= base['year_begin_epoch']]
        for c in cs: c['unit_commission'] += COM; c['entry_unit_cost'] += COM
        r = [BD.R(c) for c in cs]; yr = defaultdict(float)
        for c, v in zip(cs, r): yr[datetime.fromtimestamp(c['op'], timezone.utc).year] += v
        stops = sorted(BD.R(c) for c in cs if abs(c['close_price'] - c['sl']) <= 0.05 * abs(c['open_price'] - c['sl']))
        info[k] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), years={y: round(v, 1) for y, v in sorted(yr.items())},
                       transform=st, usd_per_point=med, stop_out_median_R=round(stops[len(stops) // 2], 3)); lanes[k] = cs; print(k, info[k])
    for k, (v, drop) in VAR.items():
        x = [c for c in base['candidates'] if c['ea'] not in drop] + lanes[v]; x.sort(key=lambda c: (c['op'], c['ea']))
        (H / f'INPUTS-{k}.json').write_text(json.dumps(dict(base, candidates=x, _note=base['_note'] + f'; + Larry Williams {v}, variant {k} (Best 1-Step Add Larry Williams 2026-12-23)'), separators=(',', ':')), encoding='utf-8')
        info[k] = dict(eas=len({c['ea'] for c in x}), trades=len(x), R=round(sum(BD.R(c) for c in x), 1)); print(k, info[k])
    # daily correlation of each lane with the current profile
    import numpy as np
    def daily(cs):
        d = defaultdict(float)
        for c in cs: d[datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc).date()] += BD.R(c)
        return d
    cur = daily(base['candidates'])
    for k in V:
        l = daily(lanes[k]); days = sorted(set(cur) | set(l)); info[k]['daily_corr_with_profile'] = round(float(np.corrcoef([cur.get(d, 0) for d in days], [l.get(d, 0) for d in days])[0, 1]), 3)
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1, default=str), encoding='utf-8')


def run(j): return M.job(j)


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    todo = [j for j in JOBS if not M.out_file(j).exists()]; print('todo', len(todo), flush=True)
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
