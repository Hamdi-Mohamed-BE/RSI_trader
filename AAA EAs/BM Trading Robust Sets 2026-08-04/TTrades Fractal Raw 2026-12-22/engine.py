"""TTrades fractal model raw replay (RULES.md). python engine.py"""
import json, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline')); import robustness as R
X = np.load(B / 'Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy')
T = X[:, 0].astype(np.int64); O, Hh, L, C = X[:, 1], X[:, 2], X[:, 3], X[:, 4]; SP = np.maximum(X[:, 6] * 0.01, 1.5)

def nth_sun(y, m, n):
    d = datetime(y, m, 1); return 1 + (6 - d.weekday()) % 7 + (n - 1) * 7
_off = {}
def nyoff(ts):
    y = datetime.fromtimestamp(ts, timezone.utc).year
    if y not in _off:
        a = datetime(y, 3, nth_sun(y, 3, 2), 7, tzinfo=timezone.utc).timestamp(); b = datetime(y, 11, nth_sun(y, 11, 1), 6, tzinfo=timezone.utc).timestamp(); _off[y] = (a, b)
    a, b = _off[y]; return -4 if a <= ts < b else -5
NY = T + np.array([nyoff(int(t)) for t in T[::1440]]).repeat(1440)[:len(T)] * 3600   # offset per ~day block (DST switches at night)
# exact per-bar offset fix near switch days
NY = T + np.vectorize(lambda t: nyoff(int(t)))(T) * 3600 if False else NY
NYMIN = (NY % 86400) // 60
TDATE = (NY + 6 * 3600) // 86400          # trading day: 18:00 NY -> next date

def agg(idx):
    return dict(o=O[idx[0]], h=Hh[idx].max(), l=L[idx].min(), c=C[idx[-1]])

def crt(c1, c2):
    bull = c2['l'] < c1['l'] and c1['l'] < c2['c'] < c1['h']; bear = c2['h'] > c1['h'] and c1['l'] < c2['c'] < c1['h']
    return 1 if bull and not (c2['h'] > c1['h']) else -1 if bear and not (c2['l'] < c1['l']) else 0

def bars_tf(idx, minutes):
    """aggregate M1 indices into NY-aligned tf bars: list of (start_ny, o, h, l, c, first_i, last_i)"""
    k = NY[idx] // (minutes * 60); out = []; s = 0
    for j in range(1, len(idx) + 1):
        if j == len(idx) or k[j] != k[s]:
            ii = idx[s:j]; out.append((int(k[s] * minutes * 60), O[ii[0]], Hh[ii].max(), L[ii].min(), C[ii[-1]], int(ii[0]), int(ii[-1]))); s = j
    return out

