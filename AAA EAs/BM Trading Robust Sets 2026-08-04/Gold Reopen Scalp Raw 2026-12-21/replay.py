"""Gold 18:00 NY reopen scalp - tick replay of the frozen RULES.md on Dukascopy real XAUUSD ticks (download.py), 2016-01-03 -> 2026-12-17 downloaded; RESULTS FROM 2020-01-01 ONLY (owner rule 2026-12-21).
Same logic as EA/Gold Reopen Scalp Research EA.mq5: decisions on the MID; every order fills at the first tick >= decision + 150 ms (the tester delay),
longs at the ask / shorts at the bid, exits on the other side. No commission (Exness standard; spread only). R per unit = side x (exit - entry) / K; a session = one evening.
Splits from data_split.research_split (OOS = last two years). python replay.py"""
import json, os, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent.parent / 'Calyx Research Pipeline')); import data_split, robustness  # noqa: E402
DATA = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxDukaXAUReopen'
KPCT, WINDOW, ADDSEC, HOLD, LAT = 0.05, 120_000, 30_000, 75_000, 150
START = '2020-01-01'


def fill(t, b, a, i_sig, side_px):   # first tick at/after the decision + latency; side_px 'a' (buy) or 'b' (sell)
    j = int(np.searchsorted(t, t[i_sig] + LAT, 'left'))
    if j >= len(t): j = len(t) - 1
    return j, float(a[j] if side_px == 'a' else b[j])


def session(t, b, a, start_ms, add=True):
    if not len(t) or t[0] - start_ms > 180_000: return None            # no reopen in the first 3 minutes (holiday / missing)
    mid = 0.5 * (b + a); p0 = mid[0]; k = p0 * KPCT / 100.0; t0 = t[0]
    i = 0; n = len(t)
    while i < n and t[i] - t0 <= WINDOW and abs(mid[i] - p0) < k: i += 1
    if i >= n or t[i] - t0 > WINDOW: return dict(traded=False, k=k, spread0=float(a[0] - b[0]))
    trades = []; side = 1 if mid[i] > p0 else -1; attempt = 0
    while True:
        attempt += 1
        j, px = fill(t, b, a, i, 'a' if side > 0 else 'b'); units = [px]; ref = best = mid[i]; te = t[i]; added = False; s = i
        x = i + 1; why = None
        while x < n:
            best = max(best, mid[x]) if side > 0 else min(best, mid[x])
            fav = side * (mid[x] - ref)
            if add and not added and fav >= k and t[x] - te <= ADDSEC:
                _, apx = fill(t, b, a, x, 'a' if side > 0 else 'b'); units.append(apx); added = True
            if side * (mid[x] - best) <= -k: why = 'trail'; break
            if t[x] - te >= HOLD: why = 'time'; break
            x += 1
        if why is None: x = n - 1; why = 'end'
        _, epx = fill(t, b, a, x, 'b' if side > 0 else 'a')
        r = [side * (epx - u) / k for u in units]
        trades.append(dict(side=side, attempt=attempt, units=len(units), r=sum(r), why=why, hold_s=(t[x] - te) / 1000, entry_spread=float(a[j] - b[j])))
        if sum(r) < 0 and attempt == 1: side = -side; i = x; continue
        break
    return dict(traded=True, k=k, spread0=float(a[0] - b[0]), trades=trades, r=sum(tr['r'] for tr in trades))


def stats(S):
    T = [x for s in S if s['traded'] for x in s['trades']]; R = [s['r'] for s in S if s['traded']]
    if not R: return dict(sessions=0)
    eq = pk = dd = 0.0
    for r in R: eq += r; pk = max(pk, eq); dd = max(dd, pk - eq)
    gw = sum(r for r in R if r > 0); gl = -sum(r for r in R if r < 0); W = [r for r in R if r > 0]; L = [r for r in R if r <= 0]
    return dict(sessions=len(R), trades=len(T), units=sum(x['units'] for x in T), total_r=round(sum(R), 1), mean_r=round(sum(R) / len(R), 3), pf=round(gw / gl, 3) if gl else None,
                win_pct=round(100 * len(W) / len(R), 1), avg_win=round(sum(W) / max(1, len(W)), 2), avg_loss=round(sum(L) / max(1, len(L)), 2), closed_dd_r=round(dd, 1),
                worst=round(min(R), 2), best=round(max(R), 2), without_best5=round(sum(R) - sum(sorted(R, reverse=True)[:5]), 1))


def main():
    ws = json.loads((H / 'data/windows.json').read_text(encoding='utf-8')); out = []
    for w in ws:
        f = DATA / f"{w['id']}.npz"
        if not f.exists(): continue
        z = np.load(f); s = session(z['t'], z['b'], z['a'], int(datetime.fromisoformat(w['start_utc']).timestamp() * 1000))
        if s is None: continue
        s['date'] = w['ny_date']
        if s['date'] >= START: out.append(s)
    sp = data_split.research_split(START, '2026-12-18')
    W = {'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
         'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'last12m': ('2025-12-18', '2026-12-18'), 'all': (START, '2026-12-18')}
    res = dict(rules=dict(k_pct=KPCT, window_s=WINDOW / 1000, add_s=ADDSEC / 1000, hold_s=HOLD / 1000, latency_ms=LAT), evenings=len(out),
               traded=sum(1 for s in out if s['traded']), windows={k: stats([s for s in out if a <= s['date'] < b]) for k, (a, b) in W.items()},
               years={y: stats([s for s in out if s['date'][:4] == y]) for y in sorted({s['date'][:4] for s in out})})
    R = [s['r'] for s in out if s['traded']]; months = 83.6
    res['windows']['all'].update(per_month=round(res['windows']['all']['sessions'] / months, 1))
    res['three_way'] = (lambda t: dict(resample_red=t['resample']['red_pct'], randomize_red=t['randomize']['both']['red_pct']))(robustness.three_monte_carlo(R, runs=1000, seed=20261104))
    sp0 = [s['spread0'] for s in out]; res['reopen_spread'] = dict(median=round(float(np.median(sp0)), 2), p90=round(float(np.percentile(sp0, 90)), 2))
    res['entry_spread_over_k'] = round(float(np.median([x['entry_spread'] / s['k'] for s in out if s['traded'] for x in s['trades']])), 3)
    (H / 'REPLAY.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    (H / 'replay_sessions.json').write_text(json.dumps(out, separators=(',', ':')), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('evenings', 'traded', 'windows', 'three_way', 'reopen_spread', 'entry_spread_over_k')}, indent=0)[:3000])
    print({y: (v.get('sessions'), v.get('total_r')) for y, v in res['years'].items()})


if __name__ == '__main__':
    main()
