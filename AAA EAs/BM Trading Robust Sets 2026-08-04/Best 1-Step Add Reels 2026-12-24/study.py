"""2026-12-24 owner: "find a best to fit those into current profile if possible" (the 4 tradebydata_en reel survivors, all LIGHT GREEN 2026-12-24).
Lanes from native MT5 Model 1 on the 24 h Exness-bar copies (*.exm1), 2020-01-01 -> 2026-12-19:
  JPY Monday buy 08:00-20:00 UTC (GBPJPY R5G, EURJPY R5) and gold first M5 candle buy (M9) have NO stop in the video -> the guard needs one: protective stop K x prior D1 ATR(14),
  K = 0.5 / 1.0, fixed before any run (EA input InpStopATR; FX Time Of Day Reels Raw / Gold Reels Raw *_S5 / *_S10). Gold London first-hour box (M1) has its own stop.
Lane choice fixed before the sims: per idea the stop version / pair with the higher dev (2020-01-01 -> 2023-12-19) lane R / closed DD; GBPJPY vs EURJPY = one pick (same trade, corr checked).
Lanes: 1R = initial order stop, 5-minute marks from the read-only M1 export (Reels Robustness 2026-12-24/bars), commission ADDED (custom symbols charge none): FX $2.5 / lot (= the
profile's USDJPY lanes), gold $5.5 / lot (= the profile's gold lanes); native swap kept (custom FX symbols have none: Monday 08-20 UTC is intraday). Weekend / holiday flat.
Engine spec for the JPY crosses: contract 100000, leverage 4000 (the frozen engine's margin = contract x price / leverage; 30 x ~135 JPY per USD -> margin ~= the real 1:30, +-25%).
Variants (every EA 0.5%): ADD_FX, ADD_M9, ADD_BOX (CUR + one lane), ADD_FXM9, ADD_ALL; *NG = no guard challenge. Frozen guarded FTMO 1-Step engine, $100k, MC 2,000, REINSTALL funded
(as the DAX box / US100 TT studies). Rule: pass <=180 d at most 1 point below CUR, lost at most 1 point above, funded 3 y median > CUR + 5%.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims"""
import importlib.util, json, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; DON = B / 'Best 1-Step Add Donchian 2026-12-21'; FX = B / 'FX Time Of Day Reels Raw 2026-12-24'; GR = B / 'Gold Reels Raw 2026-12-24'
BARS = B / 'Reels Robustness 2026-12-24/bars'; DEV_END = datetime(2023, 12, 19, tzinfo=timezone.utc).timestamp()
FX_SPEC = dict(contract=100000, leverage=4000, minimum=0.01, step=0.01, maximum=200)
def load(n, p): s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C7 = load('c7p', B / 'Best 1-Step Core 7 Plus 2026-12-21/study.py'); R, summary = C7.R, C7.summary
# (raw study dir, native key, profile symbol, ea name, commission per lot)
CANDS = {'GBPJPY_S5': (FX, 'nw-GBPJPY.exm1-R5G_S5-all', 'GBPJPY', 'gbpjpy-monday-buy', 2.5), 'GBPJPY_S10': (FX, 'nw-GBPJPY.exm1-R5G_S10-all', 'GBPJPY', 'gbpjpy-monday-buy', 2.5),
         'EURJPY_S5': (FX, 'nw-EURJPY.exm1-R5_S5-all', 'EURJPY', 'eurjpy-monday-buy', 2.5), 'EURJPY_S10': (FX, 'nw-EURJPY.exm1-R5_S10-all', 'EURJPY', 'eurjpy-monday-buy', 2.5),
         'M9_S5': (GR, 'nw-XAUUSD.exm1-M9_S5-all', 'XAUUSD', 'gold-first-m5-buy', 5.5), 'M9_S10': (GR, 'nw-XAUUSD.exm1-M9_S10-all', 'XAUUSD', 'gold-first-m5-buy', 5.5),
         'BOX': (GR, 'nw-XAUUSD.exm1-M1-all', 'XAUUSD', 'gold-london-box', 5.5)}


def bars(sym):
    m = np.load(BARS / f'{sym}_m1.npy'); return m[:, 0].astype(np.int64), m[:, 4]


