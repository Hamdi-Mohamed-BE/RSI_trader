"""FOMC Gold Presser optimisation (PLAN.md frozen first). python search.py parity | search | select"""
import itertools, json, math, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; RAW = H.parent / 'XAU News Rebuild Raw 2026-12-09'
sys.path.insert(0, str(RAW)); sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline'))
import engine as E, study as S, robustness as R
MIN = E.MIN
SPLIT = dict(dev=('2020-01-01', '2023-12-05'), val=('2023-12-05', '2024-12-05'), oos=('2024-12-05', '2026-12-05'))
START, END = '2020-01-01', '2026-12-05'
DIMS = dict(dec=[40, 45, 50, 55, 60], thr=[2, 3, 4, 5], stop=['OPP', 'F3', 'F5'], tgt=[1, 1.5, 2, 3, 0], ex=[90, 120, 150], be=[0, 1], side=['B', 'L', 'S'])
RAWCFG = dict(dec=50, thr=3, stop='OPP', tgt=2, ex=120, be=0, side='B')
def ms(d): return int(datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() * 1000)
def key(c): return '|'.join(f'{k}={c[k]}' for k in DIMS)

def events():
    ev, _ = S.windows()
    return [w for w in ev if w['kind'] == 'FOMC' and w.get('press_conference') and ms(START) <= ms(w['release_utc'][:10]) < ms(END)]

def manage(t, b, a, side, i_in, px, stop, tgt, be, exit_ms, o):
    q = b if side > 0 else a; j0 = i_in + 1; j1 = E.first(t, exit_ms + o['lat'], j0)
    if j1 is None: j1 = len(t) - 1
    seg = q[j0:j1 + 1]; dist = abs(px - stop)
    def hit(arr, lv, up): h = np.flatnonzero(arr >= lv) if up else np.flatnonzero(arr <= lv); return int(h[0]) if len(h) else None
    ks = hit(seg, stop, side < 0); kt = hit(seg, tgt, side > 0) if tgt is not None else None
    st = stop
    if be:
        kb = hit(seg, px + side * dist, side > 0)
        if kb is not None and (ks is None or kb < ks):
            k2 = hit(seg[kb + 1:], px, side < 0); ks = None if k2 is None else kb + 1 + k2; st = px
    if ks is not None and (kt is None or ks <= kt):
        k = j0 + ks; f = E.first(t, t[k] + o['slip_ms'], k); f = k if f is None else f
        out = (min(q[f], st) if side > 0 else max(q[f], st)); why = 'stop'; k = f
    elif kt is not None:
        k = j0 + kt; out = (max(tgt, q[k]) if side > 0 else min(tgt, q[k])) if kt == 0 else tgt; why = 'target'
    else: k = j1; out = q[k]; why = 'time'
    return k, float(out), why

def presser(t, b, a, rel, A, c, o=E.BASE):
    i30 = E.first(t, rel + 30 * MIN)
    if i30 is None: return None
    q0 = float(b[i30]); cl = E.bid_close_before(t, b, rel + c['dec'] * MIN)
    if cl is None or abs(cl - q0) < c['thr'] * A: return None
    side = 1 if cl > q0 else -1
    if (c['side'] == 'L' and side < 0) or (c['side'] == 'S' and side > 0): return None
    i, px = E.market(t, b, a, side, rel + c['dec'] * MIN, o)
    if i is None: return None
    if c['stop'] == 'OPP':
        seg = b[i30:E.first(t, rel + c['dec'] * MIN)]; opp = float(seg.min() if side > 0 else seg.max())
        stop = opp if side * (px - opp) >= 2 * A else px - side * 2 * A
    else: stop = px - side * float(c['stop'][1:]) * A
    dist = abs(px - stop); tgt = px + side * c['tgt'] * dist if c['tgt'] else None
    k, out, why = manage(t, b, a, side, i, px, stop, tgt, c['be'], rel + c['ex'] * MIN, o)
    net = side * (out - px) - E.COMM
    return dict(rel=rel, open_ms=int(t[i]), close_ms=int(t[k]), side=side, entry=px, stop_dist=dist, tgt_dist=(c['tgt'] * dist if c['tgt'] else None),
                r=net / dist, cost_r=(E.COMM + float(a[i] - b[i])) / dist, reason=why)

def configs(): return [dict(zip(DIMS, v)) for v in itertools.product(*DIMS.values())]

