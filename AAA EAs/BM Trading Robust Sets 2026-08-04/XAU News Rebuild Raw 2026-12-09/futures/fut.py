"""Addendum 2 (owner 2026-12-09: "so if we do it on futures it will be better? try it on Ava MT5").
Same frozen styles S1 (straddle -60 s, 2A, 2R, 15 min), S5 (straddle -10 s, 1A, trail 1A with 1 s modify lag, 15 min) and S4 (FOMC press conference)
replayed on Ava CME gold futures ticks (GCEc1, read-only export) for the releases where the continuous contract was the traded one (>= 100 trades in the window).
Futures execution as Ava MT5 does it (chart mode LAST, exchange execution): pending stops and stop losses TRIGGER on traded prices (last of trade ticks);
the triggered order fills at the ask (buy) / bid (sell) of the first quote >= trigger + 0.25 s, never better than the level. Commission Micro Gold (MGC, 10 oz)
$2.00 per contract round trip = $0.20 per ounce. The SAME releases are replayed on Dukascopy (CFD engine, $0.06 / oz) for a like-for-like comparison.
python fut.py"""
import json, os, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent))
import engine as E
import study as S
import trail as TR
D = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxAvaGC'
MIN = 60_000
COMM_MGC = 0.20


def load(wid):
    z = np.load(D / f'{wid}.npz'); t, b, a, l, f = z['t'], z['b'], z['a'], z['l'], z['f']
    ok = (b > 0) & (a > 0) & (a >= b)                       # Ava snapshot feed has zero / crossed quotes: carry the last valid bid / ask forward
    idx = np.maximum.accumulate(np.where(ok, np.arange(len(t)), 0)); b = b[idx]; a = a[idx]
    tr = (f & 8) > 0
    up = np.where(tr, l, -np.inf)       # buy stop / short stop-loss trigger: a trade at or above
    dn = np.where(tr, l, np.inf)        # sell stop / long stop-loss trigger: a trade at or below
    return t, b, a, up, dn


def fill_after(t, q, k, lv, side, o):
    if o.get('levelfill'): return k, lv
    f = E.first(t, t[k] + o['slip_ms'], k); f = k if f is None else f
    return f, (max(float(q[f]), lv) if side > 0 else min(float(q[f]), lv))


def exit_walk(t, b, a, up, dn, side, i_in, px_in, stop0, A, exit_ms, o):
    """Stop loss triggers on trades (LAST); optional trail on the exit-side quote with 1 latency of lag; optional fixed target (limit on quotes)."""
    q = b if side > 0 else a; trig = dn if side > 0 else up
    j0 = i_in + 1; j1 = E.first(t, exit_ms + o['lat'], j0)
    if j1 is None: j1 = len(t) - 1
    j1 = max(j1, j0); st, sq, sg = t[j0:j1 + 1], q[j0:j1 + 1], trig[j0:j1 + 1]
    stop = np.full(len(sq), stop0)
    if o.get('trail'):
        best = np.maximum.accumulate(sq) if side > 0 else np.minimum.accumulate(sq)
        li = np.searchsorted(st, st - o['lat'], 'right') - 1
        cand = np.where(li >= 0, best[np.clip(li, 0, None)], np.nan) - side * o['trail'] * A
        cand = np.where(np.isnan(cand), stop0, cand)
        stop = np.maximum.accumulate(np.maximum(cand, stop0)) if side > 0 else np.minimum.accumulate(np.minimum(cand, stop0))
    hs = np.flatnonzero(sg <= stop) if side > 0 else np.flatnonzero(sg >= stop)
    ht = np.array([], int)
    if o.get('target') is not None:
        ht = np.flatnonzero(sq >= o['target']) if side > 0 else np.flatnonzero(sq <= o['target'])
    ks = hs[0] if len(hs) else None; kt = ht[0] if len(ht) else None
    if ks is not None and (kt is None or ks <= kt):
        lv = stop[ks]
        f = E.first(t, t[j0 + ks] + o['slip_ms'], j0 + ks); f = j0 + ks if f is None else f
        px = float(lv) if o.get('levelfill') else (min(float(q[f]), lv) if side > 0 else max(float(q[f]), lv)); k, why, slv = f, 'stop', lv
    elif kt is not None:
        k = j0 + kt; px = o['target']; why, slv = 'target', None
    else:
        k = j1; px = float(q[k]); why, slv = 'time', None
    held = q[i_in:k + 1]; worst = held.min() if side > 0 else held.max()
    return k, px, why, float(min(worst, px) if side > 0 else max(worst, px)), slv


def rec(t, b, a, wid, rel, style, side, f, px, lv, risk, stop0, k, ex, why, worst, slv, A, comm, exit_rel):
    net = side * (ex - px) - comm
    return dict(id=wid, style=style, side=side, open_ms=int(t[f]), close_ms=int(t[k]), entry=px, exit=ex, stop=stop0, target=None, risk=risk, r=net / risk,
                cost_r=(comm + float(a[f] - b[f])) / risk, slip_r=side * (px - lv) / risk, mae_r=side * (worst - px) / risk, reason=why, A=A, release_ms=rel,
                i_in=int(f), exit_rel_ms=exit_rel, stop_slip_r=(side * (slv - ex) / risk) if (why == 'stop' and slv is not None) else 0.0)


