"""2026-12-22 owner: saved profile idea "Core 7 + USDJPY G7 + Turnaround Tuesday" -> TT now with a protective stop (Turnaround Tuesday Stop 2026-12-22, MAIN = 2 x D1 ATR(14), frozen
before any run; native SL20 run, 158 trades from 2020, parity with the raw rule 158/158 identical trades). Profiles fixed before any sim:
  C7G7TS = Core 7 (Nasdaq 5M, USDJPY London, Overnight Bias ORB, Gold Breakout QL, Morning Momentum, USDJPY Gotobi, Nasdaq Efficiency Breakout) + G7 (full 0.5%) + TT with stop
  C8G7TS = the same + Gold Donchian Scalper (now in the installed profile, +43R since 2020)
  C8G7   = C8G7TS without TT (to show what TT itself adds)
  CUR    = the installed 12-EA profile: results reused (F1P-S_3WG in Best 1-Step Add Donchian 2026-12-21, F1F-CUR 30-day in Best 1-Step Payout 30 Days 2026-12-21).
Engines: frozen sims of Best 1-Step 13 Since 2019 (FTMO 1-Step guard as installed, $100k, 0.5% per EA, MC 2,000), window 2020-01-01 -> 2026-12-15 as Best 1-Step USDJPY Replace,
funded REINSTALL with 30-day reward cycle as Best 1-Step Payout 30 Days. Every EA at the full 0.5%.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" streams | sims [workers]"""
import gzip, importlib.util, json, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
C7P = B / 'Best 1-Step Core 7 Plus 2026-12-21'; TTS = B / 'Turnaround Tuesday Stop 2026-12-22'; TTR = B / 'DE40 Turnaround Tuesday Raw 2026-12-21'
MG = B / 'Best 1-Step USDJPY Merged 2026-12-20'; BASE = B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json'
DROP = {'us100-selective-orb-v3', 'xau-rsi-vwap', 'ema3', 'orb-volume-profile-volume-confirmed'}
PROFILES = {'C7G7TS': ('donchian-scalper-xau',), 'C8G7TS': (), 'C8G7': ()}
DE_SPEC = dict(contract=1, leverage=15, minimum=0.07, step=0.01, maximum=300); CYCLE = 30


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


C7 = load('c7p', C7P / 'study.py'); ep = C7.ep; R = C7.R; summary = C7.summary


def tt_lane(W, t0, t1):
    TS = load('tts', TTS / 'study.py'); SL = TS.order_sl('SL20')
    T = sorted(json.loads(gzip.open(TTS / 'native/nw-DE30-SL20-all/trades.json.gz').read()), key=lambda t: t['open_time'])
    m = np.load(TTR / 'bars/DE30_m1.npy'); bt = m[:, 0].astype(np.int64); bc = m[:, 4]
    vs = [t['gross_profit'] / ((t['close_price'] - t['open_price']) * t['volume']) for t in T if abs(t['close_price'] - t['open_price']) > 20]
    vmed = statistics.median(vs); out = []; st = defaultdict(int)
    for i, t in enumerate(T):
        op, cl = ep(t['open_time']), ep(t['close_time']); sl = SL[t['open_time']]
        if not (t0 <= op and cl < t1): st['outside_window'] += 1; continue
        mv = t['close_price'] - t['open_price']; v = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 20 else vmed
        if not (0.5 < v / vmed < 2): v = vmed
        marks = []
        for mm in range(op - op % 300 + 300, cl, 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, float(max(bc[q], sl) - t['open_price']) * v])
        c = dict(id=f'turnaround-tuesday-de40|{i}', ea='turnaround-tuesday-de40', symbol='DE30', position_id=i, op=op, cl=cl, side='Long', open_price=t['open_price'],
                 close_price=t['close_price'], sl=sl, tp=0.0, unit_risk=(t['open_price'] - sl) * v, source_volume=t['volume'],
                 entry_unit_cost=0.5 * t['commission'] / t['volume'], unit_gross=t['gross_profit'] / t['volume'], unit_commission=t['commission'] / t['volume'],
                 unit_swap=t['swap'] / t['volume'], marks=marks, end_censored=False, source_forced_close_epoch=None, partial_exits=0)
        cls = W.sym_class('DE30')
        if W.in_flat(op, cls): st['removed_flat'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; held = (f - op) / max(cl - op, 1)
            c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, unit_swap=c['unit_swap'] * held, weekend_flat_cut=True,
                     close_price=t['open_price'] + ((mk[-1][1] / v) if mk else 0.0)); st['cut_flat'] += 1
        out.append(c)
    return out, dict(st)


