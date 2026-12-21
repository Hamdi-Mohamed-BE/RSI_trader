"""Stage M (PLAN.md Addendum 1): entry fixed = production as installed in the profile; full-factorial trade-management search.
uv run --with pandas python search_m.py run | report"""
import json, sys
from pathlib import Path
import runner, make_ea
from search import stats, eligible, rank_key, WIN
H = Path(__file__).resolve().parent; DB = H / 'DB_M.json'
STOPS = [('atr', v) for v in (3.0, 4.0, 5.0, 6.0, 8.0, 10.0)] + [('pct', v) for v in (0.4, 0.6, 0.8)] + [('candle', 0.1)]
TRAILS = [('off', 0.0, 0.0)] + [('atr', m, s) for m in (3.0, 4.0, 5.0, 6.0, 8.0) for s in (0.0, 0.5, 1.0, 2.0)]
TARGETS = [0.0, 2.0, 3.0, 5.0]; CLOSES = [0, 1]; DIS = [14, 0]
GRID = [(a, b, c, d, e) for e in range(len(DIS)) for a in range(len(STOPS)) for b in range(len(TRAILS)) for c in range(len(TARGETS)) for d in range(len(CLOSES))]
B0M = (STOPS.index(('atr', 6.0)), TRAILS.index(('atr', 6.0, 1.0)), 0, 0, 0)
B0M_OFF = B0M[:4] + (1,)


def case(g):
    s, t, tg, cl = STOPS[g[0]], TRAILS[g[1]], TARGETS[g[2]], CLOSES[g[3]]
    c = dict(make_ea.B0, di=DIS[g[4]])
    c.update(stopmode={'atr': 0, 'candle': 1, 'pct': 2}[s[0]], stopatr=s[1] if s[0] == 'atr' else 6.0, stoppct=s[1] if s[0] == 'pct' else 0.6,
             trail=0 if t[0] == 'off' else 1, trailatr=t[1] if t[0] == 'atr' else 6.0, trailstart=t[2] if t[0] == 'atr' else 1.0,
             target=1 if tg else 0, rr=tg if tg else 2.5, close=cl)
    return c


def label(g):
    s, t, tg, cl = STOPS[g[0]], TRAILS[g[1]], TARGETS[g[2]], CLOSES[g[3]]
    st = f'ATR x{s[1]:g}' if s[0] == 'atr' else (f'{s[1]:g}% of price' if s[0] == 'pct' else 'signal candle')
    tr = 'no trail' if t[0] == 'off' else f'trail ATR x{t[1]:g} from {t[2]:g}R'
    return f"DI {'ON' if DIS[g[4]] else 'OFF'}, stop {st}, {tr}, {'no target' if not tg else f'target {tg:g}R'}, {'close 15:55 NY' if cl else 'hold overnight'}"


def neighbours(g):
    out = []; s = STOPS[g[0]]; t = TRAILS[g[1]]
    for j in (g[0] - 1, g[0] + 1):
        if 0 <= j < len(STOPS) and STOPS[j][0] == s[0]: out.append((j,) + tuple(g[1:]))
    if t[0] == 'atr':
        ms = (3.0, 4.0, 5.0, 6.0, 8.0); ss = (0.0, 0.5, 1.0, 2.0); i, k = ms.index(t[1]), ss.index(t[2])
        for i2, k2 in ((i - 1, k), (i + 1, k), (i, k - 1), (i, k + 1)):
            if 0 <= i2 < len(ms) and 0 <= k2 < len(ss): out.append((g[0], TRAILS.index(('atr', ms[i2], ss[k2])), g[2], g[3], g[4]))
    for j in (g[2] - 1, g[2] + 1):
        if 0 <= j < len(TARGETS): out.append((g[0], g[1], j, g[3], g[4]))
    out.append(tuple(g[:3]) + (1 - g[3], g[4]))
    return out


def run():
    d = json.loads(DB.read_text()) if DB.exists() else {}
    todo = [g for g in GRID if str(g) not in d]
    if todo:
        res = runner.batch('M', [case(g) for g in todo], model=1)
        for g, r in zip(todo, res):
            d[str(g)] = dict(g=g, label=label(g), trades=[dict(op=t['op'], cl=t['cl'], R=t['R'], side=t['side']) for t in r['trades']],
                             dev=stats(r['trades'], 'dev'), fails=dict(entry=r['native']['fail_entry'], close=r['native']['fail_close']))
        DB.write_text(json.dumps(d))
    return d


def report(d=None):
    d = d or json.loads(DB.read_text()); rows = list(d.values())
    for r in rows:
        nb = [d[str(tuple(n))]['dev']['R'] > 0 for n in neighbours(tuple(r['g'])) if str(tuple(n)) in d]
        r['plateau'] = sum(nb) / len(nb) if nb else 0.0
    rows.sort(key=lambda r: rank_key(r['dev']), reverse=True); b0 = d[str(B0M)]; b0off = d[str(B0M_OFF)]
    f = lambda s: f"n {s['n']:4d} {s['pm']:5.1f}/m R {s['R']:+7.1f} PF {s['PF']:.2f} win {s['win']:4.1f} DD {s['dd']:5.1f} score {s['score']:5.2f}"
    print('configs', len(rows), 'eligible', sum(eligible(r['dev']) for r in rows), 'eligible + plateau >= 70%', sum(eligible(r['dev']) and r['plateau'] >= 0.7 for r in rows))
    for b in (b0, b0off): print('B0  ', f(b['dev']), f"plateau {b['plateau']:.0%}", b['label'])
    fin = []
    for di in range(len(DIS)):
        rr = [r for r in rows if r['g'][4] == di]
        for r in rr[:10]: print('    ', f(r['dev']), f"plateau {r['plateau']:.0%}", r['label'])
        fin += [r for r in rr if eligible(r['dev']) and r['plateau'] >= 0.7][:5]
    (H / 'STAGE_M.json').write_text(json.dumps(dict(count=len(rows), baseline=dict(g=b0['g'], label=b0['label'], dev=b0['dev'], plateau=b0['plateau']), baseline_di_off=dict(g=b0off['g'], label=b0off['label'], dev=b0off['dev'], plateau=b0off['plateau']),
                                                    finalists=[dict(g=r['g'], label=r['label'], dev=r['dev'], plateau=r['plateau']) for r in fin],
                                                    top20=[dict(g=r['g'], label=r['label'], dev=r['dev'], plateau=r['plateau']) for r in rows[:20]]), indent=1))
    return fin


if __name__ == '__main__':
    if sys.argv[1] == 'run': report(run())
    else: report()