def lane(k, W, t0, t1):
    d, key, sym, ea, com = CANDS[k]; BD = load('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD.H = d
    P = BD.positions(key); bt, bc = bars(sym); v0 = [BD.ppl(p) for p in P]; med = statistics.median([x for x in v0 if x and x > 0]); out = []; st = defaultdict(int)
    for i, (p, v) in enumerate(zip(P, v0)):
        cl = max(x[0] for x in p['exits'])
        if not (t0 <= p['op'] and cl < t1): st['outside_window'] += 1; continue
        if p['sl'] <= 0: st['no_stop'] += 1; continue
        v = v if v and v > 0 and abs(v / med - 1) < 0.5 else med; sd = p['side']; marks = []
        for mm in range(p['op'] - p['op'] % 300 + 300, cl, 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, float((bc[q] - p['fill']) * sd * v)])
        c = dict(id=f'{ea}|{i}', ea=ea, symbol=sym, position_id=i, op=p['op'], cl=cl, side='Long' if sd > 0 else 'Short', open_price=p['fill'], close_price=p['exits'][-1][1], sl=p['sl'], tp=p['tp'],
                 unit_risk=abs(p['fill'] - p['sl']) * v, source_volume=p['vol'], entry_unit_cost=-com / 2, unit_gross=p['gross'] / p['vol'], unit_commission=-com, unit_swap=p['swap'] / p['vol'],
                 marks=marks, end_censored=False, source_forced_close_epoch=None, partial_exits=len(p['exits']) - 1)
        cls = W.sym_class(sym)
        if W.in_flat(p['op'], cls): st['removed_flat'] += 1; continue
        f = W.first_flat(p['op'], cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; held = (f - p['op']) / max(cl - p['op'], 1)
            c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=c['unit_swap'] * held, weekend_flat_cut=True, close_price=p['fill'] + sd * ((mk[-1][1] / v) if mk else 0.0)); st['cut_flat'] += 1
        out.append(c)
    return out, dict(st)


def daily(cs):
    d = defaultdict(float)
    for c in cs: d[(c['cl'] or c['op']) // 86400] += R(c)
    return d


def corr(a, b):
    x = sorted(set(a) | set(b)); return round(float(np.corrcoef([a.get(q, 0) for q in x], [b.get(q, 0) for q in x])[0, 1]), 3)


def stream():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((DON / 'INPUTS-S_3WG.json').read_text(encoding='utf-8')); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    cur = base['candidates']; d0 = daily(cur); info = dict(lanes={}, picks={}, profiles=dict(CUR=summary(cur))); L = {}
    for k in CANDS:
        L[k], st = lane(k, W, t0, t1); stops = [R(c) for c in L[k] if abs(c['close_price'] - c['sl']) <= 0.05 * abs(c['open_price'] - c['sl'])]
        dv = summary(L[k], None, DEV_END)
        info['lanes'][k] = dict(summary(L[k]), dev=dv, dev_r_per_dd=round(dv['total_r'] / max(dv['closed_dd_r'], 1e-9), 3) if dv.get('trades') else None, transform=st,
                                stop_median=round(statistics.median(stops), 3) if stops else None, n_stops=len(stops), daily_corr_with_profile=corr(d0, daily(L[k])))
    info['corr_gbpjpy_eurjpy'] = corr(daily(L['GBPJPY_S10']), daily(L['EURJPY_S10'])); info['corr_m9_box'] = corr(daily(L['M9_S10']), daily(L['BOX']))
    pk = lambda ks: max(ks, key=lambda k: info['lanes'][k]['dev_r_per_dd'])  # noqa: E731  frozen pick rule
    fx, m9 = pk(['GBPJPY_S5', 'GBPJPY_S10', 'EURJPY_S5', 'EURJPY_S10']), pk(['M9_S5', 'M9_S10']); info['picks'] = dict(FX=fx, M9=m9, BOX='BOX')
    for name, ks in (('ADD_FX', [fx]), ('ADD_M9', [m9]), ('ADD_BOX', ['BOX']), ('ADD_FXM9', [fx, m9]), ('ADD_ALL', [fx, m9, 'BOX'])):
        cs = sorted(cur + [c for k in ks for c in L[k]], key=lambda c: (c['op'], c['ea'])); info['profiles'][name] = dict(summary(cs), lanes=ks)
        d = dict(base, candidates=cs, _note=base['_note'] + f'; {name} = CUR + {ks} (Best 1-Step Add Reels 2026-12-24)')
        for n in (name, name + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(dict(picks=info['picks'], lanes={k: {x: v[x] for x in ('trades', 'per_month', 'total_r', 'pf', 'closed_dd_r', 'worst_day_r', 'dev_r_per_dd', 'stop_median', 'daily_corr_with_profile') if x in v} for k, v in info['lanes'].items()}, corr_gbpjpy_eurjpy=info['corr_gbpjpy_eurjpy'], corr_m9_box=info['corr_m9_box'], profiles={k: {x: v.get(x) for x in ('trades', 'per_month', 'total_r', 'pf', 'closed_dd_r', 'worst_day_r')} for k, v in info['profiles'].items()}), indent=1))


def job(j):
    kind, name = j; REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); REP.H = H; SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); prev = S.T.splan_for
    def splan_for(window):
        plan = prev(window)
        for s in ('GBPJPY', 'EURJPY'): plan['risk']['specs'].setdefault(s, dict(FX_SPEC))
        return plan
    S.T.splan_for = splan_for
    if kind == 'ch': F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return j


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    names = sys.argv[2].split(',') if len(sys.argv) > 2 else ['ADD_FX', 'ADD_M9', 'ADD_BOX', 'ADD_FXM9', 'ADD_ALL']
    J = [j for n in names for j in (('ch', n), ('fu', n), ('ch', n + 'NG'))]
    with ProcessPoolExecutor(3) as ex:
        for j in ex.map(job, J): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
