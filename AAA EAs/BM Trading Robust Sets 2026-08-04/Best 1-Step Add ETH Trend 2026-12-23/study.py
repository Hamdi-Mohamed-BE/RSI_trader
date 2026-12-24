"""2026-12-23 owner: "run with profile with guard and without and show is it worth adding" + "find best way to add it if possible".
ETH 30-day trend lane (ETH 30 Day Trend Raw 2026-12-23, native Exness ETHUSD trades from 2020) added to the installed 12-EA Best 1-Step profile.
FROZEN BEFORE ANY SIM (profile engines need a stop; the raw rule has none):
  assumed protective stop = K x D1 ATR(14) (UTC days, the 14 closed days before the entry day) from the native entry price; a stop-out closes the trade
  (M1 bid bars; shorts use bid + bar spread) and the lane is flat until the next native trade (the raw rule's own next flip). Swap scaled by time held.
  Commission per lot from the native trade. Sized at the full 0.5% to that stop like every EA. Crypto = no weekend / holiday flat (helper: no session break).
  Variants: ELF3 (long/flat, K 3) ELS3 (long/short, K 3) ELF2 (long/flat, K 2) ELF4 (long/flat, K 4) ESW3 (ELF3 replacing US100 Selective ORB V3, the
  smallest contributor). CUR results reused from Best 1-Step Core 7 Plus Stop 2026-12-22 (same engines / window).
  Pick rule: guarded FTMO 1-Step pass <= 180 d within 1 point of CUR and lost challenges not higher than CUR + 0.5 point; among those, highest funded
  3-year median. None qualifies -> not worth adding.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" streams | sims [workers]"""
import gzip, importlib.util, json, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
ETH = B / 'ETH 30 Day Trend Raw 2026-12-23'; C7S = B / 'Best 1-Step Core 7 Plus Stop 2026-12-22'; BASE = B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json'
ETH_SPEC = dict(contract=1, leverage=1, minimum=0.1, step=0.01, maximum=1000); CYCLE = 30
VARS = dict(ELF3=('LF', 3.0, False), ELS3=('MAIN', 3.0, False), ELF2=('LF', 2.0, False), ELF4=('LF', 4.0, False), ESW3=('LF', 3.0, True))


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


C7 = load('c7s', C7S / 'study.py'); ep = C7.ep; R = C7.R; summary = C7.summary


def eth_lane(variant, K, t0, t1):
    m = np.load(H / 'bars/ETHUSD_m1.npy'); bt = m[:, 0].astype(np.int64); o, h, l, c, sp = m[:, 1], m[:, 2], m[:, 3], m[:, 4], m[:, 6] * 0.01
    day = bt // 86400; ud, first = np.unique(day, return_index=True); last = np.r_[first[1:] - 1, len(bt) - 1]
    dh = np.maximum.reduceat(h, first); dl = np.minimum.reduceat(l, first); dc = c[last]
    tr = np.r_[dh[0] - dl[0], np.maximum(dh[1:], dc[:-1]) - np.minimum(dl[1:], dc[:-1])]
    T = sorted(json.loads(gzip.open(ETH / f'native/nw-ETHUSD-{variant}-all/trades.json.gz').read()), key=lambda t: t['open_time'])
    out = []; st = defaultdict(int)
    for i, t in enumerate(T):
        op, cl = ep(t['open_time']), ep(t['close_time'])
        if not (t0 <= op and cl < t1): st['outside_window'] += 1; continue
        k = np.searchsorted(ud, op // 86400)                     # days strictly before the entry day
        if k < 15: st['no_atr'] += 1; continue
        atr = float(tr[k - 14:k].mean()); s = 1 if t['side'] == 'Long' else -1; e = t['open_price']; sl = e - s * K * atr
        a, b = np.searchsorted(bt, op, 'right'), np.searchsorted(bt, cl, 'left'); xp, xt = t['close_price'], cl
        for q in range(a, b):
            if s > 0 and l[q] <= sl: xp, xt = (min(o[q], sl), int(bt[q])); break
            if s < 0 and h[q] + sp[q] >= sl: xp, xt = (max(o[q] + sp[q], sl), int(bt[q])); break
        stopped = xt != cl; st['stopped' if stopped else 'kept'] += 1
        v = t['volume']; held = (xt - op) / max(cl - op, 1)
        marks = []
        for mm in range(op - op % 300 + 300, xt, 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: px = c[q] + (sp[q] if s < 0 else 0.0); marks.append([mm, float(s * (px - e))])
        out.append(dict(id=f'eth-30d-trend|{variant}|{i}', ea='eth-30d-trend', symbol='ETHUSD', position_id=i, op=op, cl=xt, side=t['side'], open_price=e, close_price=float(xp),
                        sl=float(sl), tp=0.0, unit_risk=float(K * atr), source_volume=v, entry_unit_cost=0.5 * t['commission'] / v,
                        unit_gross=float(s * (xp - e)), unit_commission=t['commission'] / v, unit_swap=t['swap'] / v * held, marks=marks, end_censored=False,
                        source_forced_close_epoch=None, partial_exits=0, assumed_stop_hit=stopped))
    return out, dict(st)


def streams():
    base = json.loads(BASE.read_text(encoding='utf-8')); t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']; info = dict(lanes={}, profiles={})
    info['profiles']['CUR'] = dict(eas=12, all=summary(base['candidates']))
    for k, (var, K, swap) in VARS.items():
        lane, st = eth_lane(var, K, t0, t1); info['lanes'][k] = dict(stats=st, all=summary(lane), years={str(y): summary(lane, int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp()), int(datetime(y + 1, 1, 1, tzinfo=timezone.utc).timestamp())).get('total_r') for y in range(2020, 2027)})
        keep = [c for c in base['candidates'] if not (swap and c['ea'] == 'us100-selective-orb-v3')]; cs = sorted(keep + lane, key=lambda c: (c['op'], c['ea']))
        info['profiles'][k] = dict(eas=len({c['ea'] for c in cs}), all=summary(cs), years={str(y): summary(cs, int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp()), int(datetime(y + 1, 1, 1, tzinfo=timezone.utc).timestamp())).get('total_r') for y in range(2020, 2027)})
        d = dict(base, candidates=cs, _note=base['_note'] + f'; 2026-12-23 profile {k} (Best 1-Step Add ETH Trend 2026-12-23/study.py)')
        for n in (k, k + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
        print(k, 'lane', st, info['lanes'][k]['all'], info['lanes'][k]['years']); print('   profile', info['profiles'][k]['all'])
    print('CUR', info['profiles']['CUR']['all'])
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8')


def job(j):
    kind, name = j; REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py'); SM = REP.load('s13', REP.S13 / 'sims.py'); SM.H = H
    SM.SIM_START, SM.END, SM.SEG = REP.START, REP.END, REP.SEG; SM.STREAM[name] = name
    g, S, F1 = SM.engines(name); prev = S.T.splan_for

    def splan_for(window):
        plan = prev(window); plan['risk']['specs'].setdefault('ETHUSD', dict(ETH_SPEC)); return plan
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


JOBS = [(k, p) for p in VARS for k in ('ch', 'fu')] + [('ch', p + 'NG') for p in VARS]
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
