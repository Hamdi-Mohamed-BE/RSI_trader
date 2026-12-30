# 2026-12-30: copy of Best Profile Search 2026-12-25/sim.py; only change: USDJPY breakout pending reservation x UJF (0.5 = half risk). Its own H/B paths kept via BPS.
"""Best profile search engine (2026-12-25) = Real Edge Profile edge_sim.py + G8 pending reservation. Real-edge profile FTMO sim = copy of BTC Pair Recheck 2026-12-25/recheck.py (corrected guard) + G7 pending reservation. Run from AAA EAs/EA store: uv run --with numpy python "<this>" all [workers]  |  one <name> [workers]"""
import json, math, sys, copy
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import importlib.util
H = Path(__file__).resolve().parent; B = H.parent; S = H
UJF = 1.0
GB = ('gold-breakout-ql-a', 'btc-gold-breakout-ql')
RUNS = {'EDGE8': ('EDGE8', 3, 0, 0), 'EDGE9': ('EDGE9', 3, 0, 0),
        # robustness (added after EDGE8/EDGE9 results, same idea as the BTC recheck): handover 7 d; Gold Breakout lane shifted +-7 d
        'EDGE9_ho7': ('EDGE9', 7, 0, 0), 'EDGE9_gb_p7': ('EDGE9', 3, 7, 0), 'EDGE9_gb_m7': ('EDGE9', 3, -7, 0)}
SHIFT_EAS = ('gold-breakout-ql-a',)
PATCH = [("day_pnl = {}; n = 0;", "day_pnl = {}; GBC.clear(); G7S.clear(); G8S.clear(); n = 0;"),
         ("c = x; lot = lots_for(bal, c, guard); risk", "c = x; lot = GBLOT(bal, c) if (guard and c['ea'] in GB) else lots_for(bal, c, guard); risk"),
         ("            if not funded and bal >= 1.1 * C - 1e-9 and best_ok(): continue", "            if not funded and bal >= 1.1 * C - 1e-9 and best_ok() and not (guard and c['ea'] in GB): continue"),
         ("            if guard:\n                e = eq(); cap = 0.005 * bal; opn = sum(p['risk'] for p in live.values()); sym = sum(p['risk'] for p in live.values() if p['sym'] == c['symbol'])\n",
          "            if guard and c['ea'] not in GB:\n                e = eq(); cap = 0.005 * bal; opn = sum(p['risk'] for p in live.values()); sym = sum(p['risk'] for p in live.values() if p['sym'] == c['symbol'])\n"
          "                pt, ps = PEND(t, c, live, bal); opn += pt; sym += ps\n"),
         ("live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol']); ent += 1; last = t", "live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol'], ea=c['ea']); ent += 1; last = t; GBNOTE(t, c)")]
_F = None


def setup(stream, shift, cost, extra=()):
    spec = importlib.util.spec_from_file_location('f3', B / 'Guard Fit Instead Of Block 2026-12-24/full3y.py'); F = importlib.util.module_from_spec(spec); spec.loader.exec_module(F); FP = F.FP
    src = F.src
    for a, b in PATCH: assert src.count(a) == 1, a[:70]; src = src.replace(a, b)
    FP.GB = GB; FP.GBC = {}; FP.SPEC['BTCUSD'] = (0.01, 0.01)
    d = json.loads((S / f'INPUTS-{stream}.json').read_text()); arm = sorted({x['symbol'] for x in d['candidates'] if x['ea'] in GB} | set(extra))
    if shift or cost:
        lo, hi = FP.pts(date(2020, 1, 1)), FP.pts(date(2026, 12, 15)); out = []
        for x in d['candidates']:
            if x['ea'] in SHIFT_EAS:
                x = copy.deepcopy(x); s = shift * 86400
                x['op'] += s; x['cl'] = x['cl'] + s if x['cl'] else None; x['marks'] = [[mt + s, mv] for mt, mv in x.get('marks', [])]
                if cost: x['unit_commission'] -= cost * x['open_price']
                if not (lo <= x['op'] and (x['cl'] or 0) < hi): continue
            out.append(x)
        d['candidates'] = out; p = H / f'_tmp-{stream}-{shift}-{cost}.json'
        if not p.exists(): p.write_text(json.dumps(d))
        FP.SRC = p
    else: FP.SRC = S / f'INPUTS-{stream}.json'
    def PEND(t, c, live, bal):
        u = datetime.fromtimestamp(t, timezone.utc); m = u.hour * 60 + u.minute; tot = sy = 0.0
        if not (60 <= m < 20 * 60 + 45): return 0.0, 0.0
        for s in arm:
            if s != 'BTCUSD' and u.weekday() >= 5: continue
            if any(p['ea'] in GB and p['sym'] == s for p in live.values()): continue
            if FP.GBC.get((s, u.date()), 0) >= 3: continue
            r = 0.005 * bal; tot += r; sy += r if s == c['symbol'] else 0.0
        return tot, sy
    def GBLOT(bal, c):
        mn, st = FP.SPEC[c['symbol']]; lot = math.floor(bal * 0.005 / c['unit_risk'] / st + 1e-9) * st; return round(max(lot, mn), 2)
    def GBNOTE(t, c):
        if c['ea'] in GB: k = (c['symbol'], datetime.fromtimestamp(t, timezone.utc).date()); FP.GBC[k] = FP.GBC.get(k, 0) + 1
    G7 = 'usdjpy-breakout-nyc'; has_g7 = any(x['ea'] == G7 for x in d['candidates']); FP.G7S = set()
    def nyt(t):
        u = datetime.fromtimestamp(t, timezone.utc); y = u.year
        a = datetime(y, 3, 8, 7, tzinfo=timezone.utc); a = a + timedelta(days=(6 - a.weekday()) % 7)
        b = datetime(y, 11, 1, 6, tzinfo=timezone.utc); b = b + timedelta(days=(6 - b.weekday()) % 7)
        return u + timedelta(hours=-4 if a <= u < b else -5)
    def g7key(t):
        n = nyt(t); m = n.hour * 60 + n.minute
        if m >= 23 * 60: return n.date() if n.weekday() <= 3 or n.weekday() == 6 else None
        if m < 11 * 60: p = n.date() - timedelta(days=1); return p if p.weekday() <= 3 or p.weekday() == 6 else None
        return None
    G8 = 'usdjpy-breakout-daily'; has_g8 = any(x['ea'] == G8 for x in d['candidates']); FP.G8S = set()
    def buk(t):
        u = datetime.fromtimestamp(t, timezone.utc); y = u.year
        def lastsun(m): z = datetime(y, m, 31, 1, tzinfo=timezone.utc); return z - timedelta(days=(z.weekday() + 1) % 7)
        return u + timedelta(hours=3 if lastsun(3) <= u < lastsun(10) else 2)
    def g8key(t):
        b = buk(t); m = b.hour * 60 + b.minute
        return b.date() if (6 * 60 <= m < 21 * 60 and b.weekday() <= 4) else None
    def PEND2(t, c, live, bal):
        tot, sy = PEND(t, c, live, bal)
        if has_g8 and c['ea'] != G8:
            k = g8key(t)
            if k is not None and k not in FP.G8S and not any(p['ea'] == G8 for p in live.values()):
                r = UJF * 0.005 * bal; tot += r; sy += r if c['symbol'] == 'USDJPY' else 0.0
        if has_g7 and c['ea'] != G7:
            k = g7key(t)
            if k is not None and k not in FP.G7S and not any(p['ea'] == G7 for p in live.values()):
                r = UJF * 0.005 * bal; tot += r; sy += r if c['symbol'] == 'USDJPY' else 0.0
        return tot, sy
    def GBNOTE2(t, c):
        GBNOTE(t, c)
        if c['ea'] == G7:
            k = g7key(t)
            if k is not None: FP.G7S.add(k)
        if c['ea'] == G8:
            k = g8key(t)
            if k is not None: FP.G8S.add(k)
    FP.PEND, FP.GBLOT, FP.GBNOTE = PEND2, GBLOT, GBNOTE2
    exec(compile(src, 'phase', 'exec'), FP.__dict__); FP.EV = None
    return F


