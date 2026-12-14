"""XAU News Rebuild Raw 2026-12-09 - tick replay of the four frozen styles (RULES.md) on Dukascopy real XAUUSD ticks.
run(style, windows, **opts) -> list of trade dicts. Prices in USD per ounce; R = net move / planned stop distance."""
import os
from functools import lru_cache
from pathlib import Path
import numpy as np

DATA = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxDukaXAU'
COMM = 0.06          # $3 / lot / side = $0.03 / oz / side, round trip
MIN = 60_000


@lru_cache(maxsize=64)
def load(wid):
    z = np.load(DATA / f'{wid}.npz'); return z['t'], z['b'], z['a']


def first(t, ms, i0=0):
    i = int(np.searchsorted(t, ms, 'left'))
    return max(i, i0) if i < len(t) else None


def bars(t, b, t0, t1):
    """M1 bid bars [t0, t1): list of (start, o, h, l, c) for minutes with ticks."""
    i0, i1 = np.searchsorted(t, t0), np.searchsorted(t, t1)
    if i1 <= i0: return []
    tt, bb = t[i0:i1], b[i0:i1]; m = (tt - t0) // MIN
    cut = np.flatnonzero(np.diff(m)) + 1; idx = np.r_[0, cut]; end = np.r_[cut, len(tt)]
    return [(t0 + int(m[s]) * MIN, bb[s], bb[s:e].max(), bb[s:e].min(), bb[e - 1]) for s, e in zip(idx, end)]


def atr(t, b, rel):
    bs = bars(t, b, rel - 121 * MIN, rel - MIN)
    if len(bs) < 60: return None
    tr = [max(h, pc) - min(l, pc) for (_, _, h, l, _), (_, _, _, _, pc) in zip(bs[1:], bs[:-1])]
    return float(np.mean(tr))


def bid_close_before(t, b, ms):
    i = int(np.searchsorted(t, ms, 'left')) - 1
    return float(b[i]) if i >= 0 else None


def manage(t, b, a, side, i_in, px_in, stop, tgt, exit_ms, o):
    """Walk ticks after the fill. side +1 long (exits at bid) / -1 short (exits at ask). Returns exit index, price, reason, worst price."""
    q = b if side > 0 else a
    j0 = i_in + 1; j1 = first(t, exit_ms + o['lat'], j0)
    if j1 is None: j1 = len(t) - 1
    seg = q[j0:j1 + 1]
    hit_s = np.flatnonzero(seg <= stop) if side > 0 else np.flatnonzero(seg >= stop)
    hit_t = np.flatnonzero(seg >= tgt) if side > 0 else np.flatnonzero(seg <= tgt)
    ks = j0 + hit_s[0] if len(hit_s) else None; kt = j0 + hit_t[0] if len(hit_t) else None
    if ks is not None and (kt is None or ks <= kt):
        f = first(t, t[ks] + o['slip_ms'], ks); f = ks if f is None else f
        px = (min(q[f], stop) if side > 0 else max(q[f], stop)) - side * o['extra']; k, why = f, 'stop'
    elif kt is not None:
        # limit semantics: the target price, or the better quote when the position is already past the target at its first tick (gap fills)
        px = (max(tgt, q[kt]) if side > 0 else min(tgt, q[kt])) if kt == j0 else tgt; k, why = kt, 'target'
    else:
        k = j1; px = q[k]; why = 'time'
    held = q[j0:k + 1] if k >= j0 else q[i_in:i_in + 1]
    worst = held.min() if side > 0 else held.max()
    return k, float(px), why, float(min(worst, px) if side > 0 else max(worst, px))


def trade(t, b, a, wid, rel, style, side, i_in, px_in, risk, stop, tgt, exit_ms, o, A, extra=None):
    k, px, why, worst = manage(t, b, a, side, i_in, px_in, stop, tgt, exit_ms, o)
    net = side * (px - px_in) - COMM
    d = dict(id=wid, style=style, side=side, open_ms=int(t[i_in]), close_ms=int(t[k]), entry=px_in, exit=px, stop=stop, target=tgt,
             risk=risk, r=net / risk, cost_r=(COMM + float(a[i_in] - b[i_in])) / risk, mae_r=(side * (worst - px_in)) / risk,
             reason=why, A=A, release_ms=rel, i_in=int(i_in), exit_rel_ms=int(exit_ms),
             stop_slip_r=(side * (stop - px) / risk) if why == 'stop' else 0.0)
    if extra: d.update(extra)
    return d


def market(t, b, a, side, ms, o):
    i = first(t, ms + o['lat'])
    if i is None: return None, None
    return i, float(a[i] if side > 0 else b[i]) + side * o['extra']


def s1(t, b, a, wid, rel, A, o):
    off = o.get('off', 2.0) * A; dist = 2.0 * A; out = []
    i0 = first(t, rel - 60_000)
    if i0 is None: return out
    levels = {+1: float(a[i0]) + off, -1: float(b[i0]) - off}
    lim = first(t, rel + 120_000, i0) or len(t) - 1
    trig = {}
    for side, lv in levels.items():
        seg = a[i0 + 1:lim + 1] if side > 0 else b[i0 + 1:lim + 1]
        h = np.flatnonzero(seg >= lv) if side > 0 else np.flatnonzero(seg <= lv)
        if len(h): trig[side] = i0 + 1 + h[0]
    if o.get('oco') and len(trig) == 2:
        keep = min(trig, key=lambda s: trig[s]); trig = {keep: trig[keep]}
    for side, ks in trig.items():
        lv = levels[side]; f = first(t, t[ks] + o['slip_ms'], ks); f = ks if f is None else f
        px = (max(float(a[f]), lv) if side > 0 else min(float(b[f]), lv)) + side * o['extra']
        out.append(trade(t, b, a, wid, rel, 'S1', side, f, px, dist, lv - side * dist, lv + side * 2 * dist, rel + 15 * MIN, o, A,
                         dict(level=lv, slip_r=side * (px - lv) / dist)))
    return out


