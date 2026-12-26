"""Best profile search (owner 2026-12-25: "build the best profile that could beat our current one in all metrics, same rules / risks / guards").
Frozen before any run: pool = 12 current lanes + G7, G8, Noise Band QL2, NQ Box A1, B2, Relative Strength, 3WG breakout (#930930101), BTC Gold Breakout, BTC Noise Band (same lane build).
Engine sim.py (corrected guard: GB / G7 / G8 pending reservations). Search on DEV = every 3rd weekday start 2020-01-01 -> 2023-12-14 (3-year funded data exists).
Greedy add / remove one EA per step from the current 12. Feasible move = on the same dev starts pass<=60, pass<=180 >= CURRENT, lost and funded-lost-12m <= CURRENT;
best feasible move = highest 3-year funded MEAN; stop when nothing improves (max 6 steps). Final pick then checked once on all starts / 2024-25 starts / 2026 path / timing shifts."""
import json, sys, hashlib, importlib.util, os
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
CUR12 = ['gold-breakout-ql-a', 'nasdaq-5m-candle-momentum', 'viewer-ndq-nx', 'ema3', 'overnight-bias-orb', 'twin-mom', 'usdjpy-london-open-momentum', 'usdjpy-gotobi', 'xau-rsi-vwap',
         'orb-volume-profile-volume-confirmed', 'us100-selective-orb-v3', 'donchian-scalper-xau']
EXTRA = ['usdjpy-breakout-nyc', 'usdjpy-breakout-daily', 'noise-band-ql2-nq', 'nq-box-a1', 'nq-box-b2', 'rel-strength', '3-way-gold#930930101', 'btc-gold-breakout-ql', 'btc-noise-band']


def pool():
    cur = json.loads((B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json').read_text()); agg = json.loads((B / 'Aggressive Top EAs 2026-12-24/INPUTS-AGG.json').read_text())
    f13 = json.loads((B / 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13S.json').read_text()); btc = json.loads((B / 'Aggressive EAs On BTC 2026-12-25/INPUTS-CUR_GBNB.json').read_text())
    lo, hi = cur['year_begin_epoch'], cur['year_end_exclusive_epoch']; P = {}
    for src in (cur, agg, f13, btc):
        for x in src['candidates']:
            if x['ea'] in P and src is not cur and x['ea'] in CUR12: continue
            if not (x['op'] >= lo and (x['cl'] or hi) < hi): continue
            P.setdefault(x['ea'], {})[x['id']] = x
    return cur, {k: list(v.values()) for k, v in P.items() if k in CUR12 + EXTRA}


def write(name, eas, base, P):
    p = H / f'INPUTS-{name}.json'
    if not p.exists(): p.write_text(json.dumps(dict(base, candidates=sorted([x for e in eas for x in P[e]], key=lambda x: x['op']), _note=name + ': ' + ', '.join(sorted(eas)))))
    return p


def key(eas): return 'S' + hashlib.md5(','.join(sorted(eas)).encode()).hexdigest()[:10]


def run(name, starts, workers=11):
    sys.path.insert(0, str(H)); import sim as m
    m.setup(name, 0, 0)
    with ProcessPoolExecutor(workers, initializer=m._init, initargs=(name, 0, 0)) as ex: res = list(ex.map(m._one, [(d, 3) for d in starts], chunksize=8))
    return m.summ(res)['all starts'], res


def ok(s, b): return s['pass_60'] >= b['pass_60'] and s['pass_180'] >= b['pass_180'] and s['lost'] <= b['lost'] and s.get('funded_lost_12m_pct', 100) <= b.get('funded_lost_12m_pct', 100)


def main():
    base, P = pool(); print({k: len(v) for k, v in P.items()}, flush=True)
    wk = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2023, 12, 14) - date(2020, 1, 1)).days)) if d.weekday() < 5]; dev = wk[::3]
    log = H / 'search.jsonl'; seen = {}
    if log.exists():
        for l in log.read_text().splitlines(): r = json.loads(l); seen[r['key']] = r
    def ev(eas):
        k = key(eas)
        if k in seen: return seen[k]['s']
        write(k, eas, base, P); s, _ = run(k, dev); (H / f'INPUTS-{k}.json').unlink()
        r = dict(key=k, eas=sorted(eas), s=s); seen[k] = r
        with log.open('a') as f: f.write(json.dumps(r) + '\n')
        print(len(eas), sorted(set(eas) ^ set(CUR12)), {a: s.get(a) for a in ('pass_60', 'pass_180', 'lost', 'funded_lost_12m_pct', 'total_3y_median', 'total_3y_mean', 'per_month_alive_median')}, flush=True)
        return s
    b = ev(CUR12); cur = list(CUR12); best = b
    for step in range(6):
        moves = [cur + [e] for e in CUR12 + EXTRA if e not in cur] + [[x for x in cur if x != e] for e in cur if len(cur) > 6]
        cand = [(ev(m), m) for m in moves]
        feas = [(s, m) for s, m in cand if ok(s, b) and s.get('total_3y_mean', 0) > best.get('total_3y_mean', 0)]
        if not feas: print('STEP', step, 'no feasible improvement', flush=True); break
        best, cur = max(feas, key=lambda z: z[0]['total_3y_mean'])
        print('STEP', step, 'PICK', sorted(set(cur) ^ set(CUR12)), best, flush=True)
    (H / 'PICK.json').write_text(json.dumps(dict(eas=sorted(cur), dev=best, base=b), indent=1)); print('PICK', sorted(cur))


if __name__ == '__main__': main()
