"""2026-12-25 owner: "yes run both gold breakout and noise band btc sims". Candidates = Gold Breakout QL and Noise Band run UNCHANGED on Exness BTCUSD (native Model 1, this folder).
lanes  : BTC lanes built with the profile's lane() (Best 1-Step 13 Since 2019 build.py: 1R = initial stop, 5-minute marks from bars/BTCUSD_m1.npy; crypto has no weekend / holiday
         flat, same as the Calyx Weekend Flat helper), commission from the native report, window = the current profile stream (Aggressive Top EAs/INPUTS-CUR.json, 2020-01-01 -> 2026-12-15).
streams: CUR (12 EAs as installed), CUR_GB, CUR_NB, CUR_GBNB -> INPUTS-*.json (gitignored).
robust : per lane: three-way Monte Carlo (pipeline robustness.py), cost stress 1x/2x/3x on recorded commission + swap (spread is inside the fills, not stressed), random-entry control
         (200 copies, same direction / clock time / stop / target / hold on random days of the BTC M1 bars). -> ROBUST.json
sims   : Guard Fit Instead Of Block 2026-12-24/full3y.py engine (installed-guard replay, NEW_US2 = guard AS INSTALLED NOW: shrink-to-fit, USTEC 2%, best day 4.9%), FTMO 1-Step $100k,
         every weekday challenge start 2020-01-01 -> 2025-12-15, funded payout every 30 days, 3-year totals. BTCUSD min lot / step 0.01. -> SIMS-<stream>.json
Rule (fixed first, as the earlier add studies): eligible = pass <= 180 d at most 1 point below CUR and lost at most 1 point above CUR; best funded 3-year median among eligible must
beat CUR by > 5%, else the profile stays. History starts only (no Monte Carlo), in-sample.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" lanes | robust | sims [workers]"""
import importlib.util, json, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
LANES = {'gold-breakout-ql': 'btc-gold-breakout-ql', 'noise-band-nasdaq': 'btc-noise-band'}
STREAMS = {'CUR': (), 'CUR_GB': ('btc-gold-breakout-ql',), 'CUR_NB': ('btc-noise-band',), 'CUR_GBNB': ('btc-gold-breakout-ql', 'btc-noise-band')}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def build_lanes():
    BD = load('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD.H = H; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py')
    m = np.load(H / 'bars/BTCUSD_m1.npy'); BR = {'BTCUSD': (m[:, 0].astype(np.int64), m[:, 4])}
    base = json.loads((B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json').read_text(encoding='utf-8')); out = {}
    for key, name in LANES.items():
        BD.NAME[f'BTCUSD-{key}'] = name; cs, st, med = BD.lane(f'BTCUSD-{key}', W, BR)
        cs = [c for c in cs if base['year_begin_epoch'] <= c['op'] < base['year_end_exclusive_epoch']]
        for c in cs:
            if c['cl'] is not None and c['cl'] >= base['year_end_exclusive_epoch']: c['cl'] = None
        r = [BD.R(c) for c in cs]; out[name] = cs
        print(name, len(cs), 'trades R', round(sum(r), 1), 'PF', round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), st, flush=True)
    return BD, base, out


def lanes():
    BD, base, L = build_lanes(); info = {}
    for k, extra in STREAMS.items():
        x = list(base['candidates']) + [c for e in extra for c in L[e]]; x.sort(key=lambda c: (c['op'], c['ea']))
        (H / f'INPUTS-{k}.json').write_text(json.dumps(dict(base, candidates=x, _note=base['_note'] + f'; 2026-12-25 + BTC lanes {extra}'), separators=(',', ':')), encoding='utf-8')
        r = [BD.R(c) for c in x]; info[k] = dict(eas=len({c['ea'] for c in x}), trades=len(x), R=round(sum(r), 1)); print(k, info[k], flush=True)
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8')


def robust():
    RB = load('rb', B.parent / 'Calyx Research Pipeline/robustness.py'); BD, base, L = build_lanes()
    m = np.load(H / 'bars/BTCUSD_m1.npy'); m = m[m[:, 0] >= base['year_begin_epoch'] - 86400]; bars = [tuple(r) for r in m[:, :5].tolist()]; out = {}
    for name, cs in L.items():
        cs = sorted(cs, key=lambda c: c['op']); r = [BD.R(c) for c in cs]
        cost = [-(c['unit_commission'] + min(c['unit_swap'], 0.0)) / c['unit_risk'] for c in cs]
        tr = [dict(open_epoch=c['op'], side=1 if c['side'] == 'Long' else -1, stop=abs(c['open_price'] - c['sl']), target=abs(c['tp'] - c['open_price']) if c['tp'] else None,
                   hold_seconds=int((c['cl'] or base['year_end_exclusive_epoch']) - c['op']), r=v) for c, v in zip(cs, r)]
        res = dict(trades=len(r), R=round(sum(r), 1), mc_full=RB.three_monte_carlo(r), mc_1y=RB.three_monte_carlo(r, horizon=round(len(r) / 6.96)),
                   cost=RB.cost_stress(r, cost), random_entry=RB.random_entry_control(tr, bars, cost_r=statistics.mean(cost)))
        out[name] = res
        print(name, 'R', res['R'], '| MC full red resample/randomize', res['mc_full']['resample']['red_pct'], res['mc_full']['randomize']['both']['red_pct'],
              'clumped', res['mc_full']['reshuffle']['real_drawdown_worse_than_pct'], '| 1y red', res['mc_1y']['resample']['red_pct'], res['mc_1y']['randomize']['both']['red_pct'],
              '| 2x cost', res['cost']['multiples']['2x'], res['cost']['verdict'], 'breakeven', res['cost']['breakeven_multiple'],
              '| random entry p', res['random_entry']['p_value'], res['random_entry']['verdict'], res['random_entry']['random_mean_r'], 'real', res['random_entry']['real_mean_r'], flush=True)
    (H / 'ROBUST.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


def sims(workers):
    import subprocess
    for k in STREAMS:
        if (H / f'SIMS-{k}.json').exists(): continue
        subprocess.run([sys.executable, str(Path(__file__)), 'one', k, str(workers)], check=True)


def one(k, workers):
    F = load('f3', B / 'Guard Fit Instead Of Block 2026-12-24/full3y.py'); FP = F.FP
    FP.SRC = H / f'INPUTS-{k}.json'; FP.SPEC['BTCUSD'] = (0.01, 0.01); F.FP.EV = None
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    global _F; _F = F
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(k,)) as ex: res = list(ex.map(_one, starts, chunksize=20))
    S = {}
    for seg, a, z in (('all starts', '2020', '2026'), ('2020-2023 starts', '2020', '2024'), ('2024-2025 starts', '2024', '2026')):
        r = [x for x in res if a <= x['start'] < z]; n = len(r); ps = [x['pass_days'] for x in r if x['ch'] == 'passed']; q = F.q
        s = dict(starts=n, pass_30=round(100 * sum(p <= 30 for p in ps) / n, 1), pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_90=round(100 * sum(p <= 90 for p in ps) / n, 1),
                 pass_180=round(100 * sum(p <= 180 for p in ps) / n, 1), lost=round(100 * sum(x['ch'] == 'breach' for x in r) / n, 1), days_p25_median_p75=[q(ps, .25), q(ps, .5), q(ps, .75)])
        f = [x for x in r if x['ch'] == 'passed']; f3 = [x for x in f if x['full3y']]
        if f:
            fp = [x['pays'][0] for x in f if x['pays']]
            s.update(first_payout_pct=round(100 * len(fp) / len(f), 1), first_payout_day_median=q([p[0] for p in fp], .5), first_payout_median=q([p[1] for p in fp], .5),
                     funded_lost_12m_pct=round(100 * sum(x['fu_end'] == 'breach' and x['alive_days'] <= 365 for x in f) / len(f), 1))
        if f3:
            tot = [sum(p for _, p in x['pays']) for x in f3]; months = [x['alive_days'] / 30.44 for x in f3]
            s.update(funded_3y_starts=len(f3), total_3y_p25_median_p75=[q(tot, .25), q(tot, .5), q(tot, .75)], total_3y_mean=round(sum(tot) / len(tot)),
                     per_month_alive_median=q([t / max(m_, 1) for t, m_ in zip(tot, months)], .5), payouts_3y_median=q([len(x['pays']) for x in f3], .5),
                     lost_36m_pct=round(100 * sum(x['fu_end'] == 'breach' for x in f3) / len(f3), 1), alive_days_median=q([x['alive_days'] for x in f3], .5))
        S[seg] = s; print(k, '|', seg, json.dumps(s), flush=True)
    (H / f'SIMS-{k}.json').write_text(json.dumps(dict(summary=S, runs=res), indent=1), encoding='utf-8')


def _init(k):
    global _F
    _F = load('f3', B / 'Guard Fit Instead Of Block 2026-12-24/full3y.py'); _F.FP.SRC = H / f'INPUTS-{k}.json'; _F.FP.SPEC['BTCUSD'] = (0.01, 0.01); _F.FP.EV = None


def _one(d): return _F.one(('NEW_US2', d))


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'lanes': lanes()
    elif a == 'robust': robust()
    elif a == 'sims': sims(int(sys.argv[2]) if len(sys.argv) > 2 else 8)
    elif a == 'one': one(sys.argv[2], int(sys.argv[3]))
