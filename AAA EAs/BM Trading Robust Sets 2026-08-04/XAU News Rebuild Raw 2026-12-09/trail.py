"""XAU News Rebuild - Addendum 1: S5 straddle at release -10 s with an aggressive ATR trailing stop (RULES.md Addendum 1). python trail.py"""
import json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import engine as E
import study as S

MIN = 60_000


def manage_trail(t, b, a, side, i_in, px_in, stop0, A, exit_ms, o):
    """Trailing stop: stop(t) = best price up to (t - lag) -/+ trail*A, never looser than stop0 (or, with be_r, only after +be_r R)."""
    q = b if side > 0 else a
    j0 = i_in + 1; j1 = E.first(t, exit_ms + o['lat'], j0)
    if j1 is None: j1 = len(t) - 1
    if j1 < j0: j1 = j0
    seg_t, seg_q = t[j0:j1 + 1], q[j0:j1 + 1]
    stop = np.full(len(seg_q), stop0)
    if o.get('trail') is not None:
        best = np.maximum.accumulate(seg_q) if side > 0 else np.minimum.accumulate(seg_q)
        lagi = np.searchsorted(seg_t, seg_t - o['lat'], 'right') - 1          # last tick known one latency earlier
        known = np.where(lagi >= 0, best[np.clip(lagi, 0, None)], np.nan)
        cand = known - side * o['trail'] * A
        if o.get('be_r'):
            risk = abs(px_in - stop0); act = side * (known - px_in) >= o['be_r'] * risk
            cand = np.where(act, cand, np.nan)
        cand = np.where(np.isnan(cand), stop0, cand)
        stop = np.maximum.accumulate(np.maximum(cand, stop0)) if side > 0 else np.minimum.accumulate(np.minimum(cand, stop0))
    hit = np.flatnonzero(seg_q <= stop) if side > 0 else np.flatnonzero(seg_q >= stop)
    if len(hit):
        ks = j0 + hit[0]; lv = stop[hit[0]]
        if o.get('levelfill'): return ks, float(lv), 'stop', float(lv), float(lv)
        f = E.first(t, t[ks] + o['slip_ms'], ks); f = ks if f is None else f
        px = (min(q[f], lv) if side > 0 else max(q[f], lv)) - side * o['extra']
        k, why = f, 'stop'
    else:
        k, px, why, lv = j1, float(q[j1]), 'time', None
    held = q[i_in:k + 1]; worst = held.min() if side > 0 else held.max()
    return k, float(px), why, float(min(worst, px) if side > 0 else max(worst, px)), lv


def s5(t, b, a, wid, rel, A, o, sides_override=None):
    off = o.get('off', 1.0) * A; dist = 2.0 * A; out = []
    i0 = E.first(t, rel - 10_000 + 0)            # placement decision at -10 s (order live after the latency)
    if i0 is None: return out
    ia = E.first(t, rel - 10_000 + o['lat'], i0)
    levels = {+1: float(a[i0]) + off, -1: float(b[i0]) - off}
    lim = E.first(t, rel + 120_000, ia) or len(t) - 1
    trig = {}
    for side, lv in levels.items():
        seg = a[ia:lim + 1] if side > 0 else b[ia:lim + 1]
        h = np.flatnonzero(seg >= lv) if side > 0 else np.flatnonzero(seg <= lv)
        if len(h): trig[side] = ia + h[0]
    if o.get('oco') and len(trig) == 2:
        keep = min(trig, key=lambda s: trig[s]); trig = {keep: trig[keep]}
    for side, ks in trig.items():
        lv = levels[side]
        if o.get('levelfill'): f, px = ks, lv
        else:
            f = E.first(t, t[ks] + o['slip_ms'], ks); f = ks if f is None else f
            px = (max(float(a[f]), lv) if side > 0 else min(float(b[f]), lv)) + side * o['extra']
        out.append(book(t, b, a, wid, rel, side, f, px, lv, dist, A, o))
    return out


def book(t, b, a, wid, rel, side, f, px, lv, dist, A, o, style='S5'):
    stop0 = lv - side * dist
    k, ex, why, worst, slv = manage_trail(t, b, a, side, f, px, stop0, A, rel + 15 * MIN, o)
    net = side * (ex - px) - E.COMM
    return dict(id=wid, style=style, side=side, open_ms=int(t[f]), close_ms=int(t[k]), entry=px, exit=ex, stop=stop0, target=None, risk=dist, r=net / dist,
                cost_r=(E.COMM + float(a[f] - b[f])) / dist, slip_r=side * (px - lv) / dist, mae_r=side * (worst - px) / dist, reason=why, A=A, release_ms=rel,
                i_in=int(f), exit_rel_ms=rel + 15 * MIN, level=lv,
                stop_slip_r=(side * (slv - ex) / dist) if (why == 'stop' and slv is not None) else 0.0)


def run(windows, **opts):
    o = dict(E.BASE, **dict(dict(trail=1.0), **opts)); out = []
    if o['trail'] == 'none': o['trail'] = None
    for w in windows:
        t, b, a = E.load(w['id'])
        if len(t) < 5000: continue
        rel = int(np.datetime64(w['release_utc'][:19]).astype('datetime64[ms]').astype(np.int64))
        A = E.atr(t, b, rel)
        if not A: continue
        ow = dict(o, extra=o['extra'] + o.get('extra_a', 0.0) * A)
        for d in s5(t, b, a, w['id'], rel, A, ow): d.update(kind=w['kind'], role=w['role']); out.append(d)
    return out


def flip(tr, seed, **opts):
    o = dict(E.BASE, **dict(dict(trail=1.0), **opts)); rng = np.random.default_rng(seed); out = []
    for d in tr:
        side = d['side'] * (1 if rng.random() < 0.5 else -1); t, b, a = E.load(d['id']); f = d['i_in']
        px = float(a[f] if side > 0 else b[f])
        x = book(t, b, a, d['id'], d['release_ms'], side, f, px, px, d['risk'], d['A'], o, 'S5_RND'); x.update(kind=d['kind'], role=d['role']); out.append(x)
    return out


def main():
    ev, ct = S.windows(); bars = S.bars_m1(); led = H / 'ledgers'; res = {}
    tr = run(ev); c = run(ct); fl = [flip(tr, 20261209 + k) for k in range(5)]
    res['S5'] = S.full('S5', tr, c, fl, bars)
    (led / 'S5.json').write_text(json.dumps(tr)); (led / 'S5_CTRL.json').write_text(json.dumps(c))
    var = dict(T_OFF2=dict(off=2.0), T_TRAIL2=dict(trail=2.0), T_BE1R=dict(be_r=1.0), T_OCO=dict(oco=True), T_STATIC=dict(trail='none'),
               T_LEVELFILL=dict(levelfill=True), T_LAT3=dict(lat=3000), T_SLIP05=dict(extra_a=0.5))
    res['variants'] = {}
    for k, o in var.items():
        v = run(ev, **o); res['variants'][k] = S.full(k, v, gate=False); print(k, res['variants'][k]['all'], flush=True)
        (led / f'S5_{k}.json').write_text(json.dumps(v))
    (H / 'RESULTS_TRAIL.json').write_text(json.dumps(res, indent=1, default=float)); print('DONE')


if __name__ == '__main__':
    main()