def streams():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py')
    base = json.loads(BASE.read_text(encoding='utf-8')); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']
    tt, st = tt_lane(W, t0, t1); stops = sorted(R(c) for c in tt if abs(c['close_price'] - c['sl']) < 0.05 * (c['open_price'] - c['sl']))
    print('TT', len(tt), st, 'R', round(sum(R(c) for c in tt), 1), 'stop-out median', round(stops[len(stops) // 2], 3), len(stops))
    g7 = [c for c in json.loads((MG / 'INPUTS-NEWF.json').read_text(encoding='utf-8'))['candidates'] if c['ea'] == 'usdjpy-breakout-nyc' and t0 <= c['op'] and (c['cl'] or c['op']) < t1]
    keep = [c for c in base['candidates'] if c['ea'] not in DROP]
    sets = dict(CUR=base['candidates'], C7G7TS=[c for c in keep if c['ea'] != 'donchian-scalper-xau'] + g7 + tt, C8G7TS=keep + g7 + tt, C8G7=keep + g7)
    info = dict(per_ea={}, profiles={}, tt_lane=st)
    for ea in sorted({c['ea'] for c in sets['C8G7TS']} | {c['ea'] for c in base['candidates']}):
        info['per_ea'][ea] = summary([c for c in base['candidates'] + g7 + tt if c['ea'] == ea])
    for k, cs in sets.items():
        cs = sorted(cs, key=lambda c: (c['op'], c['ea']))
        info['profiles'][k] = dict(eas=len({c['ea'] for c in cs}), all=summary(cs), years={str(y): summary(cs, int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp()), int(datetime(y + 1, 1, 1, tzinfo=timezone.utc).timestamp())).get('total_r') for y in range(2020, 2027)})
        if k != 'CUR':
            d = dict(base, candidates=cs, _note=base['_note'] + f'; 2026-12-22 profile {k} (Best 1-Step Core 7 Plus Stop 2026-12-22/study.py)')
            (H / f'INPUTS-{k}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
            (H / f'INPUTS-{k}NG.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
        print(k, info['profiles'][k]['eas'], info['profiles'][k]['all'], info['profiles'][k]['years'])
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8')
    for ea, v in info['per_ea'].items(): print(f'{ea:40s}', v)


def job(j):
    kind, name = j; REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); prev = S.T.splan_for

    def splan_for(window):
        plan = prev(window); plan['risk']['specs'].setdefault('DE30', dict(DE_SPEC)); return plan
    S.T.splan_for = splan_for
    if kind == 'ch': F1.main(name, '0.50'); return j
    S.C.P.FIRST_AFTER = CYCLE; g.make_funded = SM.patch(g, g.make_funded, [('timedelta(days=14)', f'timedelta(days={CYCLE})')])
    rows = []; one = g.funded_one
    def rec(*a, **k): r = one(*a, **k); rows.append(r); return r
    g.funded_one = rec; g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    mc = rows[-S.C.P.PATHS:]; pays = [x for x in mc if x['payouts']]; per = [x['income'] / x['payouts'] for x in pays]
    f = H / f'F1F-{name}-0.50-REINSTALL.json'; out = json.loads(f.read_text()); out['payout_cycle_days'] = CYCLE
    out['mc_payouts'] = dict(paths_with_payout=round(len(pays) / len(mc), 4), avg_payout_per_30d_mean=round(statistics.mean(per), 2), avg_payout_per_30d_median=round(statistics.median(per), 2),
                             first_payout_day_median=statistics.median(x['first_payout_day'] for x in pays), first_payout_median=round(statistics.median(x['first_payout'] for x in pays), 2))
    f.write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); return j


JOBS = [(k, p) for p in PROFILES for k in ('ch', 'fu')] + [('ch', 'C8G7TSNG'), ('ch', 'C7G7TSNG')]
def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


def sims(workers):
    todo = [j for j in JOBS if not out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'streams': streams()
    elif a == 'sims': sims(int(sys.argv[2]) if len(sys.argv) > 2 else 8)