def s2(t, b, a, wid, rel, A, o):
    span = o.get('bar_min', 1); thr = o.get('thr', 3.0 if span == 1 else 4.0)
    p0 = bid_close_before(t, b, rel)
    bs = bars(t, b, rel, rel + span * MIN)
    if p0 is None or not bs: return []
    hi = max(x[2] for x in bs); lo = min(x[3] for x in bs); c = bid_close_before(t, b, rel + span * MIN); m = c - p0
    if abs(m) < thr * A: return []
    side = 1 if m > 0 else -1
    i, px = market(t, b, a, side, rel + span * MIN, o)
    if i is None: return []
    mid = (hi + lo) / 2; stop = mid if side * (px - mid) >= 2 * A else px - side * 2 * A; dist = abs(px - stop)
    j = first(t, rel + span * MIN)
    if float(a[j] - b[j]) > 0.5 * dist: return []
    return [trade(t, b, a, wid, rel, 'S2', side, i, px, dist, stop, px + side * 2 * dist, rel + 30 * MIN, o, A, dict(move_A=m / A))]


def s3(t, b, a, wid, rel, A, o):
    fib = o.get('fib', 0.5); p0 = bid_close_before(t, b, rel); c5 = bid_close_before(t, b, rel + 5 * MIN)
    i0, i5 = first(t, rel), first(t, rel + 5 * MIN)
    if None in (p0, c5, i0, i5) or abs(c5 - p0) < 4 * A: return []
    side = 1 if c5 > p0 else -1; seg = b[i0:i5]
    ext = float(seg.max() if side > 0 else seg.min())
    lv = round(ext - side * fib * abs(ext - p0), 2); stop = p0 - side * 0.5 * A; dist = abs(lv - stop)
    j = first(t, rel + 5 * MIN + o['lat']); lim = first(t, rel + 30 * MIN, j) if j is not None else None
    if j is None or lim is None: return []
    q = a[j:lim + 1] if side > 0 else b[j:lim + 1]
    h = np.flatnonzero(q <= lv - 0.01) if side > 0 else np.flatnonzero(q >= lv + 0.01)
    if not len(h): return []
    f = j + h[0]
    return [trade(t, b, a, wid, rel, 'S3', side, f, lv, dist, stop, lv + side * 2 * dist, rel + 60 * MIN, o, A, dict(impulse_A=abs(ext - p0) / A))]


def s4(t, b, a, wid, rel, A, o):
    dec = o.get('dec_min', 50); i30 = first(t, rel + 30 * MIN)
    if i30 is None: return []
    q0 = float(b[i30]); c = bid_close_before(t, b, rel + dec * MIN)
    if c is None or abs(c - q0) < 3 * A: return []
    side = 1 if c > q0 else -1
    i, px = market(t, b, a, side, rel + dec * MIN, o)
    if i is None: return []
    seg = b[i30:first(t, rel + dec * MIN)]; opp = float(seg.min() if side > 0 else seg.max())
    stop = opp if side * (px - opp) >= 2 * A else px - side * 2 * A; dist = abs(px - stop)
    return [trade(t, b, a, wid, rel, 'S4', side, i, px, dist, stop, px + side * 2 * dist, rel + 120 * MIN, o, A, dict(move_A=(c - q0) / A))]


STYLES = dict(S1=s1, S2=s2, S3=s3, S4=s4)
BASE = dict(lat=1000, slip_ms=250, extra=0.0)


def run(style, windows, **opts):
    o = dict(BASE, **opts); fn = STYLES[style]; out = []
    for w in windows:
        if style == 'S4' and (w['kind'] != 'FOMC' or not w.get('press_conference')): continue
        t, b, a = load(w['id'])
        if len(t) < 5000: continue
        rel = int(np.datetime64(w['release_utc'][:19]).astype('datetime64[ms]').astype(np.int64))
        A = atr(t, b, rel)
        if not A: continue
        ow = dict(o, extra=o['extra'] + o.get('extra_a', 0.0) * A)      # extra slippage stress in units of A
        for d in fn(t, b, a, w['id'], rel, A, ow): d.update(kind=w['kind'], role=w['role']); out.append(d)
    return out


def flip(trades, windows_by_id, seed, o=None):
    """Random-direction control: same fill time, opposite side by coin, same stop distance, 2R target, same exit time."""
    o = dict(BASE, **(o or {})); rng = np.random.default_rng(seed); out = []
    for d in trades:
        side = d['side'] * (1 if rng.random() < 0.5 else -1)
        t, b, a = load(d['id']); i = d['i_in']; px = float(a[i] if side > 0 else b[i]); dist = d['risk']
        out.append(trade(t, b, a, d['id'], d['release_ms'], d['style'] + '_RND', side, i, px, dist, px - side * dist, px + side * 2 * dist, d['exit_rel_ms'], o, d['A']))
    return out
