"""Pass A + pass B search, finalists, plateau, validation pick (PLAN.md). python search.py NQ_A|NQ_B|GOLD -> SEARCH_<track>.json"""
import itertools, json, sys, time
from datetime import date
from pathlib import Path
import numpy as np
import engine as E
H = Path(__file__).resolve().parent
SPLIT = dict(dev=('2020-01-01', '2023-12-19'), val=('2023-12-19', '2024-12-19'), oos=('2024-12-19', '2026-12-19'), all=('2020-01-01', '2026-12-19'))
NQF = {'none': (0, 0), 'H1': (1, 0), 'daily': (2, 0), 'volhi': (0, 3), 'vollo': (0, 4), 'boxs': (0, 5), 'boxl': (0, 6), 'gap': (0, 7), 'mon': (0, 8), 'fri': (0, 9)}
GTR = {'none': (0, 0), '15m': (1, 0), 'H1': (0, 1), 'daily': (0, 2)}
GEX = {'none': 0, 'volhi': 3, 'vollo': 4, 'boxs': 5, 'boxl': 6, 'mon': 8, 'fri': 9}
GENT = {'stop': (1, 5), 'M5': (0, 5), 'M15': (0, 15), 'retest': (2, 5)}
SLS = {'box': (0, 0), 'mid': (1, 0), 'A2': (2, 2), 'A4': (2, 4), 'A6': (2, 6), 'P0.25': (3, .25), 'P0.5': (3, .5), 'P0.75': (3, .75), 'P1.0': (3, 1.0), 'P1.5': (3, 1.5)}
TRAILS = {'none': (0, 0), 'R0.5': (1, .5), 'R1': (1, 1), 'R1.5': (1, 1.5), 'DA0.25': (2, .25), 'DA0.5': (2, .5), 'DA1': (2, 1), 'MA1': (3, 1), 'MA2': (3, 2), 'MA3': (3, 3),
          'E5_20': (4, 4), 'E5_50': (4, 5), 'E5_120': (4, 6), 'E15_20': (4, 7), 'E15_50': (4, 8), 'E60_20': (4, 9), 'E60_50': (4, 10)}
TFAM = [('R0.5', 'R1', 'R1.5'), ('DA0.25', 'DA0.5', 'DA1'), ('MA1', 'MA2', 'MA3'), ('E5_20', 'E5_50', 'E5_120'), ('E15_20', 'E15_50'), ('E60_20', 'E60_50')]
SLFAM = [('box', 'mid'), ('A2', 'A4', 'A6'), ('P0.25', 'P0.5', 'P0.75', 'P1.0', 'P1.5')]
EXITS = dict(SL=list(SLS), TP=[0, .5, 1, 1.5, 2, 3, 4, 6], BE=[0, .5, 1], TT=list(TRAILS), TS=[0, .5, 1])
TRACKS = {
    'NQ_A': dict(grid='NQ', A=dict(BS=[60, 90, 120, 135], TF=[1, 5, 15], ENT=[0, 1, 2], LS=[180, 210, 240, 300], EX=[300, 420, 540], DR=[0, 1, 2], FILT=list(NQF), MX=[1, 2]),
                 raw=dict(BS=120, TF=5, ENT=0, LS=210, EX=540, DR=0, FILT='none', MX=1, SL='box', TP=3, BE=0, TT='none', TS=0), t15=0),
    'NQ_B': dict(grid='NQ', A=dict(BS=[60, 90, 120, 135], TF=[1, 5, 15], ENT=[0, 1, 2], LS=[180, 210, 240, 300], EX=[300, 420, 540], DR=[0, 1, 2], FILT=list(NQF), MX=[1, 2]),
                 raw=dict(BS=120, TF=5, ENT=0, LS=210, EX=540, DR=0, FILT='none', MX=1, SL='box', TP=3, BE=0, TT='none', TS=0), t15=1),
    'GOLD': dict(grid='GOLD', A=dict(ST=[5, 65, 125, 185, 245, 305], LEN=[60, 120, 180, 240], ENT=list(GENT), LS=[655, 835, 1015, 9999], EX=[775, 955, 1135, 1315], DR=[0, 1, 2],
                                     TR=list(GTR), XT=list(GEX), MX=[1, 2]),
                 raw=dict(ST=185, LEN=180, ENT='stop', LS=9999, EX=1135, DR=0, TR='none', XT='none', MX=1, SL='P1.0', TP=0, BE=0, TT='none', TS=0))}


