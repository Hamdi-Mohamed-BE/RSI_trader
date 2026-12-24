"""After the frozen decision (NO_IMPROVEMENT in both tracks): diagnostic OOS + all windows for raw and finalists, years, and walk-forward over each track's configs.
Labelled diagnostic: it changes nothing. python diag.py -> DIAG.json"""
import json, sys
from datetime import date, datetime, timezone
import numpy as np
from pathlib import Path
import search as S
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Calyx Research Pipeline')); import robustness  # noqa: E402
Z = np.load(S.H / 'ledgers.npz'); LED = {tuple(k): r for k, r in zip(Z['keys'], Z['R'])}
SR = json.loads((S.H / 'SEARCH.json').read_text())
YEARS = {str(y): (date(y, 1, 1), date(y + 1, 1, 1) if y < 2026 else date(2026, 12, 19)) for y in range(2020, 2027)}
for y, (a, b) in YEARS.items(): S.MASK[y] = (S.DAYS >= a) & (S.DAYS < b); S.MONTHS[y] = (b - a).days / 30.4375
S.MASK['last12m'] = S.DAYS >= date(2025, 12, 19); S.MONTHS['last12m'] = 12.0
out = {}
ep = np.array([datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() for d in S.DAYS])
for tr in ('A', 'B'):
    T = SR[tr]; rows = {'raw': T['finalists'] and None}
    cfgs = {'raw': S.RAW.copy() if tr == 'A' else (lambda c: (c.__setitem__(12, 1), c)[1])(S.RAW.copy())}
    for i, f in enumerate(T['finalists']): cfgs[f'finalist{i + 1}'] = np.array(f['cfg'])
    res = {}
    for n, c in cfgs.items():
        R = LED[tuple(float(x) for x in c)]
        res[n] = {w: S.metrics(R, w) for w in ['all', 'dev', 'val', 'oos', 'last12m'] + list(YEARS)}
    # walk-forward over every config of this track (day totals as observations), pre-OOS only
    keys = [k for k in LED if k[12] == (0.0 if tr == 'A' else 1.0)]
    pre = ep < datetime(2024, 12, 19, tzinfo=timezone.utc).timestamp()
    led = {str(k): [(float(e), float(np.nansum(LED[k][i]))) for i, e in enumerate(ep) if pre[i] and not np.isnan(LED[k][i]).all()] for k in keys}
    idx = {k: str(k) for k in keys}; nb = {}
    for k in keys:
        nb[str(k)] = [str(tuple(float(x) for x in n)) for n in S.neighbours(np.array(k)) if tuple(float(x) for x in n) in LED]
    folds = robustness.rolling_folds(int(datetime(2020, 1, 1, tzinfo=timezone.utc).timestamp()), int(datetime(2024, 12, 19, tzinfo=timezone.utc).timestamp()))
    wf = robustness.walk_forward(led, nb, folds)
    out[tr] = dict(windows=res, walk_forward=dict(verdict=wf['verdict'], p=wf['blind']['p_value'], chained=wf['chained'], folds=wf['folds'], configs=len(keys)))
    print(tr, 'walk-forward', wf['verdict'], wf['blind']['p_value'], wf['chained'])
    for n in res: print(' ', n, {w: (res[n][w]['trades'], res[n][w]['R'], res[n][w]['PF']) for w in ('dev', 'val', 'oos', 'all')})
(S.H / 'DIAG.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
