"""2026-12-24 owner: "find best way to add this (Turnaround Tuesday US100) to FTMO if possible and show me results".
The guard refuses positions without SL -> the stop version frozen 2026-12-22 for DE40 (`Turnaround Tuesday Stop 2026-12-22/`, EA v1.10, InpStopATR 2.0 = stop at entry - 2 x D1 ATR(14),
on DE40 158/158 trades identical to the no-stop rule). Native MT5 Model 1 on USTEC.exm1 (Exness M1 bars, 24 h sessions; Christmas session problem), 2020-01-01 -> 2026-12-19:
  SL20  = Monday dip below D1 SMA40 (the tested rule) + 2 ATR stop;   NSL20 = every Monday (no SMA) + 2 ATR stop (more total R in the raw test).
Lanes (symbol USTEC, so the guard's symbol cap applies with the other Nasdaq bots): 1R = initial order stop, 5-minute marks from the read-only USTEC.exm1 export, commission $0.625 / lot,
weekend / holiday flat. Variants fixed before the sims: ADD_TT (current 12 + SL20), ADD_TTN (current 12 + NSL20); every EA 0.5%. Engine / rule as the DAX box and US500 studies.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" native | stream | sims"""
import importlib.util, json, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; DON = B / 'Best 1-Step Add Donchian 2026-12-21'; STOPEA = B / 'Turnaround Tuesday Stop 2026-12-22/EA/Turnaround Tuesday Stop Research EA'
COM = 0.625; BIN = Path.home() / 'AppData/Roaming/MetaQuotes/Terminal/Common/Files/CalyxDuka/USTEC.exm1_ohlc.bin'
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
VAR = {'SL20': {'InpEntryWeekday': '1', 'InpUseSMA': 'true', 'InpStopATR': '2.0'}, 'NSL20': {'InpEntryWeekday': '1', 'InpUseSMA': 'false', 'InpStopATR': '2.0'}}
EAN = {'SL20': 'turnaround-tuesday-us100', 'NSL20': 'turnaround-tuesday-us100-every-monday'}


def native():
    sys.argv = ['x', 'native', ','.join(VAR), 'USTEC.exm1', 'nobh']
    R0 = load('itt', B / 'Index Turnaround Tuesday Raw 2026-12-24/study.py'); R0.H = H; R0.SRC = STOPEA.with_suffix('.mq5'); R0.EX5 = STOPEA.with_suffix('.ex5'); R0.V = VAR
    R0.native()
    for k in VAR:
        rows = R0.rows_of(k); r = [x['r'] for x in rows]; print(k, 'trades', len(r), 'net $', round(sum(x['net'] for x in rows), 1))


def lane(k, W, bt, bc, t0, t1):
    BD = load('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD.H = H
    P = BD.positions(f'nw-USTEC.exm1-{k}-all')
    v0 = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v0 if x and x > 0]); out = []; st = defaultdict(int); ea = EAN[k]
    for i, (p, v) in enumerate(zip(P, v0)):
        if not (t0 <= p['op'] < t1): st['outside_window'] += 1; continue
        if p['sl'] <= 0: st['no_stop'] += 1; continue
        v = v if v and v > 0 and abs(v / med - 1) < 0.5 else med; cl = max(x[0] for x in p['exits']); marks = []
        for mm in range(p['op'] - p['op'] % 300 + 300, min(cl, int(t1)), 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((bc[q] - p['fill']) * p['side'] * v)])
        c = dict(id=f'{ea}|{i}', ea=ea, symbol='USTEC', position_id=i, op=p['op'], cl=cl if cl < t1 else None, side='Long', open_price=p['fill'], close_price=p['exits'][-1][1], sl=p['sl'], tp=0.0,
                 unit_risk=abs(p['fill'] - p['sl']) * v, source_volume=p['vol'], entry_unit_cost=-COM / 2, unit_gross=p['gross'] / p['vol'], unit_commission=-COM, unit_swap=p['swap'] / p['vol'],
                 marks=marks, end_censored=cl >= t1, source_forced_close_epoch=None, partial_exits=len(p['exits']) - 1)
        cls = W.sym_class('USTEC')
        if W.in_flat(p['op'], cls): st['removed_flat'] += 1; continue
        f = W.first_flat(p['op'], cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; held = (f - p['op']) / max(cl - p['op'], 1)
            c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=c['unit_swap'] * held, weekend_flat_cut=True, close_price=p['fill'] + ((mk[-1][1] / v) if mk else 0.0)); st['cut_flat'] += 1
        out.append(c)
    return out, dict(st)


def stream():
    C7 = load('c7p', B / 'Best 1-Step Core 7 Plus 2026-12-21/study.py'); R, summary = C7.R, C7.summary
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8')); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    a = np.fromfile(BIN, dtype=np.dtype([('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8')])); bt, bc = a['t'], a['c']
    cur = base['candidates']; d0 = defaultdict(float); info = dict(lanes={}, profiles=dict(CUR=summary(cur)))
    for c in cur: d0[(c['cl'] or c['op']) // 86400] += R(c)
    for k, name in (('SL20', 'ADD_TT'), ('NSL20', 'ADD_TTN')):
        L, st = lane(k, W, bt, bc, t0, t1); stops = [R(c) for c in L if abs(c['close_price'] - c['sl']) <= 0.05 * abs(c['open_price'] - c['sl'])]
        d1 = defaultdict(float)
        for c in L: d1[(c['cl'] or c['op']) // 86400] += R(c)
        x = sorted(set(d0) | set(d1))
        info['lanes'][EAN[k]] = dict(summary(L), transform=st, stop_median=round(statistics.median(stops), 3) if stops else None, n_stops=len(stops),
                                     daily_corr_with_profile=round(float(np.corrcoef([d0.get(q, 0) for q in x], [d1.get(q, 0) for q in x])[0, 1]), 3))
        cs = sorted(cur + L, key=lambda c: (c['op'], c['ea'])); info['profiles'][name] = summary(cs)
        d = dict(base, candidates=cs, _note=base['_note'] + f'; {name} (Best 1-Step Add US100 TT 2026-12-24)')
        for n in (name, name + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


def job(j):
    kind, name = j; REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); REP.H = H; SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name)
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'native': native()
    elif a == 'stream': stream()
    else:
        J = [('ch', 'ADD_TT'), ('fu', 'ADD_TT'), ('ch', 'ADD_TTN'), ('fu', 'ADD_TTN'), ('ch', 'ADD_TTNG'), ('ch', 'ADD_TTNNG')]
        with ProcessPoolExecutor(3) as ex:
            for j in ex.map(job, J): print('finished', *j, flush=True)
        print('ALL DONE', flush=True)
