"""Tick replay of this week (2026-12-21 -> now) for DI ON and DI OFF with the installed rules: entry at the 09:35 NY ask/bid, stop 6 x ATR14 (simple, M5, closed bar),
ATR x6 trail from +1R (extreme since open), no target, no session close, REPLACE (only when today's signal passes; DI ON blocked days keep the held position).
Dukascopy USTEC ticks (scratch copy for 12-23). Approximation of the EA, not a native run."""
import runpy, numpy as np
from datetime import datetime, timedelta, timezone
g = runpy.run_path('signals.py', run_name='lib')
t, b = g['t'], g['b']; a = np.r_[g['a'], g['a2']]; bt, c, h, l, ema, pdi, mdi = (g[k] for k in ('bt', 'c', 'h', 'l', 'ema', 'pdi', 'mdi'))
tr = np.r_[h[0] - l[0], np.maximum.reduce([h[1:] - l[1:], abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])])]; atr = np.convolve(tr, np.ones(14) / 14, 'full')[:len(tr)]
sig = {}
for i in range(len(bt)):
    ny = datetime.fromtimestamp(int(bt[i]), timezone.utc) - timedelta(hours=5)
    if ny.hour == 9 and ny.minute == 30 and ny.date() >= datetime(2026, 12, 21).date():
        d = 1 if c[i] > ema[i] else -1; sig[int(bt[i]) + 300] = (d, (pdi[i] > mdi[i]) if d > 0 else (mdi[i] > pdi[i]), atr[i], ny.strftime('%a %m-%d'))
def run(di):
    pos = None; out = []; keys = sorted(sig); j0 = np.searchsorted(t, keys[0] * 1000)
    for j in range(j0, len(t)):
        ts = t[j] / 1000
        for k in keys:
            if k <= ts < k + 1 and (pos is None or pos.get('day') != k):
                d, ok, at, lab = sig[k]
                if di and not ok: sig_done = True; continue
                if pos:  # REPLACE
                    px = b[j] if pos['d'] > 0 else a[j]; out.append(dict(pos, exit=px, why='replaced', r=pos['d'] * (px - pos['e']) / pos['risk'], xt=ts)); pos = None
                e = a[j] if d > 0 else b[j]; pos = dict(d=d, e=e, sl=e - d * 6 * at, risk=6 * at, day=k, lab=lab, ext=e, atr=at, et=ts)
        if pos and not (pos['day'] <= ts < pos['day'] + 1 and False):
            cur = b[j] if pos['d'] > 0 else a[j]
            if (pos['d'] > 0 and cur <= pos['sl']) or (pos['d'] < 0 and cur >= pos['sl']):
                out.append(dict(pos, exit=cur, why='stop', r=pos['d'] * (cur - pos['e']) / pos['risk'], xt=ts)); pos = None; continue
            pos['ext'] = max(pos['ext'], cur) if pos['d'] > 0 else min(pos['ext'], cur)
            if pos['d'] * (cur - pos['e']) >= pos['risk']:
                k5 = int(ts // 300 * 300); i5 = np.searchsorted(bt, k5) - 1; cand = pos['ext'] - pos['d'] * 6 * atr[max(i5, 0)]
                if (pos['d'] > 0 and cand > pos['sl']) or (pos['d'] < 0 and cand < pos['sl']): pos['sl'] = cand
    if pos: cur = b[-1] if pos['d'] > 0 else a[-1]; out.append(dict(pos, exit=cur, why='OPEN (floating)', r=pos['d'] * (cur - pos['e']) / pos['risk'], xt=t[-1] / 1000))
    return out
f = lambda x: (datetime.fromtimestamp(x, timezone.utc) - timedelta(hours=5)).strftime('%a %m-%d %H:%M NY')
for lab in sig: print('signal', sig[lab][3], 'LONG' if sig[lab][0] > 0 else 'SHORT', 'DI agrees' if sig[lab][1] else 'DI blocks', 'ATR', round(sig[lab][2], 1))
for di in (True, False):
    tot = 0
    print('DI ON' if di else 'DI OFF')
    for x in run(di):
        tot += x['r']; print('  ', x['lab'], 'LONG' if x['d'] > 0 else 'SHORT', 'in', round(x['e'], 1), f(x['et']), 'stop', round(x['e'] - x['d'] * x['risk'], 1), '| out', round(x['exit'], 1), f(x['xt']), x['why'], 'R', round(x['r'], 2))
    print('   total R', round(tot, 2), 'last tick', f(t[-1] / 1000))
