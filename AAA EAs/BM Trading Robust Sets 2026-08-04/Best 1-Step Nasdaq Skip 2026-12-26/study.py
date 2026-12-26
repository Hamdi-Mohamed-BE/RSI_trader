"""2026-12-26 owner: "run the sim and tell me the difference" - Nasdaq 5M SKIP while holding (InpCarryMode 0) vs installed REPLACE (2) inside the installed Best 1-Step profile.
Stream = Aggressive Top EAs 2026-12-24 INPUTS-CUR (installed 12-EA profile, Nasdaq lane EMA120 DI ON). Only the Nasdaq 5M lane is replaced by the native runs of
Nasdaq 5M EMA120 1pct Since 2019 2026-12-26 (installed EX5 + inputs, DI ON, Model 1 USTEC.exm1, 1% compounding; only InpCarryMode differs):
  NREP  = DION_1PCT (REPLACE, = installed; control from the same data source)
  NSKIP = DION_SKIP (SKIP)
Lanes via the profile's own lane() (1R = initial stop, 5-minute marks, weekend / holiday flat), commission = installed lane median, from 2020-01-01.
Engine = Guard Fit Instead Of Block 2026-12-24/full3y.py variant NEW_US2 (installed guard: shrink-to-fit, USTEC 2%, best-day 4.9%); FTMO 1-Step $100k, every weekday start
2020-01-01 -> 2025-12-15, funded payout every 30 d, 3-year totals. Also challenge pass with NO guard (guard off) for reference. In-sample (skip chosen after viewing 2019-26).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims [workers]"""
import importlib.util, json, shutil, statistics, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; SRCD = B / 'Nasdaq 5M EMA120 1pct Since 2019 2026-12-26'; NAS = 'nasdaq-5m-candle-momentum'
BASE = B / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json'; LANES = {'NREP': 'DION_1PCT', 'NSKIP': 'DION_SKIP'}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def stream():
    REP = load('rep', B / 'Best 1-Step USDJPY Replace 2026-12-21/study.py')
    BD = load('b13', REP.S13 / 'build.py'); BD.H = H; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = BD.bars()
    base = json.loads(BASE.read_text(encoding='utf-8')); old = [c for c in base['candidates'] if c['ea'] == NAS]
    com = statistics.median(c['unit_commission'] for c in old); rest = [c for c in base['candidates'] if c['ea'] != NAS]; t0 = base['year_begin_epoch']; po = BD.positions
    print('installed lane', len(old), 'R', round(sum(BD.R(c) for c in old), 1), 'commission per lot', com)
    out = {'installed lane (INPUTS-CUR)': dict(trades=len(old), R=round(sum(BD.R(c) for c in old), 1))}
    for k, run in LANES.items():
        dst = H / 'native' / k
        if not dst.exists(): shutil.copytree(SRCD / 'native' / run, dst)
        BD.NAME[k] = NAS
        def pos(key, _po=po):
            P = _po(key)
            for p in P: p['sym'] = p['sym'].replace('.exm1', '')
            return P
        BD.positions = pos; cs, st, med = BD.lane(k, W, BR); BD.positions = po
        cs = [dict(c, unit_commission=com, id=c['id'].replace(k, NAS)) for c in cs if c['op'] >= t0]
        r = [BD.R(c) for c in cs]; yr = defaultdict(float)
        for c, v in zip(cs, r): yr[datetime.fromtimestamp(c['op'], timezone.utc).year] += v
        out[k] = dict(trades=len(cs), R=round(sum(r), 1), PF=round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), years={y: round(v, 1) for y, v in sorted(yr.items())})
        print(k, json.dumps(out[k]), st)
        d = dict(base, candidates=sorted(rest + cs, key=lambda c: (c['op'], c['ea'])), _note=base['_note'] + f'; 2026-12-26 Nasdaq 5M lane = {run} (carry test)')
        (H / f'INPUTS-{k}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
    (H / 'LANES.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


M = None


def init(name):
    global M
    M = load('f3', B / 'Guard Fit Instead Of Block 2026-12-24/full3y.py'); M.FP.SRC = H / f'INPUTS-{name}.json'; M.FP.EV = None


def one(args):
    v, d, guard = args
    if not guard:
        if M.FP.EV is None: M.FP.load()
        M.FP.FIT, M.FP.SPACING, M.FP.BESTCAP, M.FP.US2 = M.VARS['NEW_US2']; M.FP.PAYS = []
        t0 = M.FP.pts(d); ch = M.FP.phase(100000, False, t0, False, t0 + 365 * 86400)
        return dict(v='NOGUARD', start=d.isoformat(), ch=ch['status'], pass_days=((M.FP.pday(ch['t']) - d).days + 1) if ch['status'] == 'passed' else None)
    return M.one((v, d))


def q(v, p): v = sorted(v); return round(v[min(len(v) - 1, int(p * len(v)))], 1) if v else None


def summ(res):
    S = {}
    for seg, a, z in (('all starts', '2020', '2026'), ('2020-2023 starts', '2020', '2024'), ('2024-2025 starts', '2024', '2026')):
        r = [x for x in res if a <= x['start'] < z]; n = len(r); ps = [x['pass_days'] for x in r if x['ch'] == 'passed']
        s = dict(starts=n, pass_30=round(100 * sum(p <= 30 for p in ps) / n, 1), pass_60=round(100 * sum(p <= 60 for p in ps) / n, 1), pass_90=round(100 * sum(p <= 90 for p in ps) / n, 1),
                 pass_180=round(100 * sum(p <= 180 for p in ps) / n, 1), pass_365=round(100 * len(ps) / n, 1), lost=round(100 * sum(x['ch'] == 'breach' for x in r) / n, 1),
                 days_p25_median_p75=[q(ps, .25), q(ps, .5), q(ps, .75)])
        f = [x for x in r if x['ch'] == 'passed' and 'pays' in x]; f3 = [x for x in f if x['full3y']]
        if f:
            fp = [x['pays'][0] for x in f if x['pays']]
            s.update(first_payout_pct_of_funded=round(100 * len(fp) / len(f), 1), first_payout_day_median=q([p[0] for p in fp], .5), first_payout_median=q([p[1] for p in fp], .5),
                     funded_lost_12m_pct=round(100 * sum(x['fu_end'] == 'breach' and x['alive_days'] <= 365 for x in f) / len(f), 1))
        if f3:
            tot = [sum(p for _, p in x['pays']) for x in f3]; months = [x['alive_days'] / 30.44 for x in f3]
            s.update(funded_3y_starts=len(f3), total_3y_p25_median_p75=[q(tot, .25), q(tot, .5), q(tot, .75)], total_3y_mean=round(sum(tot) / len(tot)),
                     per_month_alive_median=q([t / max(m, 1) for t, m in zip(tot, months)], .5), payouts_3y_median=q([len(x['pays']) for x in f3], .5),
                     lost_36m_pct=round(100 * sum(x['fu_end'] == 'breach' for x in f3) / len(f3), 1), alive_days_median=q([x['alive_days'] for x in f3], .5))
        S[seg] = s
    return S


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    OUT = {}
    for k in LANES:
        for guard in (True, False):
            with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 8, initializer=init, initargs=(k,)) as ex:
                res = list(ex.map(one, [('NEW_US2', d, guard) for d in starts], chunksize=20))
            OUT[f'{k} {"guard" if guard else "no guard"}'] = summ(res); print(k, guard, json.dumps(OUT[f'{k} {"guard" if guard else "no guard"}']['all starts']), flush=True)
    (H / 'RESULTS.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8'); print('saved')
