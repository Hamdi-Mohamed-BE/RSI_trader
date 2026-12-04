"""Staged search (PLAN.md + Addendum 1). Usage: search.py A | B   -> SEARCH_<track>.json, log to stdout."""
import json, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from engine import Engine, RAW, stats
H = Path(__file__).resolve().parent
DEV = ('2019-07-16', '2023-11-28'); VAL = ('2023-11-28', '2024-11-28'); OOS = ('2024-11-28', '2026-11-28'); PRE = ('2019-07-16', '2024-11-28')

def opts_stop_sw():
    return [('swing', dict(sw_stop='swing'))] + [(f'atr{v}', dict(sw_stop='atr', sw_stop_v=v)) for v in (1, 1.5, 2, 3, 4, 6)] + \
           [(f'pct{v}', dict(sw_stop='pct', sw_stop_v=v)) for v in (.25, .5, .75, 1.0)] + [(f'pts{v}', dict(sw_stop='pts', sw_stop_v=v)) for v in (50, 100, 150, 250)]
def opts_tgt_sw():
    return [(f'atr{v}', dict(sw_target='atr', sw_target_v=v)) for v in (1, 2, 3, 4, 6)] + [(f'r{v}', dict(sw_target='r', sw_target_v=v)) for v in (.5, .75, 1, 1.5, 2, 3, 4, 6)] + \
           [('none', dict(sw_target='none', sw_target_v=0))]
def opts_mgmt(pfx, ks, starts):
    return [('none', {f'{pfx}_mgmt': 'none'})] + [(f'be{v}', {f'{pfx}_mgmt': 'be', f'{pfx}_mgmt_a': v}) for v in (.5, 1)] + \
           [(f'tr{k}@{s}', {f'{pfx}_mgmt': 'trail', f'{pfx}_mgmt_a': k, f'{pfx}_mgmt_b': s}) for k in ks for s in starts]
FILT = ['none', 'trend', 'volhi', 'vollo', 'skipmon', 'skipfri']
STAGES = {
    'C0': [(v, dict(pos_rule=v)) for v in ('single', 'independent')],
    'S1': [(f'{v}h', dict(sw_block=v)) for v in (4, 6, 8)],
    'S2': [(f'w{v}', dict(sw_width=v)) for v in (2, 3, 4)],
    'S3': opts_stop_sw(), 'S4': opts_tgt_sw(), 'S5': opts_mgmt('sw', (1, 2, 3), (.5, 1)),
    'S6a': [(v, dict(sw_live=v)) for v in ('raw', 'rth', 'night', 'last14', 'last12')],
    'S6b': [(str(v), dict(sw_exit=v)) for v in (945, 890, 720)],
    'S7': [(f'rng{v}', dict(sw_range=v)) for v in (0, 1.5, 2.0, 3.0)],
    'S8': [(n, dict(sw_dir=v)) for n, v in (('both', 0), ('long', 1), ('short', -1))],
    'S9': [(v, dict(sw_filter=v)) for v in FILT],
    'M1': [(f'm{v}', dict(mo_tf=v)) for v in (5, 10, 15)],
    'M2': [(f'th{v}', dict(mo_th=float(v))) for v in (60, 80, 100, 120, 150)],
    'M3': [(f'{a}-{b}', dict(mo_win=(a, b))) for a, b in ((520, 570), (520, 600), (520, 660), (510, 540), (540, 600))],
    'M4': [(f'pts{v}', dict(mo_stop='pts', mo_stop_v=v)) for v in (50, 75, 100, 150)] + [(f'pct{v}', dict(mo_stop='pct', mo_stop_v=v)) for v in (.2, .3, .4, .5, .75)] +
          [(f'atr{v}', dict(mo_stop='atr', mo_stop_v=v)) for v in (1, 1.5, 2, 3)] + [(f'srng{v}', dict(mo_stop='srng', mo_stop_v=v)) for v in (.1, .2, .3)],
    'M5': [('none', dict(mo_target='none'))] + [(f'r{v}', dict(mo_target='r', mo_target_v=v)) for v in (1, 1.5, 2, 3, 4, 6)],
    'M6': opts_mgmt('mo', (1, 2, 3, 4), (.5, 1, 2)),
    'M7': [(str(v), dict(mo_exit=v)) for v in (660, 720, 780, 890, 945)],
    'M8': [(n, dict(mo_dir=v)) for n, v in (('both', 0), ('long', 1), ('short', -1))],
    'M9': [(v, dict(mo_filter=v)) for v in FILT],
    'M10': [(f'max{v}', dict(mo_max=v)) for v in (1, 2)],
}
STAGES['C1'] = STAGES['C0']
RAWIDX = {'C0': 0, 'C1': 0, 'S1': 1, 'S2': 1, 'S3': 0, 'S4': 1, 'S5': 0, 'S6a': 0, 'S6b': 0, 'S7': 2, 'S8': 0, 'S9': 0,
          'M1': 1, 'M2': 2, 'M3': 0, 'M4': 1, 'M5': 0, 'M6': 0, 'M7': 3, 'M8': 0, 'M9': 0, 'M10': 0}
ORDER = {'A': ['C0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6a', 'S6b', 'S7', 'S8', 'S9', 'M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7', 'M8', 'M9', 'M10', 'C1'],
         'B': ['M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7', 'M8', 'M9', 'M10']}
DIMS = {'A': [d for d in ORDER['A'] if d != 'C1'], 'B': ORDER['B']}     # C1 re-uses the C0 slot


def params(track, cfg):
    p = {} if track == 'A' else dict(swing=False)
    for d, i in zip(DIMS[track], cfg): p.update(STAGES[d][i][1])
    return p


