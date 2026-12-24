"""2026-12-23 owner: "do it" -> FTMO profile sim with the two US500 versions that passed the raw screen in Nasdaq EAs On Other Indices 2026-12-23 (Overnight Bias ORB and Nasdaq
Efficiency Breakout, installed EX5s unchanged, native Model 1 on US500.exm1 = Exness US500 M1 bars with 24 h sessions). Lanes as Best 1-Step 13 Since 2019 build.py lane(): 1R = initial
order SL, 5-minute marks from the read-only US500.exm1 M1 export, Exness commission $0.25 per lot round trip added (custom symbol charges none), weekend / holiday flat.
Variants fixed before any run (current 12-EA profile = Best 1-Step Add Donchian 2026-12-21 INPUTS-S_3WG): ADD_SPONB (+ ONB US500), ADD_SPNEB (+ NEB US500), ADD_SPBOTH (+ both).
Engine / rule as DAX box: Best 1-Step USDJPY Replace job, FTMO 1-Step guard as installed, $100k, 0.5% per EA, MC 2,000, REINSTALL funded; eligible = pass <=180 d at most 1 point below CUR
and lost at most 1 point above; funded 3-year median must beat CUR $103.9k by > 5%. Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims"""
import importlib.util, json, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; IDX = B / 'Nasdaq EAs On Other Indices 2026-12-23'; DON = B / 'Best 1-Step Add Donchian 2026-12-21'
COM = 0.25; BIN = Path.home() / 'AppData/Roaming/MetaQuotes/Terminal/Common/Files/CalyxDuka/US500_exm1_close.bin'
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C7 = load('c7p', B / 'Best 1-Step Core 7 Plus 2026-12-21/study.py'); R = C7.R; summary = C7.summary
BD = load('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD.H = IDX
LANES = {'overnight-bias-orb': 'us500-overnight-bias-orb', 'nasdaq-efficiency-breakout': 'us500-nasdaq-efficiency-breakout'}


def lane(key, W, bt, bc, t0, t1):
    P = BD.positions(f'US500.exm1-{key}'); v0 = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v0 if x and x > 0]); out = []; st = defaultdict(int); ea = LANES[key]
    for i, (p, v) in enumerate(zip(P, v0)):
        if not (t0 <= p['op'] < t1): st['outside_window'] += 1; continue
        if p['sl'] <= 0: st['no_stop'] += 1; continue
        v = v if v and v > 0 and abs(v / med - 1) < 0.5 else med; cl = max(x[0] for x in p['exits']); marks = []
        for mm in range(p['op'] - p['op'] % 300 + 300, min(cl, int(t1)), 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((bc[q] - p['fill']) * p['side'] * v)])
        c = dict(id=f'{ea}|{i}', ea=ea, symbol='US500', position_id=i, op=p['op'], cl=cl if cl < t1 else None, side='Long' if p['side'] > 0 else 'Short', open_price=p['fill'],
                 close_price=p['exits'][-1][1], sl=p['sl'], tp=p['tp'], unit_risk=abs(p['fill'] - p['sl']) * v, source_volume=p['vol'], entry_unit_cost=-COM / 2,
                 unit_gross=p['gross'] / p['vol'], unit_commission=-COM, unit_swap=p['swap'] / p['vol'], marks=marks, end_censored=cl >= t1, source_forced_close_epoch=None,
                 partial_exits=len(p['exits']) - 1)
        cls = W.sym_class('US500')
        if W.in_flat(p['op'], cls): st['removed_flat'] += 1; continue
        f = W.first_flat(p['op'], cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; held = (f - p['op']) / max(cl - p['op'], 1)
            c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=c['unit_swap'] * held, weekend_flat_cut=True,
                     close_price=p['fill'] + p['side'] * ((mk[-1][1] / v) if mk else 0.0)); st['cut_flat'] += 1
        out.append(c)
    return out, dict(st)


def stream():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8')); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    a = np.fromfile(BIN, dtype=np.dtype([('t', '<i8'), ('c', '<f8')])); bt, bc = a['t'], a['c']
    L = {}; info = dict(lanes={}, profiles={})
    for k in LANES:
        L[k], st = lane(k, W, bt, bc, t0, t1); stops = sorted(R(c) for c in L[k] if c['partial_exits'] == 0 and abs(c['close_price'] - c['sl']) <= 0.05 * abs(c['open_price'] - c['sl']))
        info['lanes'][LANES[k]] = dict(summary(L[k]), transform=st, stop_median=round(stops[len(stops) // 2], 3) if stops else None, n_stops=len(stops))
    cur = base['candidates']; d0 = defaultdict(float)
    for c in cur: d0[(c['cl'] or c['op']) // 86400] += R(c)
    sets = dict(CUR=cur, ADD_SPONB=cur + L['overnight-bias-orb'], ADD_SPNEB=cur + L['nasdaq-efficiency-breakout'], ADD_SPBOTH=cur + L['overnight-bias-orb'] + L['nasdaq-efficiency-breakout'])
    for k, cs in sets.items():
        cs = sorted(cs, key=lambda c: (c['op'], c['ea'])); info['profiles'][k] = summary(cs)
        if k != 'CUR':
            d = dict(base, candidates=cs, _note=base['_note'] + f'; {k} (Best 1-Step Add US500 2026-12-23)')
            (H / f'INPUTS-{k}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    for k, cs in L.items():
        d1 = defaultdict(float)
        for c in cs: d1[(c['cl'] or c['op']) // 86400] += R(c)
        x = sorted(set(d0) | set(d1)); info['lanes'][LANES[k]]['daily_corr_with_profile'] = round(float(np.corrcoef([d0.get(q, 0) for q in x], [d1.get(q, 0) for q in x])[0, 1]), 3)
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


def job(j):
    kind, name = j; REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); REP.H = H; SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); prev = S.T.splan_for
    def splan_for(window):
        p = prev(window); sp = p['risk']['specs']; sp.setdefault('US500', dict(sp['USTEC'])); return p
    S.T.splan_for = splan_for
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    J = [(k, n) for n in ('ADD_SPONB', 'ADD_SPNEB', 'ADD_SPBOTH') for k in ('ch', 'fu')]
    with ProcessPoolExecutor(3) as ex:
        for j in ex.map(job, J): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
