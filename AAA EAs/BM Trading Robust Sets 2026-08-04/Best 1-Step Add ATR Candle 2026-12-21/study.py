"""2026-12-21 owner: "for now it also looks fine do the same for it with profile find best way to add it and report to me when it's done" - ATR Candle Breakout Gold (G11) in Best 1-Step.
Lane = native MAIN run of XAU ATR Candle Breakout Raw 2026-12-21 (Model 4), exits matched per position (analyze.positions), profile lane() (1R = initial stop, 5-minute marks,
weekend / holiday flat). Engine, window (2020-01-01 -> 2026-12-15), seeds and CUR result as Best 1-Step USDJPY Replace 2026-12-21. Up to 8 ATR positions can overlap: the guard's caps apply.
Variants (fixed before any run; same swaps as Best 1-Step Add Donchian 2026-12-21):
  ADD = 12 EAs + ATR at 0.5%      ADDH = 12 EAs + ATR at HALF risk (unit_risk x2)
  S_RSI / S_3WG / S_SEL / S_OVP / S_EMA3 / S_GBQL / S_R3 = ATR at 0.5% instead of that EA (S_R3 = instead of RSI VWAP and 3 Way Gold)
  BOTH = 12 EAs + Donchian 0.5% + ATR at half risk
  ADDHOLD = ADD, but ATR alone keeps its trades over weekends: CHALLENGE ONLY (funded forbids it; the weekend helper would need an exemption for this EA, not built)
  ADDNG = ADD without the guard, challenge only
Rule (as for Donchian): eligible = MC pass <=180 d at most 1 point below CUR and MC lost at most 1 point above CUR; among eligible the highest funded 3-year median wins and must beat
CUR's $94.0k by more than 5%, otherwise the profile stays as it is. In-sample, many variants on one history, MC noise ~0.7 points.
Prior knowledge: the lane WITH weekend closes made +96.3R PF 1.14 (raw gate fail; without them +296R).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" stream | sims [workers]"""
import importlib.util, json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; REP = B / 'Best 1-Step USDJPY Replace 2026-12-21'; DS = B / 'Best 1-Step Add Donchian 2026-12-21'; G = B / 'XAU ATR Candle Breakout Raw 2026-12-21'
SW = {'S_RSI': ('xau-rsi-vwap',), 'S_3WG': ('3-way-gold#930930101',), 'S_SEL': ('us100-selective-orb-v3',), 'S_OVP': ('orb-volume-profile-volume-confirmed',), 'S_EMA3': ('ema3',),
      'S_GBQL': ('gold-breakout-ql-a',), 'S_R3': ('xau-rsi-vwap', '3-way-gold#930930101')}
FULL = ['ADD', 'ADDH', 'BOTH', *SW]; JOBS = [('ch', v) for v in FULL + ['ADDHOLD', 'ADDNG']] + [('fu', v) for v in FULL]


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


M = load('rep', REP / 'study.py'); M.H = H


def stream():
    WK = load('wk', G / 'weekend.py'); BD, W = WK.BD, WK.W; flat = WK.cs
    class NoFlat:
        sym_class = staticmethod(W.sym_class); in_flat = staticmethod(lambda *a: False); first_flat = staticmethod(lambda *a: None)
    hold, _, _ = BD.lane('g11', NoFlat, BD.bars()); base = json.loads((REP / 'INPUTS-CUR.json').read_text(encoding='utf-8')); cur = base['candidates']; t0 = base['year_begin_epoch']
    flat = [c for c in flat if c['op'] >= t0]; hold = [c for c in hold if c['op'] >= t0]; half = [dict(c, unit_risk=c['unit_risk'] * 2.0) for c in flat]
    don = [c for c in json.loads((DS / 'INPUTS-ADD.json').read_text(encoding='utf-8'))['candidates'] if c['ea'] == 'donchian-scalper-xau']; assert len(don) == 222
    sets = dict(ADD=cur + flat, ADDH=cur + half, BOTH=cur + don + half, ADDHOLD=cur + hold, ADDNG=cur + flat, **{k: [c for c in cur if c['ea'] not in d] + flat for k, d in SW.items()}); info = {}
    for n, cs in (('lane flat', flat), ('lane hold', hold)): print(n, len(cs), round(sum(BD.R(c) for c in cs), 1))
    dly = defaultdict(lambda: defaultdict(float))
    for c in cur + flat + don:
        if c['cl']: dly[c['ea']][int(c['cl'] // 86400)] += BD.R(c); dly['PROFILE' if c['ea'] not in ('atr-candle-breakout-xau', 'donchian-scalper-xau') else '_'][int(c['cl'] // 86400)] += BD.R(c)
    import numpy as np; days = sorted({d for v in dly.values() for d in v}); a = [dly['atr-candle-breakout-xau'].get(d, 0) for d in days]
    info['daily_corr_with_atr'] = {k: round(float(np.corrcoef(a, [v.get(d, 0) for d in days])[0, 1]), 3) for k, v in dly.items() if k not in ('_', 'atr-candle-breakout-xau')}; print(info)
    for k, x in sets.items():
        x = sorted(x, key=lambda c: (c['op'], c['ea'])); (H / f'INPUTS-{k}.json').write_text(json.dumps(dict(base, candidates=x, _note=base['_note'] + f'; + ATR Candle, variant {k}'), separators=(',', ':')), encoding='utf-8')
        info[k] = dict(eas=len({c['ea'] for c in x}), trades=len(x)); print(k, info[k])
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8')


def run(j): return M.job(j)


if __name__ == '__main__':
    if sys.argv[1] == 'stream': stream(); sys.exit()
    todo = [j for j in JOBS if not M.out_file(j).exists()]
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 9) as ex:
        for j in ex.map(run, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)
