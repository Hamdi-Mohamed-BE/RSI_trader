"""2026-12-24 owner: "mark nasdaq noise band light green and find best to add to current and all profiles; show me its graph compared to all other nasdaq EAs".
Base = the profile AS INSTALLED NOW: Best 1-Step 12 EAs with the Nasdaq 5M EMA120 trail (Best 1-Step Nasdaq EMA120 2026-12-24 INPUTS-NE120), current guard (no per-symbol cap).
Lane = native NQ_MAIN of Noise Band QL2 Raw 2026-12-24 (MT5 Model 1, USTEC.exm1, unchanged video rules), built with the profile's lane() (1R = initial stop, 5-minute marks,
weekend / holiday flat), symbol renamed USTEC, commission = the installed USTEC lanes' median per lot. Full 0.5% risk (house rule).
Variants (fixed before any run): ADD (13 EAs); S_SEL / S_NEB / S_MOM / S_ONB = Noise Band instead of US100 Selective ORB V3 / Nasdaq Efficiency Breakout / Morning Momentum /
Overnight Bias ORB. Rule (fixed first, as the Donchian study): eligible = MC pass <= 180 d at most 1 point below BASE and MC lost at most 1 point above BASE; the highest funded 3-year
median among eligible wins and must beat BASE by > 5%, else the profile stays. In-sample (5 variants on one history).
Run from AAA EAs/EA store: uv run --with numpy --with pandas --with matplotlib python "<this>" stream | sims [workers] | chart | table"""
import importlib.util, json, shutil, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; NE = B / 'Best 1-Step Nasdaq EMA120 2026-12-24'; NB = B / 'Noise Band QL2 Raw 2026-12-24'; LANE = 'noise-band-ql2-nq'
DROP = {'ADD': (), 'S_SEL': ('us100-selective-orb-v3',), 'S_NEB': ('viewer-ndq-nx',), 'S_MOM': ('twin-mom',), 'S_ONB': ('overnight-bias-orb',)}
NAMES = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M (EMA120 trail)', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'overnight-bias-orb': 'Overnight Bias ORB', 'twin-mom': 'Morning Momentum',
         'us100-selective-orb-v3': 'US100 Selective ORB V3', LANE: 'Nasdaq Noise Band (new)'}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


E = load('ne', NE / 'study.py'); REP = E.REP


def lane():
    BD = load('b13', REP.S13 / 'build.py'); BD.H = H; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BD.bars()
    dst = H / 'native' / LANE
    if not dst.exists(): shutil.copytree(NB / 'native' / 'NQ_MAIN', dst)
    base = json.loads((NE / 'INPUTS-NE120.json').read_text(encoding='utf-8')); com = statistics.median(c['unit_commission'] for c in base['candidates'] if c['symbol'] == 'USTEC')
    po = BD.positions
    def pos(key):
        P = po(key)
        for p in P: p['sym'] = p['sym'].replace('.exm1', '')
        return P
    BD.positions = pos; BD.NAME[LANE] = LANE; cs, st, med = BD.lane(LANE, W, BR); BD.positions = po
    cs = [dict(c, unit_commission=com) for c in cs if c['op'] >= base['year_begin_epoch']]
    return BD, base, cs, st, com


def stream():
    BD, base, cs, st, com = lane(); r = [BD.R(c) for c in cs]; yr = defaultdict(float)
    for c, v in zip(cs, r): yr[datetime.fromtimestamp(c['op'], timezone.utc).year] += v
    print('lane', len(cs), 'R', round(sum(r), 1), 'PF', round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), {y: round(v, 1) for y, v in sorted(yr.items())}, st, 'com', com)
    for k, d in DROP.items():
        x = [c for c in base['candidates'] if c['ea'] not in d]; x = sorted(x + cs, key=lambda c: (c['op'], c['ea']))
        dd = dict(base, candidates=x, _note=base['_note'] + f'; 2026-12-24 + Nasdaq Noise Band QL2, variant {k}')
        for n in (k, k + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(dd, separators=(',', ':')), encoding='utf-8')
        print(k, len({c['ea'] for c in x}), 'EAs', len(x), 'trades', 'R', round(sum(BD.R(c) for c in x), 1))


