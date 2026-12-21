"""FTMO streams with ONLY Overnight Bias ORB changed to the Addendum-1 pick (PICK.json ONB best): hold up to one night (flat at 15:30 NY on Friday and before
any break > 6 h, time cap 1 calendar day), production 3R target, stop to entry at +1R, 2R trail from the best price, new signals skipped while one is open.
Every other EA / entry unchanged (Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json). Marks rebuilt every 5 min from the M1 closes, overnight long
swap charged (6.204 pts / night, Friday x3), profile weekend / holiday flat applied as in build.py there.
Writes INPUTS-C13O.json (challenge, 12 EAs), INPUTS-F13O.json (funded, 13), INPUTS-C13ONG.json, LANES_O.json.
Run from AAA EAs/EA store: uv run --with numpy --with numba python "<this>" """
import importlib.util, json, sys
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(H)); import engine as E, opt as O
SRC = B / 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13.json'
EA = 'overnight-bias-orb'; CFG = dict(hold=1, cap_days=1, be=True, tr_type=1, tr_k=2.0, tr_start=0.0)


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def R(c): return (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']


def main():
    pick = json.loads((H / 'PICK.json').read_text())['ONB']['best']
    assert (pick['hold'], pick['tgt_mode'], pick['be'], pick['trail'], pick['k'], pick['start']) == ('ON1S', 0, 1, 'R', 2, 0.0), pick['hold']
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); Bz = E.Bars(); a15, ah1 = O.atr(Bz, 900), O.atr(Bz, 3600)
    d = json.loads(SRC.read_text(encoding='utf-8')); T1 = d['year_end_exclusive_epoch']; out = []; busy = -1; st = dict(skipped=0, flat_cut=0, overnight=0)
    flat = E.EAS[EA][1]
    for c in d['candidates']:
        if c['ea'] != EA: out.append(c); continue
        if c['op'] < busy: st['skipped'] += 1; continue
        side = 1 if c['side'] == 'Long' else -1; r1 = abs(c['open_price'] - c['sl']); v = c['unit_risk'] / r1
        j0 = int(np.searchsorted(Bz.t, c['op'], 'right'))
        j, px, cl = O.one(Bz.t, Bz.o, Bz.h, Bz.l, Bz.c, Bz.s, Bz.nyday, Bz.nymin, Bz.nydow, Bz.gap_after, a15, ah1, j0, side, c['open_price'], c['sl'],
                          float(c['tp'] or 0.0), r1, flat, CFG['hold'], c['op'] + CFG['cap_days'] * 86400, 2 ** 62, CFG['be'], CFG['tr_type'], CFG['tr_k'], CFG['tr_start'])
        cl = int(cl); busy = cl; nt = int(O.nights(c['op'], cl)) if side > 0 else 0
        marks = []
        for mm in range(c['op'] - c['op'] % 300 + 300, min(cl, int(T1)), 300):
            q = np.searchsorted(Bz.t, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((Bz.c[q] - c['open_price']) * side * v)])
        n = dict(c, cl=cl, close_price=float(px), unit_gross=float((px - c['open_price']) * side * v), unit_swap=-E.SWAP_LONG * v * nt, marks=marks,
                 end_censored=False, exit_variant='ON1S_3R_BE1_R2')
        n.pop('weekend_flat_cut', None)
        if cl // 86400 > c['op'] // 86400: st['overnight'] += 1
        f = W.first_flat(c['op'], cl, W.sym_class(c['symbol']))
        if f is not None:
            mk = [x for x in marks if x[0] < f]; busy = f
            n.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=n['unit_swap'] * (f - c['op']) / max(cl - c['op'], 1),
                     close_price=c['open_price'] + side * ((mk[-1][1] / v) if mk else 0.0), weekend_flat_cut=True); st['flat_cut'] += 1
        out.append(n)
    a = [R(c) for c in d['candidates'] if c['ea'] == EA]; b = [R(c) for c in out if c['ea'] == EA]
    info = dict(trades_before=len(a), trades_after=len(b), R_before=round(sum(a), 1), R_after=round(sum(b), 1), **st); print(info)
    meta = {k: v for k, v in d.items() if k != 'candidates'}; meta['_note'] = d['_note'] + '; ONB exit = ON1S 3R BE1 R2 (US100 Overnight Hold Trail 2026-12-15)'
    fo = [c for c in out if c['ea'] != 'rel-strength']
    for name, cs in (('F13O', out), ('C13O', fo), ('C13ONG', fo)):
        (H / f'INPUTS-{name}.json').write_text(json.dumps(dict(meta, candidates=cs), separators=(',', ':')), encoding='utf-8')
    (H / 'LANES_O.json').write_text(json.dumps(info, indent=1))


if __name__ == '__main__': main()