def straddle(t, b, a, up, dn, wid, rel, A, o, lead_ms, off_a, trail, tgt_r, style):
    i0 = E.first(t, rel - lead_ms)
    if i0 is None: return []
    ia = E.first(t, rel - lead_ms + o['lat'], i0); lim = E.first(t, rel + 120_000, ia) or len(t) - 1
    lv = {+1: float(a[i0]) + off_a * A, -1: float(b[i0]) - off_a * A}; dist = 2.0 * A; out = []
    for side in (+1, -1):
        g = up[ia:lim + 1] if side > 0 else dn[ia:lim + 1]
        h = np.flatnonzero(g >= lv[side]) if side > 0 else np.flatnonzero(g <= lv[side])
        if not len(h): continue
        k0 = ia + h[0]; q = a if side > 0 else b
        f, px = fill_after(t, q, k0, lv[side], side, o)
        stop0 = lv[side] - side * dist
        oo = dict(o, trail=trail, target=(lv[side] + side * tgt_r * dist) if tgt_r else None)
        k, ex, why, worst, slv = exit_walk(t, b, a, up, dn, side, f, px, stop0, A, rel + 15 * MIN, oo)
        out.append(rec(t, b, a, wid, rel, style, side, f, px, lv[side], dist, stop0, k, ex, why, worst, slv, A, o['comm'], rel + 15 * MIN))
    return out


def presser(t, b, a, up, dn, wid, rel, A, o):
    i30 = E.first(t, rel + 30 * MIN)
    if i30 is None: return []
    q0 = float(b[i30]); c = E.bid_close_before(t, b, rel + 50 * MIN)
    if c is None or abs(c - q0) < 3 * A: return []
    side = 1 if c > q0 else -1; i = E.first(t, rel + 50 * MIN + o['lat'])
    if i is None: return []
    px = float(a[i] if side > 0 else b[i]); seg = b[i30:E.first(t, rel + 50 * MIN)]; opp = float(seg.min() if side > 0 else seg.max())
    stop0 = opp if side * (px - opp) >= 2 * A else px - side * 2 * A; dist = abs(px - stop0)
    oo = dict(o, trail=None, target=px + side * 2 * dist)
    k, ex, why, worst, slv = exit_walk(t, b, a, up, dn, side, i, px, stop0, A, rel + 120 * MIN, oo)
    return [rec(t, b, a, wid, rel, 'S4', side, i, px, px, dist, stop0, k, ex, why, worst, slv, A, o['comm'], rel + 120 * MIN)]


def run_fut(style, windows, **opts):
    o = dict(E.BASE, **dict(dict(comm=COMM_MGC), **opts)); out = []
    for w in windows:
        if style == 'S4' and (w['kind'] != 'FOMC' or not w.get('press_conference')): continue
        t, b, a, up, dn = load(w['id'])
        if o.get('bidask'): up, dn = a.copy(), b.copy()          # diagnostic: trigger on quotes instead of trades
        rel = int(np.datetime64(w['release_utc'][:19]).astype('datetime64[ms]').astype(np.int64))
        A = E.atr(t, b, rel)
        if not A: continue
        if style == 'S1': d = straddle(t, b, a, up, dn, w['id'], rel, A, o, 60_000, 2.0, None, 2.0, 'S1')
        elif style == 'S5': d = straddle(t, b, a, up, dn, w['id'], rel, A, o, 10_000, 1.0, 1.0, None, 'S5')
        else: d = presser(t, b, a, up, dn, w['id'], rel, A, o)
        for x in d: x.update(kind=w['kind'], role=w['role']); out.append(x)
    return out


def main():
    m = json.loads((H / 'MANIFEST_AVA.json').read_text())
    ev, ct = S.windows()
    use = [w for w in ev if m.get(w['id'], {}).get('trades', 0) >= 100]
    ids = {w['id'] for w in use}
    print('releases used', len(use), {k: sum(w['kind'] == k for w in use) for k in ('NFP', 'CPI', 'FOMC')}, flush=True)
    res = dict(releases=sorted(ids)); led = H / 'ledgers'; led.mkdir(exist_ok=True)
    cases = dict(
        FUT_S1=lambda: run_fut('S1', use), FUT_S5=lambda: run_fut('S5', use), FUT_S4=lambda: run_fut('S4', use),
        CFD_S1=lambda: E.run('S1', use), CFD_S5=lambda: TR.run(use), CFD_S4=lambda: E.run('S4', use),
        FUT_S1_BEST=lambda: run_fut('S1', use, slip_ms=0), FUT_S5_BEST=lambda: run_fut('S5', use, slip_ms=0),
        FUT_S1_LEVELFILL=lambda: run_fut('S1', use, levelfill=True), FUT_S5_LEVELFILL=lambda: run_fut('S5', use, levelfill=True),
        FUT_S5_BIDASK=lambda: run_fut('S5', use, bidask=True), FUT_S5_GC=lambda: run_fut('S5', use, comm=0.05))
    for k, fn in cases.items():
        tr = fn(); s = S.full(k, tr, gate=False); s['all'] = S.stats(tr, '2024-03-01', '2026-12-05'); res[k] = s; a = s['all']
        ent = np.mean([d.get('slip_r', 0) for d in tr]) if tr else None; stp = np.mean([d['stop_slip_r'] for d in tr]) if tr else None
        s['slippage'] = dict(entry_r=None if ent is None else round(float(ent), 3), stop_r=None if stp is None else round(float(stp), 3))
        print(f"{k:18s} n {a['trades']:3d} /mo {a['per_month']:5.2f} win {a['win_pct']} PF {a['pf']} net {a['net_r']} avg {a['avg_r']} entry-slip {s['slippage']['entry_r']} stop-slip {s['slippage']['stop_r']}", flush=True)
        (led / f'{k}.json').write_text(json.dumps(tr))
    (H / 'RESULTS_FUT.json').write_text(json.dumps(res, indent=1, default=float)); print('DONE')


if __name__ == '__main__':
    main()
