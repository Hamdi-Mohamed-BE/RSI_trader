"""2026-12-23 owner: "go with volatility targeting" (Algovibes BwvE3TzwzXs: exposure = target vol / 20-day realized vol, clipped 0..1.5x, applied next day).
Applied to the installed Best 1-Step profile (12 EAs, INPUTS-S_3WG) as a RISK MULTIPLIER m on the 0.5% base risk of every trade (buy & hold SPY version itself is
not tested: CFD index swap, see One Simple Rule Raw 2026-12-23). FROZEN BEFORE ANY SIM:
  sigma20(d) = std of the daily R of the signal source over the 20 weekdays BEFORE day d (UTC dates; days without trades = 0; closed trades by close day).
  target(d)  = median of all earlier sigma20 values (expanding, no look-ahead; >= 120 values needed, else m = 1).
  m(d) = clip(target / sigma20, LO, HI), used for every trade OPENED on day d.
  VTP  = source = the whole profile's daily R (fixed 0.5% R), clip 0.5 .. 1.5 (the video's 1.5x cap; floor 0.5 so no EA is switched off).
  VTPD = same, clip 0.25 .. 1.0 (only ever cuts risk: guard limits stay valid).
  VTA  = source = each trade's own symbol daily close-to-close % return (M1 bars, USTEC / XAUUSD / USDJPY), clip 0.5 .. 1.5.
Engine trick: unit_risk / m -> lots and R scale by m. For m > 1 the guard sees the trade as 0.5% risk although it risks 0.5% x m: the open-risk / symbol / daily
caps are then UNDERSTATED (optimistic) - disclosed. Same engines / window / 30-day payouts as Best 1-Step Add ETH Trend 2026-12-23. CUR reused (same engines).
Run from AAA EAs/EA store: uv run --with numpy --with pandas python "<this>" streams | sims [workers]"""
import importlib.util, json, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
BASE = B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json'; BARS = B / 'Best 1-Step Since 2019 2026-12-15/bars'
VARS = dict(VTP=('profile', 0.5, 1.5), VTPD=('profile', 0.25, 1.0), VTA=('asset', 0.5, 1.5))


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


ETHS = load('eths', B / 'Best 1-Step Add ETH Trend 2026-12-23/study.py'); summary = ETHS.summary; R = ETHS.R; ETHS.H = H
YR = lambda y: int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp())


def weekdays(a, b):
    d = np.arange(a, b + 1); return d[((d + 3) % 7) < 5]          # epoch-day numbers Mon..Fri (1970-01-01 = Thursday)


def mult_series(daily, days, lo, hi):
    """daily: dict day -> value; returns dict day -> m for every day in days."""
    v = np.array([daily.get(int(d), 0.0) for d in days]); out = {}; hist = []
    for i, d in enumerate(days):
        if i >= 20:
            s = float(np.std(v[i - 20:i]))
            if len(hist) >= 120 and s > 0: out[int(d)] = float(np.clip(np.median(hist) / s, lo, hi))
            else: out[int(d)] = 1.0
            if s > 0: hist.append(s)
        else: out[int(d)] = 1.0
    return out


def streams():
    base = json.loads(BASE.read_text(encoding='utf-8')); cs = base['candidates']; info = dict(profiles={'CUR': dict(all=summary(cs))}, mult={})
    d0, d1 = int(min(c['op'] for c in cs) // 86400) - 60, int(base['year_end_exclusive_epoch'] // 86400) + 1; days = weekdays(d0, d1)
    prof = defaultdict(float)
    for c in cs: prof[int((c['cl'] or base['year_end_exclusive_epoch']) // 86400)] += R(c)
    asset = {}
    for sym in sorted({c['symbol'] for c in cs}):
        m = np.load(BARS / f'{sym}_m1.npy', mmap_mode='r'); dd = (m[:, 0] // 86400).astype(np.int64); last = np.r_[np.nonzero(np.diff(dd))[0], len(dd) - 1]
        dc = np.asarray(m[last, 4]); asset[sym] = {int(a): float(r) for a, r in zip(dd[last][1:], np.diff(dc) / dc[:-1] * 100)}
    for k, (src, lo, hi) in VARS.items():
        ms = {'_p': mult_series(prof, days, lo, hi)} if src == 'profile' else {s: mult_series(asset[s], days, lo, hi) for s in asset}
        new = []
        for c in cs:
            mm = (ms['_p'] if src == 'profile' else ms[c['symbol']]).get(int(c['op'] // 86400), 1.0)
            new.append(dict(c, unit_risk=c['unit_risk'] / mm, vt_mult=round(mm, 4)))
        allm = np.array([x['vt_mult'] for x in new])
        info['mult'][k] = dict(mean=round(float(allm.mean()), 3), median=round(float(np.median(allm)), 3), at_low=round(float((allm <= lo + 1e-9).mean()), 3),
                               at_high=round(float((allm >= hi - 1e-9).mean()), 3), years={str(y): round(float(np.mean([x['vt_mult'] for x in new if YR(y) <= x['op'] < YR(y + 1)])), 3) for y in range(2020, 2027)})
        info['profiles'][k] = dict(all=summary(new), years={str(y): summary(new, YR(y), YR(y + 1)).get('total_r') for y in range(2020, 2027)})
        d = dict(base, candidates=new, _note=base['_note'] + f'; 2026-12-23 vol targeting {k} (Volatility Targeting Profile 2026-12-23/study.py)')
        for n in (k, k + 'NG'): (H / f'INPUTS-{n}.json').write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8')
        print(k, info['mult'][k], info['profiles'][k], flush=True)
    info['profiles']['CUR']['years'] = {str(y): summary(cs, YR(y), YR(y + 1)).get('total_r') for y in range(2020, 2027)}; print('CUR', info['profiles']['CUR'])
    (H / 'STREAMS.json').write_text(json.dumps(info, indent=1), encoding='utf-8')


def job(j):
    ETHS.H = H; return ETHS.job(j)


JOBS = [('fu', 'VTPD'), ('ch', 'VTPD'), ('ch', 'VTPDNG'), ('ch', 'VTP'), ('ch', 'VTA')]  # VTP / VTA funded only if their challenge looks useful (stream DD / worst day worse)


def sims(workers):
    todo = [j for j in JOBS if not ETHS.out_file(j).exists()]; print('todo', todo, flush=True)
    with ProcessPoolExecutor(workers) as ex:
        for j in ex.map(job, todo): print('finished', *j, flush=True)
    print('ALL DONE', flush=True)


if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'streams': streams()
    elif a == 'sims': sims(int(sys.argv[2]) if len(sys.argv) > 2 else 9)
