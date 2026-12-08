"""Diagnostic only, AFTER the frozen decision in FINAL.json: finalists vs raw MAIN on every window (OOS shown for disclosure, not used to choose). -> DIAG.json"""
import json, sys
sys.path.insert(0, '.'); import search as S  # noqa: E402
F = json.load(open('FINAL.json')); out = {}
W = dict(dev=S.DEV, val=S.VAL, oos=S.OOS, all=S.ALL)
for i, f in enumerate(F['finalists']):
    rows = S.ledger(f['cfg']); out[f'F{i+1}'] = dict(cfg={k: v for k, v in f['cfg'].items() if S.BASE.get(k) != v}, plateau=f['plateau']['profitable_pct'], **{w: S.stats(rows, v) for w, v in W.items()})
    rows = [r for r in rows]; yrs = {}
    for d, e, r in rows: yrs[d[:4]] = round(yrs.get(d[:4], 0) + r, 1)
    out[f'F{i+1}']['years'] = yrs
raw = S.ledger(S.BASE); yrs = {}
for d, e, r in raw: yrs[d[:4]] = round(yrs.get(d[:4], 0) + r, 1)
out['RAW'] = dict(**{w: S.stats(raw, v) for w, v in W.items()}, years=yrs)
json.dump(out, open('DIAG.json', 'w'), indent=1)
for k, v in out.items():
    print(k, v.get('cfg', ''), 'plateau', v.get('plateau', ''))
    for w in W: s = v[w]; print('  ', w, s['n'], s['per_month'], s['per_day'], 'R', s['R'], 'PF', s['PF'], 'DD', s['DD'], 'RDD', s['RDD'], 'win', s['win'])
    print('   years', v['years'])
