"""2026-12-14 owner: "add the 3 EAs (FOMC gold S4, Turnaround Tuesday, ORB Volume Profile) and remove the selective orb and show me new results vs the current one;
check all the website EAs and run all sims and tell which are worth adding; find the best 3-5 EAs to add".

BASE  = current challenge roster minus US100 Selective ORB V3 (Best 1-Step Roster Cut 2026-12-14/INPUTS-C11.json; 11 EAs, weekend / holiday flat applied).
CUR   = current challenge roster as installed (Best 1-Step Audit Fixes 2026-12-11/INPUTS-A12.json; 12 EAs) - reused result F1P-A12-0.50.json.
Lanes (each added ALONE to BASE, then combinations):
  - Full EA website catalogue members not in the profile: Prop Portfolio Selection 2026-11-03/INPUTS-FULL.json (installer effective inputs, native ledgers with 5-min marks),
    SAME weekend / holiday flat transform as the profile (Best 1-Step Search 2026-11-11/weekend_flat.py).
  - Research lanes already built with that transform: turnaround-tuesday + noise-band-ustec (Multi Firm Funded/INPUTS_N75_NBTT.json), noise-area (INPUTS_B1S12_NA.json),
    uk100-monday-dip (same files).
  - fomc-gold = XAU News Rebuild Raw 2026-12-09 style S4 (Python replay on Dukascopy real ticks, release 14:30 NY -> out 16:00 NY, intraday so no weekend cut).
    Converted at 100 oz / lot; R already net of the modelled $3 / lot / side; ONE mark at the trade's worst point (MAE) halfway through (floating equity approximation).
Engine = frozen guarded FTMO 1-Step challenge (guard_a.py settings: every EA 0.5%, Nasdaq factor 1, floor buffer OFF), $100k, history starts + MC 1,000 paths.
US30 / DE30 contract specs (needed by Turnaround Tuesday) added = the USTEC spec (contract 1, lev 15, min 0.01); ASSUMPTION, DE30 money already in USD in the lane.
Excluded website EAs: news straddles (tester fill artefacts), US30 / US100 hourly (no stop loss), BTC bots (weekend trading), Asia Breakout (failed its UTC session, C2),
Gold Band Wave / Vault Break (rejected in their pipelines), Nasdaq 5M old version (the profile has the current one).
Decision rule (declared before the sims): a lane is a CANDIDATE when, added alone to BASE, MC pass <= 180 d drops by at most 1.0 point, MC lost accounts rise by at most
1.0 point, AND MC pass <= 60 d does not fall. Best 3-5: greedy forward selection from the candidates on the same rule, then funded sims for the final set. In-sample.
Run from AAA EAs/EA store: uv run --with pandas --with numpy python "<this>" build | ch [workers] [names..] | table"""
import importlib.util, json, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'; MOMD = B / 'Best 1-Step Add Morning Momentum 2026-12-04'
BASEF = B / 'Best 1-Step Roster Cut 2026-12-14' / 'INPUTS-C11.json'
FULL_NEW = ['3-way-gold#930930100', '3-way-gold#930930102', 'dmc-current-xau', 'dmc-fresh-reaction-us100', 'dmc-fresh-reaction-xau', 'gold-overnight-value-area',
            'lta-volume-profile', 'nasdaq-overnight', 'orb-volume-profile', 'sell-nasdaq-15min', 'us100-h1-orb-13utc', 'us100-month-end-flow', 'us100-orb-new-york-m30',
            'xau-elliott-wave-1-2-3', 'xau-orb-london-ny-overlap-m30', 'xau-orb-new-york-m30', 'xau-regime-switch', 'xau-slow-trend', 'xau-squeeze-momentum-standard',
            'xau-trend-progression', 'xau-weakness']
RESEARCH = {'turnaround-tuesday': 'INPUTS_N75_NBTT.json', 'noise-band-ustec': 'INPUTS_N75_NBTT.json', 'noise-area': 'INPUTS_B1S12_NA.json', 'uk100-monday-dip': 'INPUTS_B1S12_NA.json'}
OWNER3 = ['fomc-gold', 'turnaround-tuesday', 'orb-volume-profile']
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


SHORT = {'dmc-current-xau': 'DMCCURRENTGOLD', 'dmc-fresh-reaction-us100': 'DMCFRESHUS100', '3-way-gold#930930100': '3WAYGOLDM100'}   # 14-char cut collided / engine trimmed


def short(ea): return SHORT.get(ea) or ''.join(ch for ch in ea.upper() if ch.isalnum())[:14]


def fomc_lane(t0, t1):
    L = json.loads((B / 'XAU News Rebuild Raw 2026-12-09/ledgers/S4.json').read_text(encoding='utf-8')); out = []
    for i, t in enumerate(L):
        op, cl = t['open_ms'] / 1000, t['close_ms'] / 1000
        if not (t0 <= op < t1): continue
        ur = t['risk'] * 100.0; comm = -3.0; net = t['r'] * ur
        mid = op + (cl - op) / 2
        out.append(dict(id=f'fomc-gold|{i}', ea='fomc-gold', symbol='XAUUSD', position_id=i, op=op, cl=cl, side='Long' if t['side'] > 0 else 'Short',
                        open_price=t['entry'], close_price=t['exit'], sl=t['stop'], tp=t['target'], unit_risk=ur, source_volume=1.0, entry_unit_cost=comm,
                        unit_gross=net - 2 * comm, unit_commission=2 * comm, unit_swap=0.0, marks=[[mid, t['mae_r'] * ur]], end_censored=False, source_forced_close_epoch=None))
    return out