def label(track, cfg):
    return ' '.join(f'{d}={STAGES[d][i][0]}' for d, i in zip(DIMS[track], cfg) if i != RAWIDX[d]) or 'RAW'


class Ev:
    def __init__(self, track):
        self.E = Engine(); self.track = track; self.cache = {}

    def full(self, cfg):
        if cfg not in self.cache: self.cache[cfg] = self.E.run(params(self.track, cfg), '2019-07-16', '2026-11-28')
        return self.cache[cfg]

    def window(self, cfg, w):
        """re-run restricted to the window so the position pass starts clean (same as a fresh native run on that window)."""
        return self.E.run(params(self.track, cfg), *w)

    def row(self, cfg, w=DEV):
        R = self.window(cfg, w); s = stats(R, *w)
        s['mom_trades'] = int((R['setup'] == 1).sum()); s['sw_trades'] = int((R['setup'] == 0).sum())
        s['mom_r'] = round(float(R['r'][R['setup'] == 1].sum()), 2); s['sw_r'] = round(float(R['r'][R['setup'] == 0].sum()), 2)
        return s


def eligible(track, s):
    return s['trades'] > 0 and s['mom_trades'] >= 120 and (track == 'B' or s['trades'] >= 400) and (s['pf'] or 0) > 0 and s['r_dd'] is not None


def rank(rows):
    """rows: list of (cfg, stats). score = mean of PF rank and R/DD rank (lower is better); ties -> higher total R."""
    el = [(c, s) for c, s in rows]
    pf = sorted(el, key=lambda x: -(x[1]['pf'] or 0)); rd = sorted(el, key=lambda x: -(x[1]['r_dd'] or -1e9))
    rp = {c: i for i, (c, _) in enumerate(pf)}; rr = {c: i for i, (c, _) in enumerate(rd)}
    return sorted(el, key=lambda x: ((rp[x[0]] + rr[x[0]]) / 2, -x[1]['total_r']))


def neighbours(track, cfg):
    out = []
    for k, d in enumerate(DIMS[track]):
        L = STAGES[d]; i = cfg[k]
        for j in (i - 1, i + 1):
            if 0 <= j < len(L):
                if d in ('S3', 'S4', 'S5', 'M4', 'M5', 'M6'):          # composite lists: neighbour only within the same type
                    ty = lambda s: ''.join(ch for ch in s if ch.isalpha())  # noqa: E731
                    if ty(L[j][0].split('@')[0]) != ty(L[i][0].split('@')[0]): continue
                out.append(cfg[:k] + (j,) + cfg[k + 1:])
    return out


def main(track):
    ev = Ev(track); base = tuple(RAWIDX[d] for d in DIMS[track]); log = []; t0 = time.time(); nconf = set()
    raw = ev.row(base); print('RAW dev', raw, flush=True)
    carried = [base]
    for st in ORDER[track]:
        slot = DIMS[track].index('C0' if st == 'C1' else st)
        cands = {}
        for c in carried:
            for j in range(len(STAGES[st])):
                cc = c[:slot] + (j,) + c[slot + 1:]
                if cc not in cands: cands[cc] = ev.row(cc); nconf.add(cc)
        rows = [(c, s) for c, s in cands.items() if eligible(track, s)]
        rk = rank(rows); carried = [c for c, _ in rk[:3]] or carried
        log.append(dict(stage=st, n=len(cands), eligible=len(rows), top=[dict(cfg=list(c), label=label(track, c), dev=s) for c, s in rk[:5]],
                        all=[dict(cfg=list(c), label=label(track, c), dev=s, eligible=eligible(track, s)) for c, s in cands.items()]))
        b = rk[0][1] if rk else None
        print(f'{st:4s} n={len(cands):3d} el={len(rows):3d} best: {label(track, rk[0][0]) if rk else "-"} | {b} | {time.time() - t0:.0f}s', flush=True)
    finalists = carried
    # plateau
    fin = []
    for c in finalists:
        nb_ = neighbours(track, c); ns = [ev.row(n) for n in nb_]; nconf.update(nb_)
        prof = sum(1 for s in ns if s['total_r'] > 0) / len(ns); med = float(np.median([s['pf'] or 0 for s in ns]))
        fin.append(dict(cfg=list(c), label=label(track, c), dev=ev.row(c), val=ev.row(c, VAL), plateau=dict(neighbours=len(ns), profitable=round(100 * prof, 1),
                                                                                                         median_pf=round(med, 3), ok=prof >= .70 and med >= 1.05),
                        neighbours=[dict(label=label(track, n), dev=s) for n, s in zip(nb_, ns)]))
        print('FINALIST', fin[-1]['label'], 'dev', fin[-1]['dev'], 'val', fin[-1]['val'], 'plateau', fin[-1]['plateau'], flush=True)
    raw_val = ev.row(base, VAL)
    ok = [f for f in fin if f['plateau']['ok'] and f['val']['total_r'] > 0 and (f['val']['pf'] or 0) >= 1.10 and f['val']['total_r'] > raw_val['total_r']]
    pick = max(ok, key=lambda f: f['val']['r_dd'] or -1e9) if ok else None
    out = dict(track=track, configs_evaluated=len(nconf), raw=dict(dev=raw, val=raw_val), stages=log, finalists=fin,
               pick=pick['label'] if pick else None, pick_cfg=pick['cfg'] if pick else None, verdict='PICKED' if pick else 'REJECTED_AT_VALIDATION')
    (H / f'SEARCH_{track}.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    print('VERDICT', out['verdict'], out['pick'], 'configs', len(nconf), flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
