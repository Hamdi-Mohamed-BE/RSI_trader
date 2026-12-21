"""2026-12-21 owner: "let's add it profile and find best fit for it either remove something or add as it's" - Donchian Channel Scalper XAUUSD (G1, YELLOW) in Best 1-Step.
Lane = native MAIN run of Donchian Scalper Raw 2026-12-20 (Model 4, unchanged rules), built with the profile's own lane() (1R = initial stop, 5-minute marks, weekend / holiday flat),
at the full 0.5% per-EA risk. Engine, window (2020-01-01 -> 2026-12-15) and seeds as Best 1-Step USDJPY Replace 2026-12-21; CUR is that study's result.
Variants (fixed before any run):
  ADD    = current 12 EAs + Donchian (13)
  S_x    = Donchian instead of one EA: RSI (XAU RSI VWAP), 3WG (3 Way Gold), SEL (US100 Selective ORB V3), OVP (ORB VP Volume Confirmed), EMA3  (the five EAs under 30R since 2020)
  S_GBQL = Donchian instead of Gold Breakout QL (same idea: long-channel gold breakout, daily correlation 0.27)
  S_R3   = Donchian instead of BOTH XAU RSI VWAP and 3 Way Gold (the two weak gold EAs with negative development R besides ORB VP)
Rule (fixed before any run): eligible = MC pass <=180 d at most 1 point below CUR and MC lost at most 1 point above CUR; among eligible variants the highest funded 3-year median wins,
and it must beat CUR's $94.0k by more than 5%, otherwise the profile stays as it is. In-sample: 7 variants compared on the same history; MC noise ~0.7 points.
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims [workers]"""
import importlib.util, json, shutil, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; REP = B / 'Best 1-Step USDJPY Replace 2026-12-21'; DON = 'donchian-scalper-xau'
DROP = {'ADD': (), 'S_RSI': ('xau-rsi-vwap',), 'S_3WG': ('3-way-gold#930930101',), 'S_SEL': ('us100-selective-orb-v3',), 'S_OVP': ('orb-volume-profile-volume-confirmed',), 'S_EMA3': ('ema3',),
        'S_GBQL': ('gold-breakout-ql-a',), 'S_R3': ('xau-rsi-vwap', '3-way-gold#930930101')}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


M = load('rep', REP / 'study.py'); M.H = H
JOBS = [(k, v) for k in ('ch', 'fu') for v in DROP] + [('ch', 'ADDNG')]


def stream():
    BD = load('b13', M.S13 / 'build.py'); BD.H = H; dst = H / 'native' / DON
    if not dst.exists(): shutil.copytree(B / 'Donchian Scalper Raw 2026-12-20/native/nw-XAUUSD-MAIN-all', dst)
    BD.NAME[DON] = DON; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); cs, st, med = BD.lane(DON, W, BD.bars())
    base = json.loads((REP / 'INPUTS-CUR.json').read_text(encoding='utf-8')); cs = [c for c in cs if c['op'] >= base['year_begin_epoch']]
    r = [BD.R(c) for c in cs]; yr = defaultdict(float)
    for c, v in zip(cs, r): yr[datetime.fromtimestamp(c['op'], timezone.utc).year] += v
    stops = sorted(BD.R(c) for c in cs if abs(c['close_price'] - c['sl']) <= 0.05 * abs(c['open_price'] - c['sl'])); print('stop-out median R', round(stops[len(stops) // 2], 3), len(stops), 'usd/point', med)
    print('lane', len(cs), 'R', round(sum(r), 1), 'PF', round(sum(v for v in r if v > 0) / -sum(v for v in r if v < 0), 3), {k: round(v, 1) for k, v in yr.items()}, st)
    for k, d in dict(DROP, ADDNG=()).items():
        x = [c for c in base['candidates'] if c['ea'] not in d]; assert len({c['ea'] for c in base['candidates']}) - len({c['ea'] for c in x}) == len(d), k
        x = sorted(x + cs, key=lambda c: (c['op'], c['ea'])); (H / f'INPUTS-{k}.json').write_text(json.dumps(dict(base, candidates=x, _note=base['_note'] + f'; + Donchian, variant {k}'), separators=(',', ':')), encoding='utf-8')
        print(k, len({c['ea'] for c in x}), 'EAs', len(x), 'trades', 'R', round(sum(BD.R(c) for c in x), 1))


def run(j): return M.job(j)


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    todo = [j for j in JOBS if not M.out_file(j).exists()]
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 9) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
