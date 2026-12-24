"""2026-12-23 owner: "mark DAX box light green and run the FTMO sim". Raw DAX 5 a.m. box (DAX 5am Box Raw 2026-12-23, MT5 native MAIN on DE30.exm1, 262 trades; initial stop = 7 x ATR from the
journal) as a profile lane: 1R = initial stop, 5-minute marks from the read-only DE30 M1 export, the profile's weekend / holiday flat, Exness commission $0.623 per lot added (custom
symbol charges none). Variant fixed before any run: ADD_DAX = current 12-EA profile (Best 1-Step Add Donchian 2026-12-21 INPUTS-S_3WG) + DAX box (13 EAs), every EA 0.5%.
Same engine as the NQ box / Larry Williams studies (Best 1-Step USDJPY Replace 2026-12-21 job, FTMO 1-Step guard as installed, $100k, MC 2,000, REINSTALL funded) + DE30 spec
(Core 7 Plus Stop). Rule (same as NQ box / LW): eligible = MC pass <=180 d at most 1 point below CUR and lost at most 1 point above; funded 3-year median must beat CUR's $103.9k by > 5%.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims"""
import gzip, importlib.util, json, re, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; RAW = B / 'DAX 5am Box Raw 2026-12-23'; DON = B / 'Best 1-Step Add Donchian 2026-12-21'
DE_SPEC = dict(contract=1, leverage=15, minimum=0.07, step=0.01, maximum=300); COM = 0.623
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C7 = load('c7p', B / 'Best 1-Step Core 7 Plus 2026-12-21/study.py'); ep = C7.ep; R = C7.R; summary = C7.summary


def lane(W, t0, t1):
    d = RAW / 'native/nw-DE30.exm1-MAIN-all'; T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    J = [float(a) for a in re.findall(r'DAXBOX (?:BUY|SELL) .*? dist ([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
    J = J[:len(J) // 2] if len(J) == 2 * len(T) else J; assert len(J) == len(T)
    m = np.load(B / 'DE40 Turnaround Tuesday Raw 2026-12-21/bars/DE30_m1.npy'); bt = m[:, 0].astype(np.int64); bc = m[:, 4]
    vs = [t['gross_profit'] / ((t['close_price'] - t['open_price']) * t['volume'] * (1 if t['side'] == 'Long' else -1)) for t in T if abs(t['close_price'] - t['open_price']) > 20]
    vmed = statistics.median(vs); out = []; st = defaultdict(int)
    for i, (t, dist) in enumerate(zip(T, J)):
        sd = 1 if t['side'] == 'Long' else -1; op, cl = ep(t['open_time']), ep(t['close_time']); sl = t['open_price'] - sd * dist
        if not (t0 <= op and cl < t1): st['outside_window'] += 1; continue
        mv = (t['close_price'] - t['open_price']) * sd; v = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 20 else vmed
        if not (0.5 < v / vmed < 2): v = vmed
        marks = []
        for mm in range(op - op % 300 + 300, cl, 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((bc[q] - t['open_price']) * sd) * v])
        c = dict(id=f'dax-5am-box|{i}', ea='dax-5am-box', symbol='DE30', position_id=i, op=op, cl=cl, side=t['side'], open_price=t['open_price'], close_price=t['close_price'], sl=sl, tp=0.0,
                 unit_risk=dist * v, source_volume=t['volume'], entry_unit_cost=-COM / 2, unit_gross=t['gross_profit'] / t['volume'], unit_commission=-COM, unit_swap=t['swap'] / t['volume'],
                 marks=marks, end_censored=False, source_forced_close_epoch=None, partial_exits=0)
        cls = W.sym_class('DE30')
        if W.in_flat(op, cls): st['removed_flat'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, weekend_flat_cut=True); st['cut_flat'] += 1
        out.append(c)
    return out, dict(st)


def stream():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8'))
    lx, st = lane(W, base['year_begin_epoch'], base['year_end_exclusive_epoch']); stops = sorted(R(c) for c in lx if abs(c['close_price'] - c['sl']) < 0.05 * abs(c['open_price'] - c['sl']))
    cs = sorted(base['candidates'] + lx, key=lambda c: (c['op'], c['ea'])); info = dict(lane=summary(lx), lane_transform=st, stop_out_median=stops[len(stops) // 2] if stops else None, stop_outs=len(stops),
                                                                                    profile=summary(cs), cur=summary(base['candidates']))
    days = defaultdict(float); dl = defaultdict(float)
    for c in base['candidates']: days[(c['cl'] or c['op']) // 86400] += R(c)
    for c in lx: dl[(c['cl'] or c['op']) // 86400] += R(c)
    k = sorted(set(days) | set(dl)); info['daily_corr_with_profile'] = round(float(np.corrcoef([days.get(x, 0) for x in k], [dl.get(x, 0) for x in k])[0, 1]), 3)
    d = dict(base, candidates=cs, _note=base['_note'] + '; + DAX 5 a.m. box raw (Best 1-Step Add DAX Box 2026-12-23)')
    for n in ('ADD_DAX', 'ADD_DAXNG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


def job(j):
    kind, name = j; REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); REP.H = H; SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); prev = S.T.splan_for
    def splan_for(window):
        plan = prev(window); plan['risk']['specs'].setdefault('DE30', dict(DE_SPEC)); return plan
    S.T.splan_for = splan_for
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    with ProcessPoolExecutor(3) as ex:
        for j in ex.map(job, [('fu', 'ADD_DAX'), ('ch', 'ADD_DAX'), ('ch', 'ADD_DAXNG')]): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