def daily(cs, BD):
    d = defaultdict(float)
    for c in cs: d[datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc).date()] += BD.R(c)
    return d


def chart():
    import numpy as np, matplotlib
    matplotlib.use('Agg'); import matplotlib.pyplot as plt
    BD, base, cs, st, com = lane(); eas = [k for k in NAMES if k != LANE]
    L = {k: sorted([c for c in base['candidates'] if c['ea'] == k], key=lambda c: c['cl'] or c['op']) for k in eas}; L[LANE] = sorted(cs, key=lambda c: c['cl'] or c['op'])
    COL = {LANE: '#d6336c', 'nasdaq-5m-candle-momentum': '#1c7ed6', 'viewer-ndq-nx': '#37b24d', 'overnight-bias-orb': '#f59f00', 'twin-mom': '#7048e8', 'us100-selective-orb-v3': '#868e96'}
    fig, ax = plt.subplots(figsize=(12, 6.5), dpi=130); rows = []
    days = sorted(set().union(*[set(daily(v, BD)) for v in L.values()])); dn = {k: daily(v, BD) for k, v in L.items()}
    for k in NAMES:
        v = L[k]; t = [datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc) for c in v]; r = np.cumsum([BD.R(c) for c in v])
        ax.plot(t, r, color=COL[k], lw=2.6 if k == LANE else 1.6, label=f"{NAMES[k]}  {r[-1]:+.0f}R", zorder=3 if k == LANE else 2)
        rr = np.array([BD.R(c) for c in v]); eq = np.cumsum(rr); dd = float((np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()); mo = (base['year_end_exclusive_epoch'] - base['year_begin_epoch']) / 86400 / 30.4375
        a = np.array([dn[k].get(x, 0) for x in days]); b = np.array([dn[LANE].get(x, 0) for x in days])
        rows.append(dict(ea=NAMES[k], trades=len(rr), per_month=round(len(rr) / mo, 1), per_day=round(len(rr) / mo / 21.74, 2), R=round(float(rr.sum()), 1),
                         PF=round(float(rr[rr > 0].sum() / -rr[rr < 0].sum()), 2), win=round(float((rr > 0).mean() * 100), 1), dd=round(dd, 1),
                         corr_with_noise_band=None if k == LANE else round(float(np.corrcoef(a, b)[0, 1]), 2)))
    ax.axhline(0, color='#adb5bd', lw=0.8); ax.grid(alpha=0.25); ax.set_ylabel('Cumulative R (1R = initial stop)')
    ax.set_title('Nasdaq EAs in Best 1-Step vs the new Nasdaq Noise Band, 2020-01-01 -> 2026-12-15 (profile lanes: weekend / holiday flat, costs included)', fontsize=10)
    ax.legend(loc='upper left', frameon=False, fontsize=9); fig.tight_layout(); fig.savefig(H / 'NASDAQ_EAS.png'); (H / 'NASDAQ_EAS.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    for x in rows: print(x)


def job(j):
    kind, name = j; SM = load('s13', REP.S13 / 'sims.py'); SM.H = H; SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    SM.LIM_OLD = SM.LIM_OLD + "\n    if same + risk > 150 * m * k + 1e-7: return 'same_symbol_initial_risk'"   # installed guard: no per-symbol cap
    g, S, F1 = SM.engines(name)
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


JOBS = [(k, p) for p in DROP for k in ('ch', 'fu')] + [('ch', p + 'NG') for p in DROP]


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'stream': stream(); sys.exit()
    if a == 'chart': chart(); sys.exit()
    todo = [j for j in JOBS if not out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
