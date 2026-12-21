"""FTMO profile streams with the two variants that passed the frozen screen (REPORT.md): Relative Strength and US100 Selective ORB V3 with the fixed target
removed and a 1.5R trailing stop from +1R, still flat at their production time (DAY_NOTP15). Every other EA and every entry is unchanged.
Source = the 13-EA since-2019 stream (Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json). For the two EAs the exit is replayed (engine.sim), the 5-minute
marks are rebuilt from the same M1 bar closes as build.py there, and the profile's weekend / holiday flat is applied as there.
Writes INPUTS-C13T.json (challenge, 12 EAs, no Relative Strength), INPUTS-F13T.json (funded, 13), INPUTS-C13TNG.json (copy for the no-guard job), LANES_T.json.
Run from AAA EAs/EA store: uv run --with numpy --with numba python "<this>" """
import importlib.util, json, sys
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(H)); import engine as E
SRC = B / 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json'
TRAIL = {'rel-strength', 'us100-selective-orb-v3'}
MGMT = dict(be=False, trail=1.5, notp=True)


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def main():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); Bz = E.Bars(); d = json.loads(SRC.read_text(encoding='utf-8'))
    T1 = d['year_end_exclusive_epoch']; out = []; info = {}
    for c in d['candidates']:
        if c['ea'] not in TRAIL: out.append(c); continue
        _, flat = E.EAS[c['ea']]; side = 1 if c['side'] == 'Long' else -1; v = c['unit_risk'] / abs(c['open_price'] - c['sl'])   # $ per point per lot
        j0 = int(np.searchsorted(Bz.t, c['op'], 'right'))
        j, px, why = E.sim(Bz.t, Bz.o, Bz.h, Bz.l, Bz.c, Bz.s, Bz.nyday, Bz.nymin, Bz.nydow, Bz.gap_after, j0, side, c['open_price'], c['sl'], 0.0,
                           abs(c['open_price'] - c['sl']), flat, 0, False, 1.5, c['op'] + E.CAP_DAYS * 86400, 2 ** 62)
        cl = int(Bz.t[j]); nt = E.nights(c['op'], cl) if side > 0 else 0
        marks = []
        for mm in range(c['op'] - c['op'] % 300 + 300, min(cl, int(T1)), 300):
            q = np.searchsorted(Bz.t, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((Bz.c[q] - c['open_price']) * side * v)])
        n = dict(c, cl=cl, close_price=float(px), tp=0.0, unit_gross=float((px - c['open_price']) * side * v), unit_swap=-E.SWAP_LONG * v * nt, marks=marks,
                 end_censored=False, exit_variant='DAY_NOTP15', exit_reason=int(why))
        n.pop('weekend_flat_cut', None)
        f = W.first_flat(c['op'], cl, W.sym_class(c['symbol']))
        if f is not None:
            mk = [x for x in marks if x[0] < f]
            n.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, close_price=c['open_price'] + side * ((mk[-1][1] / v) if mk else 0.0), weekend_flat_cut=True)
        out.append(n)
    for ea in TRAIL:
        a = [R(c) for c in d['candidates'] if c['ea'] == ea]; b = [R(c) for c in out if c['ea'] == ea]
        info[ea] = dict(trades=len(b), R_before=round(sum(a), 1), R_after=round(sum(b), 1), win_after=round(float(np.mean([x > 0 for x in b])), 3),
                        flat_cuts=sum(1 for c in out if c['ea'] == ea and c.get('weekend_flat_cut')))
        print(ea, info[ea])
    meta = {k: v for k, v in d.items() if k != 'candidates'}; meta['_note'] = d['_note'] + '; RS + Selective V3 exits = DAY_NOTP15 (US100 Overnight Hold Trail 2026-12-15)'
    fo = [c for c in out if c['ea'] != 'rel-strength']
    for name, cs in (('F13T', out), ('C13T', fo), ('C13TNG', fo)):
        (H / f'INPUTS-{name}.json').write_text(json.dumps(dict(meta, candidates=cs), separators=(',', ':')), encoding='utf-8')
    (H / 'LANES_T.json').write_text(json.dumps(info, indent=1)); print('stream', len(out))


if __name__ == '__main__': main()