def build():
    base = json.loads(BASEF.read_text(encoding='utf-8')); meta = {k: v for k, v in base.items() if k != 'candidates'}
    t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']; full = json.loads((B / 'Prop Portfolio Selection 2026-11-03/INPUTS-FULL.json').read_text(encoding='utf-8'))
    assert full['window'] == base['window']
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); lanes = {ea: [] for ea in FULL_NEW}; st = Counter()
    for c in (x for x in full['candidates'] if x['ea'] in lanes):
        cls = W.sym_class(c['symbol']); cl = c['cl'] if c['cl'] is not None else t1
        if W.in_flat(c['op'], cls): st[c['ea'] + ' removed'] += 1; continue
        f = W.first_flat(c['op'], cl, cls)
        if f is None: lanes[c['ea']].append(c); continue
        x = dict(c); mk = [m for m in c['marks'] if m[0] < f]; frac = (f - c['op']) / max(1, cl - c['op'])
        x.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, unit_swap=c['unit_swap'] * frac, marks=mk, weekend_flat_cut=True); lanes[c['ea']].append(x); st[c['ea'] + ' cut'] += 1
    for ea, f in RESEARCH.items():
        lanes[ea] = [c for c in json.loads((MF / f).read_text(encoding='utf-8'))['candidates'] if c['ea'] == ea]
    lanes['fomc-gold'] = fomc_lane(t0, t1)
    for cs in lanes.values():   # research lanes built before these fields existed (Turnaround Tuesday, Noise Band): engine needs them
        for c in cs:
            c.setdefault('end_censored', c['cl'] is None); c.setdefault('sl', 0.0); c.setdefault('tp', 0.0); c.setdefault('source_forced_close_epoch', None)
    info = {}
    for ea, cs in lanes.items():
        rr = [R(c) for c in cs]; g = sum(x for x in rr if x > 0); l_ = -sum(x for x in rr if x < 0)
        info[ea] = dict(trades=len(cs), per_month=round(len(cs) / 60, 2), per_day=round(len(cs) / 1260, 3), r=round(sum(rr), 1), pf=round(g / l_, 3) if l_ else None,
                        win=round(sum(x > 0 for x in rr) / max(1, len(rr)), 3), symbols=dict(Counter(c['symbol'] for c in cs)))
        (H / f'INPUTS-X_{short(ea)}.json').write_text(json.dumps(dict(meta, candidates=base['candidates'] + cs), separators=(',', ':')), encoding='utf-8')
    add3 = [c for ea in OWNER3 for c in lanes[ea]]
    (H / 'INPUTS-ADD3.json').write_text(json.dumps(dict(meta, candidates=base['candidates'] + add3), separators=(',', ':')), encoding='utf-8')
    (H / 'LANES.json').write_text(json.dumps(dict(weekend_transform=dict(st), lanes=info, names={short(e): e for e in lanes}), indent=1), encoding='utf-8')
    for ea, v in sorted(info.items(), key=lambda kv: -kv[1]['r']): print(f"{ea:36s} {v['trades']:5d} {v['per_month']:6.2f}/m R {v['r']:+7.1f} PF {v['pf']}")


def G():
    g = load('guard1', MOMD / 'guard.py'); g.H = H; return g


def run(job):
    kind, name = job; g = G(); S, F1 = g.engines()
    base = S.T.splan_for

    def splan_for(window):
        p = base(window); sp = p['risk']['specs']
        for s in ('US30', 'DE30'): sp.setdefault(s, dict(sp['USTEC']))
        return p
    S.T.splan_for = splan_for
    g.STREAMS[name] = H / f'INPUTS-{name}.json'; S.CANDIDATES[name] = dict(label=name, guard=True, risks=('0.50',), members=None)
    F1.FLOOR_BUFFER = -1.0
    if kind == 'ch': F1.R = H; F1.main(name, '0.50')
    else: g.engines = lambda: (S, F1); g.funded(name, '0.50', 'REINSTALL')
    return job


def out_file(j): return H / (f'F1P-{j[1]}-0.50.json' if j[0] == 'ch' else f'F1F-{j[1]}-0.50-REINSTALL.json')


def go(kind, workers, names):
    todo = [(kind, n) for n in names if not out_file((kind, n)).exists()]
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'build': build()
    elif a in ('ch', 'fu'):
        names = sys.argv[3:] or ['ADD3'] + [p.stem[len('INPUTS-'):] for p in sorted(H.glob('INPUTS-X_*.json'))]
        go(a, int(sys.argv[2]) if len(sys.argv) > 2 else 6, names)