def vec(tr, c):
    T = TRACKS[tr]; v = np.zeros(E.NP)
    if T['grid'] == 'NQ':
        v[0], v[1], v[2], v[3], v[4], v[12], v[13], v[17], v[18] = c['BS'], 150, c['TF'], c['ENT'], c['LS'], c['EX'], c['DR'], c['MX'], [60, 90, 120, 135].index(c['BS'])
        v[15], v[16] = NQF[c['FILT']]; v[14] = T['t15']; v[19] = 0.0; v[20] = 360
    else:
        v[0], v[1] = c['ST'], c['ST'] + c['LEN']; v[3], v[2] = GENT[c['ENT']]; v[12] = c['EX']; v[4] = c['EX'] if c['LS'] == 9999 else c['LS']
        v[13], v[17] = c['DR'], c['MX']; v[14], v[15] = GTR[c['TR']]; v[16] = GEX[c['XT']]; v[18] = TRACKS['GOLD']['A']['ST'].index(c['ST']) * 4 + [60, 120, 180, 240].index(c['LEN'])
        v[19] = 0.06; v[20] = -1
    v[5], v[6] = SLS[c['SL']]; v[7] = c['TP']; v[8] = c['BE']; v[9], v[10] = TRAILS[c['TT']]; v[11] = c['TS']; return v


def valid(tr, c):
    if c['TT'] == 'none' and c['TS'] != 0: return False
    if TRACKS[tr]['grid'] == 'GOLD' and c['LS'] != 9999 and c['LS'] >= c['EX']: return False
    if TRACKS[tr]['grid'] == 'NQ' and c['ENT'] == 1 and c['TF'] != 5: return False      # TF unused with stop entries
    return True


def key(c): return '|'.join(f'{k}={c[k]}' for k in sorted(c))


class Track:
    def __init__(self, tr):
        self.tr = tr; self.T = TRACKS[tr]; self.g = E.load(self.T['grid']); self.a = E.args(self.g); days = self.g['days']
        self.idx = {k: (int(np.searchsorted(days, a)), int(np.searchsorted(days, z))) for k, (a, z) in SPLIT.items()}
        self.months = {k: (date.fromisoformat(z) - date.fromisoformat(a)).days / 30.4375 for k, (a, z) in SPLIT.items()}; self.cache = {}

    def stats(self, cs, seg='dev'):
        todo = [c for c in cs if (key(c), seg) not in self.cache]
        for b in range(0, len(todo), 20000):
            part = todo[b:b + 20000]; M = np.array([vec(self.tr, c) for c in part]); d0, d1 = self.idx[seg]
            S = E.stats_many(*self.a, M, d0, d1)
            for c, s in zip(part, S):
                n, r, gw, gl, dd = s; self.cache[(key(c), seg)] = dict(trades=int(n), per_month=round(n / self.months[seg], 2), R=round(float(r), 2),
                                                                         PF=round(float(gw / gl), 3) if gl > 0 else (99.0 if gw > 0 else 0.0), DD=round(float(dd), 2),
                                                                         RDD=round(float(r / dd), 3) if dd > 0 else (99.0 if r > 0 else 0.0))
        return [self.cache[(key(c), seg)] for c in cs]

    def score(self, cs):
        st = self.stats(cs); el = [i for i, s in enumerate(st) if s['per_month'] >= 5 and s['PF'] >= 1.10]; sc = np.full(len(cs), -1.0)
        if el:
            pf = np.array([st[i]['PF'] for i in el]); rdd = np.array([st[i]['RDD'] for i in el])
            rk = lambda x: x.argsort().argsort() / max(1, len(x) - 1)  # noqa: E731
            sc[el] = (rk(pf) + rk(rdd)) / 2
        return sc, st

    def neighbours(self, c):
        out = []
        dims = dict(self.T['A'], **{k: v for k, v in EXITS.items() if k not in ('SL', 'TT')})
        for k, vals in dims.items():
            i = vals.index(c[k])
            for j in (i - 1, i + 1):
                if 0 <= j < len(vals): out.append(dict(c, **{k: vals[j]}))
        for k, fams in (('SL', SLFAM), ('TT', TFAM)):
            for f in fams:
                if c[k] in f:
                    i = f.index(c[k])
                    for j in (i - 1, i + 1):
                        if 0 <= j < len(f): out.append(dict(c, **{k: f[j]}))
        return [d for d in out if valid(self.tr, d)]


