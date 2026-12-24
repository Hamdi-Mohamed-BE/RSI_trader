"""Stage 6 for the pick and raw (PLAN.md). python stage6.py"""
import json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import search as X
E, S, R = X.E, X.S, X.R

def parse(k): return parse_any(dict(x.split('=') for x in k.split('|')))

def run(c, wins, flip_seed=None):
    rng = np.random.default_rng(flip_seed) if flip_seed is not None else None; out = []
    for w in wins:
        t, b, a = E.load(w['id'])
        if len(t) < 5000: continue
        rel = int(np.datetime64(w['release_utc'][:19]).astype('datetime64[ms]').astype(np.int64)); A = E.atr(t, b, rel)
        if not A: continue
        if rng is not None:
            # same entry time / stop / exit; side by coin (threshold check kept so the same days trade)
            d0 = X.presser(t, b, a, rel, A, c)
            if not d0: continue
            s = int(rng.choice([-1, 1])); cc = dict(c, side='L' if s > 0 else 'S')
            d = X.presser(t, b, a, rel, A, dict(cc, thr=0)) if s != d0['side'] else d0
            if d and d['side'] != s: d = None
            if d is None: d = forced(t, b, a, rel, A, c, s)
        else: d = X.presser(t, b, a, rel, A, c)
        if d: d['id'] = w['id']; out.append(d)
    return out

def forced(t, b, a, rel, A, c, s):
    """random-direction copy: enter at the decision time on side s with the same stop rule / target / exit."""
    MIN = E.MIN; i30 = E.first(t, rel + 30 * MIN); i, px = E.market(t, b, a, s, rel + c['dec'] * MIN, E.BASE)
    if i is None or i30 is None: return None
    if c['stop'] == 'OPP':
        seg = b[i30:E.first(t, rel + c['dec'] * MIN)]; opp = float(seg.min() if s > 0 else seg.max()); stop = opp if s * (px - opp) >= 2 * A else px - s * 2 * A
    else: stop = px - s * float(c['stop'][1:]) * A
    dist = abs(px - stop); tgt = px + s * c['tgt'] * dist if c['tgt'] else None
    k, o, why = X.manage(t, b, a, s, i, px, stop, tgt, c['be'], rel + c['ex'] * MIN, E.BASE)
    return dict(rel=rel, open_ms=int(t[i]), close_ms=int(t[k]), side=s, entry=px, stop_dist=dist, tgt_dist=c['tgt'] * dist if c['tgt'] else None,
                r=(s * (o - px) - E.COMM) / dist, cost_r=(E.COMM + float(a[i] - b[i])) / dist, reason=why)

def year(d): return datetime.fromtimestamp(d['rel'] / 1000, timezone.utc).year

def full(name, k, bars, L):
    c = parse(k); ev = X.events(); tr = sorted(run(c, ev), key=lambda d: d['close_ms'])
    _, ctrl_all = S.windows(); ctrl = [w for w in ctrl_all if w['kind'] == 'FOMC' and X.ms(X.START) <= X.ms(w['release_utc'][:10]) < X.ms(X.END)]
    r = [d['r'] for d in tr]; cost = [d['cost_r'] for d in tr]
    yrs = {}
    for d in tr: yrs[year(d)] = round(yrs.get(year(d), 0) + d['r'], 2)
    q = [dict(open_epoch=d['open_ms'] // 1000, side=d['side'], stop=d['stop_dist'], target=d['tgt_dist'], hold_seconds=(d['close_ms'] - d['open_ms']) // 1000, r=d['r']) for d in tr]
    ev_r = sorted((d['r'] for d in tr), reverse=True)
    s = dict(key=k, split={p: X.stats(tr, *X.SPLIT[p]) for p in X.SPLIT}, all=X.stats(tr, X.START, X.END), last12=X.stats(tr, '2025-12-05', '2026-12-05'), years=yrs,
             exits={w: sum(d['reason'] == w for d in tr) for w in ('stop', 'target', 'time')}, longs=round(sum(d['r'] for d in tr if d['side'] > 0), 2),
             shorts=round(sum(d['r'] for d in tr if d['side'] < 0), 2), without_best5=round(sum(ev_r[5:]), 2),
             mc=R.three_monte_carlo(r), mc_1y=R.three_monte_carlo(r, horizon=8), cost_stress=R.cost_stress(r, cost),
             random_entry=R.random_entry_control(q, bars, cost_r=float(np.mean(cost))),
             random_direction=[X.stats(run(c, ev, flip_seed=sd), X.START, X.END) for sd in range(20261209, 20261214)],
             control_nonevent=X.stats(run(c, ctrl), X.START, X.END))
    m = s['mc']; print(name, s['all'], s['split'], 'MC', m['resample']['red_pct'], m['randomize']['both']['red_pct'],
                       'RE', s['random_entry']['p_value'], 'cost', s['cost_stress']['verdict'], flush=True)
    return s

def main():
    sel = json.loads((H / 'SELECT.json').read_text()); L = json.loads((H / 'LEDGERS.json').read_text())
    bars = [b for b in S.bars_m1() if b[0] >= 1577836800]
    out = dict(pick=full('PICK', sel['pick'], bars, L), raw=full('RAW', sel['raw']['key'], bars, L))
    t0, t1 = X.ms('2020-01-01') // 1000, X.ms('2024-12-05') // 1000
    led = {k: [(d['rel'] // 1000, d['r']) for d in v if d['rel'] < t1 * 1000] for k, v in L.items()}
    cfg = {k: dict(x.split('=') for x in k.split('|')) for k in L}
    nb = {k: X.neighbours(parse_any(cfg[k])) for k in L}
    out['walk_forward'] = R.walk_forward(led, nb, R.rolling_folds(t0, t1), min_trades=12)
    print('WF', out['walk_forward']['chained'], out['walk_forward']['blind'], out['walk_forward']['verdict'])
    (H / 'STAGE6.json').write_text(json.dumps(out, indent=1))

def parse_any(c):
    return dict(dec=int(c['dec']), thr=int(c['thr']), stop=c['stop'], tgt=X.DIMS['tgt'][[str(v) for v in X.DIMS['tgt']].index(c['tgt'])], ex=int(c['ex']), be=int(c['be']), side=c['side'])

if __name__ == '__main__': main()