def run_all(cfgs):
    out = {key(c): [] for c in cfgs}
    for w in events():
        t, b, a = E.load(w['id'])
        if len(t) < 5000: continue
        rel = int(np.datetime64(w['release_utc'][:19]).astype('datetime64[ms]').astype(np.int64)); A = E.atr(t, b, rel)
        if not A: continue
        for c in cfgs:
            d = presser(t, b, a, rel, A, c)
            if d: d['id'] = w['id']; out[key(c)].append(d)
    return out

def stats(tr, a, b):
    tr = sorted([d for d in tr if ms(a) <= d['rel'] < ms(b)], key=lambda d: d['close_ms']); r = [d['r'] for d in tr]; n = len(r)
    gw = sum(x for x in r if x > 0); gl = -sum(x for x in r if x < 0); dd = R.max_drawdown(r) if r else 0
    m = (ms(b) - ms(a)) / 86400000 / 30.4375
    return dict(trades=n, per_month=round(n / m, 2), per_day=round(n / int(np.busday_count(a, b)), 3), net_r=round(sum(r), 2), pf=round(gw / gl, 3) if gl else (None if not n else 99.0),
                win=round(100 * sum(x > 0 for x in r) / n, 1) if n else None, dd_r=round(dd, 2), r_dd=round(sum(r) / dd, 2) if dd else None,
                t=round(R._tstat(r), 3) if n > 2 else None)

def parity():
    raw = [d for d in json.loads((RAW / 'ledgers/S4.json').read_text()) if d['release_ms'] >= ms(START)]
    mine = run_all([RAWCFG])[key(RAWCFG)]
    P = {d['id']: d for d in mine}; same = sum(1 for d in raw if d['id'] in P and P[d['id']]['side'] == d['side'] and abs(P[d['id']]['r'] - d['r']) < 1e-6)
    out = dict(raw_trades=len(raw), engine_trades=len(mine), identical=same, raw_r=round(sum(d['r'] for d in raw), 3), engine_r=round(sum(d['r'] for d in mine), 3))
    (H / 'PARITY.json').write_text(json.dumps(out, indent=1)); print(out)

def search():
    cf = configs(); L = run_all(cf); res = {}
    for c in cf:
        k = key(c); res[k] = dict(cfg=c, **{s: stats(L[k], *SPLIT[s]) for s in SPLIT}, all=stats(L[k], START, END))
    (H / 'SEARCH_RESULTS.json').write_text(json.dumps(dict(n_configs=len(cf), results=res)))
    json.dump({k: v for k, v in L.items()}, open(H / 'LEDGERS.json', 'w')); print('configs', len(cf))

def neighbours(c):
    out = []
    for d, vals in DIMS.items():
        i = vals.index(c[d])
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals): out.append(key(dict(c, **{d: vals[j]})))
    return out

def select():
    res = json.loads((H / 'SEARCH_RESULTS.json').read_text())['results']
    elig = []
    for k, v in res.items():
        d = v['dev']
        if d['trades'] >= 15 and d['net_r'] > 0 and (d['pf'] or 0) >= 1.15:
            nb = neighbours(v['cfg']); share = sum(res[n]['dev']['net_r'] > 0 for n in nb) / len(nb)
            if share >= 0.70:
                ts = [res[x]['dev']['t'] for x in [k] + nb if res[x]['dev']['t'] is not None]
                elig.append((sum(ts) / len(ts), share, k))
    elig.sort(reverse=True); top = elig[:3]
    raw = res[key(RAWCFG)]
    fin = [dict(key=k, plateau_score=round(s, 3), plateau_share=round(sh, 2), dev=res[k]['dev'], val=res[k]['val']) for s, sh, k in top]
    ok = [f for f in fin if f['val']['net_r'] > 0]
    pick = max(ok, key=lambda f: f['val']['r_dd'] if f['val']['r_dd'] is not None else 99) if ok else None
    raw_rdd = raw['val']['r_dd'] if raw['val']['r_dd'] is not None else 99
    verdict = 'NO_IMPROVEMENT' if not pick or (pick['val']['r_dd'] or 99) <= raw_rdd else 'IMPROVED_AT_VALIDATION'
    out = dict(eligible_plateau=len(elig), dev_eligible=sum(1 for v in res.values() if v['dev']['trades'] >= 15 and v['dev']['net_r'] > 0 and (v['dev']['pf'] or 0) >= 1.15),
               finalists=fin, raw=dict(key=key(RAWCFG), dev=raw['dev'], val=raw['val']), pick=pick['key'] if pick else None, verdict=verdict)
    (H / 'SELECT.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1)[:4000])

if __name__ == '__main__': globals()[sys.argv[1]]()