def run(tr):
    t0 = time.time(); K = Track(tr); raw = dict(K.T['raw']); A = K.T['A']; log = {}
    # pass A stage 1
    s1 = [raw] + [dict(raw, **{k: v}) for k, vals in A.items() for v in vals if v != raw[k]]; s1 = [c for c in s1 if valid(tr, c)]
    sc, st = K.score(s1); top2 = {}
    for k, vals in A.items():
        cand = [(sc[i] if sc[i] >= 0 else -2 + st[i]['RDD'] / 1000, c[k]) for i, c in enumerate(s1) if all(c[q] == raw[q] for q in A if q != k)]
        best = [v for _, v in sorted(cand, key=lambda x: -x[0])]; keep = best[:2]
        top2[k] = keep
    s2 = [dict(raw, **dict(zip(A, v))) for v in itertools.product(*[top2[k] for k in A])]; s2 = [c for c in s2 if valid(tr, c)]
    poolA = {key(c): c for c in s1 + s2}; scA, stA = K.score(list(poolA.values()))
    orderA = [c for _, c in sorted(zip(scA, poolA.values()), key=lambda x: -x[0])]
    structs = [raw] + [c for c in orderA if key(c) != key(raw)][:20]
    log['passA'] = dict(stage1=len(s1), stage2=len(s2), top2=top2, top_structures=[dict(cfg=c, dev=K.stats([c])[0]) for c in structs])
    print(tr, 'pass A', len(poolA), 'configs', round(time.time() - t0), 's', flush=True)
    # pass B
    B = []
    for s in structs:
        for SL, TP, BE, TT, TS in itertools.product(*EXITS.values()):
            c = dict(s, SL=SL, TP=TP, BE=BE, TT=TT, TS=TS)
            if valid(tr, c): B.append(c)
    allc = {key(c): c for c in list(poolA.values()) + B}; cs = list(allc.values()); sc, st = K.score(cs)
    print(tr, 'pass B', len(B), 'configs; total', len(cs), round(time.time() - t0), 's', flush=True)
    order = np.argsort(-sc); fin = [cs[i] for i in order[:3] if sc[i] >= 0]
    res = []
    for c in fin:
        nb = K.neighbours(c); ns = K.stats(nb); prof = sum(1 for s in ns if s['R'] > 0) / max(1, len(ns)); mpf = float(np.median([s['PF'] for s in ns])) if ns else 0
        res.append(dict(cfg=c, dev=K.stats([c])[0], val=K.stats([c], 'val')[0], plateau=dict(neighbours=len(nb), profitable_pct=round(100 * prof, 1), median_PF=round(mpf, 3),
                        passed=prof >= .7 and mpf >= 1.05)))
    rv = K.stats([raw], 'val')[0]; ok = [f for f in res if f['plateau']['passed'] and f['val']['R'] > 0 and f['val']['PF'] >= 1.10 and f['val']['RDD'] > rv['RDD']]
    pick = max(ok, key=lambda f: f['val']['RDD']) if ok else None
    # top 500 dev configs (by score) for the walk-forward family
    fam = [cs[i] for i in order[:500] if sc[i] >= 0]
    out = dict(track=tr, configs_tested=len(cs), passA=log['passA'], passB_configs=len(B), raw=dict(cfg=raw, dev=K.stats([raw])[0], val=rv),
               finalists=res, verdict='PICK' if pick else 'NO_IMPROVEMENT_AT_VALIDATION', pick=pick['cfg'] if pick else None,
               best_dev_by_score=[dict(cfg=cs[i], dev=st[i]) for i in order[:30]], wf_family=fam, seconds=round(time.time() - t0))
    (H / f'SEARCH_{tr}.json').write_text(json.dumps(out, indent=1)); print(tr, out['verdict'], json.dumps([dict(dev=f['dev'], val=f['val'], plateau=f['plateau']) for f in res])[:1500], 'raw val', rv, flush=True)


if __name__ == '__main__':
    for tr in sys.argv[1:]: run(tr)
