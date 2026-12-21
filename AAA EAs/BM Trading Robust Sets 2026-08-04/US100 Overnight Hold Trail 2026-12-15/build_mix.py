"""FTMO streams with Overnight Bias ORB AND Morning Momentum on their Addendum-1 versions (PICK.json); every other EA / entry unchanged.
  OM  = ONB best (overnight max 1 day, 3R, BE 1R, 2R trail) + MOM best (same day, 5R target, 2 x ATR H1 trail; passed validation)
  OMN = ONB best + MOM best_overnight (max 1 day, no target, 4 x ATR H1 trail; FAILED validation, owner asked for the better versions -> shown as an alternative)
Exits replayed with opt.one, marks every 5 min from the M1 closes, long swap per night, profile weekend / holiday flat as build.py; SKIP = new signals
ignored while one is open (both picks use SKIP). Writes INPUTS-C13<v>.json (challenge 12 EAs), INPUTS-F13<v>.json (funded 13), INPUTS-C13<v>NG.json, LANES_<v>.json.
Run from AAA EAs/EA store: uv run --with numpy --with numba python "<this>" OM|OMN"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(H)); import engine as E, opt as O
SRC = B / 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json'
VARIANTS = {'OM': {'overnight-bias-orb': ('ONB', 'best'), 'twin-mom': ('MOM', 'best')},
            'OMN': {'overnight-bias-orb': ('ONB', 'best'), 'twin-mom': ('MOM', 'best_overnight')}}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def main(v):
    P = json.loads((H / 'PICK.json').read_text()); W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py')
    Bz = E.Bars(); a15, ah1 = O.atr(Bz, 900), O.atr(Bz, 3600)
    d = json.loads(SRC.read_text(encoding='utf-8')); T1 = d['year_end_exclusive_epoch']; out = []; busy = {}; info = {}
    cfg = {ea: P[s][lab] for ea, (s, lab) in VARIANTS[v].items()}
    for ea, c in cfg.items(): print(ea, c['hold'], c['tgt'], 'BE', c['be'], c['trail'], c['k'], c['start'], 'val_pass', c['val_pass'])
    for c in d['candidates']:
        ea = c['ea']
        if ea not in cfg: out.append(c); continue
        k = cfg[ea]; st = info.setdefault(ea, dict(skipped=0, flat_cut=0, overnight=0))
        if c['op'] < busy.get(ea, -1): st['skipped'] += 1; continue
        side = 1 if c['side'] == 'Long' else -1; r1 = abs(c['open_price'] - c['sl']); vpp = c['unit_risk'] / r1
        tp = float(c['tp'] or 0.0) if k['tgt_mode'] == 0 else (0.0 if k['tgt_mode'] == 1 else c['open_price'] + side * k['tgt_r'] * r1)
        j0 = int(np.searchsorted(Bz.t, c['op'], 'right'))
        j, px, cl = O.one(Bz.t, Bz.o, Bz.h, Bz.l, Bz.c, Bz.s, Bz.nyday, Bz.nymin, Bz.nydow, Bz.gap_after, a15, ah1, j0, side, c['open_price'], c['sl'], tp, r1,
                          E.EAS[ea][1], k['h'], c['op'] + k['cap'] * 86400, 2 ** 62, bool(k['be']), k['tr_type'], float(k['k']), float(k['start']))
        cl = int(cl); busy[ea] = cl; nt = int(O.nights(c['op'], cl)) if side > 0 else 0
        marks = []
        for mm in range(c['op'] - c['op'] % 300 + 300, min(cl, int(T1)), 300):
            q = np.searchsorted(Bz.t, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((Bz.c[q] - c['open_price']) * side * vpp)])
        n = dict(c, cl=cl, close_price=float(px), tp=tp, unit_gross=float((px - c['open_price']) * side * vpp), unit_swap=-E.SWAP_LONG * vpp * nt, marks=marks,
                 end_censored=False, exit_variant=f"{k['hold']}_{k['tgt']}_BE{k['be']}_{k['trail']}{k['k']}_s{k['start']}")
        n.pop('weekend_flat_cut', None)
        if cl // 86400 > c['op'] // 86400: st['overnight'] += 1
        f = W.first_flat(c['op'], cl, W.sym_class(c['symbol']))
        if f is not None:
            mk = [x for x in marks if x[0] < f]; busy[ea] = f
            n.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=n['unit_swap'] * (f - c['op']) / max(cl - c['op'], 1),
                     close_price=c['open_price'] + side * ((mk[-1][1] / vpp) if mk else 0.0), weekend_flat_cut=True); st['flat_cut'] += 1
        out.append(n)
    for ea in cfg:
        a = [R(c) for c in d['candidates'] if c['ea'] == ea]; b = [R(c) for c in out if c['ea'] == ea]
        info[ea].update(trades_before=len(a), trades_after=len(b), R_before=round(sum(a), 1), R_after=round(sum(b), 1)); print(ea, info[ea])
    meta = {k2: v2 for k2, v2 in d.items() if k2 != 'candidates'}; meta['_note'] = d['_note'] + f'; ONB + MOM exits = variant {v} (US100 Overnight Hold Trail 2026-12-15)'
    fo = [c for c in out if c['ea'] != 'rel-strength']
    for name, cs in ((f'F13{v}', out), (f'C13{v}', fo), (f'C13{v}NG', fo)):
        (H / f'INPUTS-{name}.json').write_text(json.dumps(dict(meta, candidates=cs), separators=(',', ':')), encoding='utf-8')
    (H / f'LANES_{v}.json').write_text(json.dumps(info, indent=1))


if __name__ == '__main__': main(sys.argv[1])