def _init(stream, shift, cost, extra=()):
    global _F; _F = setup(stream, shift, cost, extra)


def _one(a):
    d, ho = a; F = _F; FP = F.FP; DAY = 86400
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PAYS = []
    t0 = FP.pts(d); ch = FP.phase(100000, True, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=ho)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(100000, True, tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS])
    return out


def q(v, p): v = sorted(v); return round(v[min(len(v) - 1, int(p * len(v)))], 1) if v else None


def summ(res):
    S = {}
    for seg, a, z in (('all starts', '2020', '2026'), ('2020-2023 starts', '2020', '2024'), ('2024-2025 starts', '2024', '2026')):
        r = [x for x in res if a <= x['start'] < z]; n = len(r)
        if not n: S[seg] = {}; continue
        ps = [x['pass_days'] for x in r if x['ch'] == 'passed']
        s = dict(starts=n, pass_30=round(100 * sum(p <= 30 for p in ps) / n, 1), pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_90=round(100 * sum(p <= 90 for p in ps) / n, 1),
                 pass_180=round(100 * sum(p <= 180 for p in ps) / n, 1), lost=round(100 * sum(x['ch'] == 'breach' for x in r) / n, 1), days_median=q(ps, .5))
        f = [x for x in r if x['ch'] == 'passed']; f3 = [x for x in f if x.get('full3y')]
        if f:
            fp = [x['pays'][0] for x in f if x['pays']]
            s.update(first_payout_day_median=q([p[0] for p in fp], .5), first_payout_median=q([p[1] for p in fp], .5),
                     funded_lost_12m_pct=round(100 * sum(x['fu_end'] == 'breach' and x['alive_days'] <= 365 for x in f) / len(f), 1))
        if f3:
            tot = [sum(p for _, p in x['pays']) for x in f3]; months = [x['alive_days'] / 30.44 for x in f3]
            s.update(funded_3y_starts=len(f3), total_3y_median=q(tot, .5), total_3y_mean=round(sum(tot) / len(tot)), per_month_alive_median=q([t / max(m, 1) for t, m in zip(tot, months)], .5),
                     alive_days_median=q([x['alive_days'] for x in f3], .5))
        S[seg] = s
    return S


def one(name, workers):
    stream, ho, shift, cost, *ex = RUNS[name]; extra = ex[0] if ex else ()
    setup(stream, shift, cost, extra)   # parent writes the temp stream once (workers only read)
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(stream, shift, cost, extra)) as ex: res = list(ex.map(_one, [(d, ho) for d in starts], chunksize=20))
    S = summ(res); print(name, json.dumps(S['all starts']), '| 2020-23', json.dumps({k: S['2020-2023 starts'].get(k) for k in ('pass_180', 'lost', 'total_3y_median')}), flush=True)
    (H / f'RES-{name}.json').write_text(json.dumps(dict(run=RUNS[name], summary=S, runs=res), indent=1), encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1] == 'one': one(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10)
    else:
        import subprocess
        for k in RUNS:
            if not (H / f'RES-{k}.json').exists(): subprocess.run([sys.executable, str(Path(__file__)), 'one', k, sys.argv[2] if len(sys.argv) > 2 else '10'], check=True)