def run():
    days = {}
    ud, first = np.unique(TDATE, return_index=True); bounds = list(first) + [len(T)]
    for d, a, b in zip(ud, bounds[:-1], bounds[1:]): days[int(d)] = np.arange(a, b)
    keys = sorted(days); D1 = {d: agg(days[d]) for d in keys}
    bias = {}; src = {}
    for i in range(2, len(keys)):
        d, p1, p2 = keys[i], keys[i - 1], keys[i - 2]
        b = crt(D1[p2], D1[p1])
        if b: bias[d] = b; src[d] = p1
        elif bias.get(p1) and src.get(p1) in D1:
            c2 = D1[src[p1]]
            if (bias[p1] > 0 and D1[p1]['c'] > c2['h']) or (bias[p1] < 0 and D1[p1]['c'] < c2['l']): bias[d] = bias[p1]; src[d] = src[p1]
    trades = []
    for d in keys:
        if d not in bias or d * 86400 < 1577836800: continue
        s = bias[d]; idx = days[d]
        prev = days.get(keys[keys.index(d) - 1]) if keys.index(d) > 0 else None
        allidx = np.concatenate([prev[NYMIN[prev] >= 14 * 60], idx]) if prev is not None else idx    # prior 14:00 4H for the 18:00 C2
        h4 = bars_tf(allidx, 240); done = False
        for k in range(1, len(h4) - 1):
            if done: break
            p, c2, c3 = h4[k - 1], h4[k], h4[k + 1]
            if TDATE[c3[5]] != d: continue
            ok = (s > 0 and c2[3] < p[3] and p[3] < c2[4] < p[2]) or (s < 0 and c2[2] > p[2] and p[3] < c2[4] < p[2])
            if not ok: continue
            # 15m CISD inside C2
            m15 = bars_tf(np.arange(c2[5], c2[6] + 1), 15)
            if len(m15) < 4: continue
            ext_i = int(np.argmin([b[3] for b in m15])) if s > 0 else int(np.argmax([b[2] for b in m15]))
            j = ext_i
            while j - 1 >= 0 and ((m15[j - 1][4] < m15[j - 1][1]) if s > 0 else (m15[j - 1][4] > m15[j - 1][1])): j -= 1
            if not ((m15[j][4] < m15[j][1]) if s > 0 else (m15[j][4] > m15[j][1])): j = ext_i
            lvl = m15[j][1]
            if not any((b[4] > lvl) if s > 0 else (b[4] < lvl) for b in m15[ext_i + 1:]): continue
            c2ext_i = m15[ext_i][5]
            # internal levels from 5m after the C2 extreme, scan C3 on 5m
            m5 = bars_tf(np.arange(c2ext_i, c3[6] + 1), 5); c3s = c3[5]
            for q in range(2, len(m5)):
                bq = m5[q]
                if bq[5] < c3s: continue
                if NYMIN[bq[6]] >= 15 * 60 + 30 or NYMIN[bq[6]] < 0: break
                if (NY[bq[6]] % 86400) // 60 >= 16 * 60 and TDATE[bq[6]] == d and NYMIN[bq[6]] < 17 * 60: break
                # push: run of counter candles ending at q-1, then bar q closes beyond the run start
                r = q - 1
                if not ((m5[r][4] < m5[r][1]) if s > 0 else (m5[r][4] > m5[r][1])): continue
                st = r
                while st - 1 >= 0 and m5[st - 1][5] >= c3s and ((m5[st - 1][4] < m5[st - 1][1]) if s > 0 else (m5[st - 1][4] > m5[st - 1][1])): st -= 1
                start_open = m5[st][1]
                if not ((bq[4] > start_open) if s > 0 else (bq[4] < start_open)): continue
                pext = min(b[3] for b in m5[st:q]) if s > 0 else max(b[2] for b in m5[st:q])
                # internal swing or FVG formed after the C2 extreme and before the push
                tgt_lv = []
                for z in range(1, st - 1):
                    if s > 0 and m5[z][3] < m5[z - 1][3] and m5[z][3] < m5[z + 1][3]: tgt_lv.append(('sw', m5[z][3]))
                    if s < 0 and m5[z][2] > m5[z - 1][2] and m5[z][2] > m5[z + 1][2]: tgt_lv.append(('sw', m5[z][2]))
                for z in range(2, st):
                    if s > 0 and m5[z][3] > m5[z - 2][2]: tgt_lv.append(('fvg', m5[z][3]))
                    if s < 0 and m5[z][2] < m5[z - 2][3]: tgt_lv.append(('fvg', m5[z][2]))
                if not tgt_lv: continue
                last_sw = [v for t_, v in tgt_lv if t_ == 'sw'][-1:] ; fv = [v for t_, v in tgt_lv if t_ == 'fvg'][-1:]
                hit = any((pext <= v) if s > 0 else (pext >= v) for v in last_sw + fv)
                if not hit: continue
                e = bq[6] + 1
                if e >= len(T) or TDATE[e] != d: break
                ent = O[e] + (SP[e] if s > 0 else 0); stop = pext; dist = s * (ent - stop)
                if dist <= 0.5: continue
                tgt = ent + s * 2 * dist; out = None
                for i in range(e, len(T)):
                    if TDATE[i] != d or NYMIN[i] >= 16 * 60 and NYMIN[i] < 17 * 60: out = (i, C[i] + (SP[i] if s < 0 else 0), 'time'); break
                    lo, hi = L[i] + (SP[i] if s < 0 else 0), Hh[i] + (SP[i] if s < 0 else 0)
                    if (s > 0 and lo <= stop) or (s < 0 and hi >= stop): out = (i, stop, 'stop'); break
                    if (s > 0 and hi >= tgt) or (s < 0 and lo <= tgt): out = (i, tgt, 'target'); break
                if out is None: break
                i, px, why = out
                trades.append(dict(day=int(d), open=int(T[e]), close=int(T[i]), side=s, entry=float(ent), stop=float(stop), r=float(s * (px - ent) / dist), why=why))
                done = True; break
    return trades

def stats(tr, a, b):
    ta = datetime.fromisoformat(a).replace(tzinfo=timezone.utc).timestamp(); tb = datetime.fromisoformat(b).replace(tzinfo=timezone.utc).timestamp()
    r = [x['r'] for x in tr if ta <= x['open'] < tb]; n = len(r); m = (tb - ta) / 86400 / 30.4375
    gw = sum(v for v in r if v > 0); gl = -sum(v for v in r if v < 0)
    return dict(trades=n, per_month=round(n / m, 2), per_day=round(n / (m * 21.74), 3), r=round(sum(r), 1), pf=round(gw / gl, 2) if gl else None,
                win=round(100 * sum(v > 0 for v in r) / n, 1) if n else None, dd_r=round(R.max_drawdown(r), 1))

if __name__ == '__main__':
    tr = run(); W = dict(all=('2020-01-01', '2026-12-19'), dev=('2020-01-01', '2023-12-19'), val=('2023-12-19', '2024-12-19'), oos=('2024-12-19', '2026-12-19'),
                        last12m=('2025-12-19', '2026-12-19'), last6m=('2026-06-19', '2026-12-19'))
    yrs = {y: stats(tr, f'{y}-01-01', f'{y + 1}-01-01')['r'] for y in range(2020, 2027)}
    out = dict(windows={k: stats(tr, *v) for k, v in W.items()}, years=yrs, exits={w: sum(x['why'] == w for x in tr) for w in ('stop', 'target', 'time')},
               longs=round(sum(x['r'] for x in tr if x['side'] > 0), 1), shorts=round(sum(x['r'] for x in tr if x['side'] < 0), 1))
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1)); (H / 'TRADES.json').write_text(json.dumps(tr))
    print(json.dumps(out, indent=1))
