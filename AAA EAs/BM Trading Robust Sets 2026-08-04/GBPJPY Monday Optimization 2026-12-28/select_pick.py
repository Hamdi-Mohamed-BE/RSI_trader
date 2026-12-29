"""Frozen selection of PLAN.md (both studies): python select_pick.py <study folder> <min dev trades> <wf start epoch> <oos start epoch>
1 eligible dev trades >= min, rank dev R/DD; 2 plateau >= 70% of one-step neighbours dev R > 0, first 3 = finalists; 3 validation R > 0 and R/DD >= raw;
4 walk-forward 3 y / 1 y pre-OOS, plateau pick per fold (mean t of setting + neighbours, >= 30 train trades), 2,000 blind runs (random eligible config per fold,
= robustness.walk_forward's scrambled-score pick, vectorised); p <= 0.10. -> SELECT.json"""
import importlib.util, json, math, sys
from pathlib import Path
import numpy as np
F = Path(sys.argv[1]); MIN = int(sys.argv[2]); WF0 = int(sys.argv[3]); OOS0 = int(sys.argv[4])
s = importlib.util.spec_from_file_location('eng', F / 'engine.py'); E = importlib.util.module_from_spec(s); s.loader.exec_module(E)
S = json.loads((F / 'SEARCH.json').read_text()); RAWK = E.key(E.RAW); raw = S[RAWK]
cfg = {E.key(c): c for c in E.configs()}; nb = {k: [E.key(d) for d in E.neighbours(c)] for k, c in cfg.items()}
elig = [k for k in S if S[k]['dev']['trades'] >= MIN]; rank = sorted(elig, key=lambda k: -S[k]['dev']['RDD'])
def plateau(k): n = [x for x in nb[k] if x in S]; return sum(S[x]['dev']['R'] > 0 for x in n) / max(1, len(n))
fin = []
for k in rank:
    p = plateau(k)
    if p >= 0.70: fin.append(dict(key=k, plateau=round(p, 3), **{w: S[k][w] for w in ('dev', 'val')}))
    if len(fin) == 3: break
for f in fin: f['val_pass'] = f['val']['R'] > 0 and f['val']['RDD'] >= raw['val']['RDD']
ok = [f for f in fin if f['val_pass']]; pick = max(ok, key=lambda f: f['val']['RDD'])['key'] if ok else None
# walk-forward
L = json.loads((F / 'LEDGERS_PREOOS.json').read_text()); keys = list(L); idx = {k: i for i, k in enumerate(keys)}
folds = []; t0 = WF0 + 1095 * 86400
while t0 < OOS0: folds.append((t0 - 1095 * 86400, t0, t0, min(OOS0, t0 + 365 * 86400))); t0 += 365 * 86400
def win(k, a, b): return np.array([r for e, r in L[k] if a <= e < b])
def tstat(v): return float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))) if len(v) > 1 and v.std(ddof=1) > 0 else float('nan')
res = []; blind_need = []
for a, b, c, d in folds:
    t = np.full(len(keys), -np.inf)
    for i, k in enumerate(keys):
        w = win(k, a, b)
        if len(w) >= 30:
            v = tstat(w); t[i] = v if not math.isnan(v) else -np.inf
    sc = np.full(len(keys), -np.inf)
    for i, k in enumerate(keys):
        if t[i] == -np.inf: continue
        g = [t[i]] + [t[idx[n]] for n in nb.get(k, []) if n in idx and t[idx[n]] != -np.inf]; sc[i] = float(np.mean(g))
    ch = keys[int(np.argmax(sc))]; test = win(ch, c, d); el = np.nonzero(sc != -np.inf)[0]
    res.append(dict(choice=ch, test_trades=len(test), test_R=round(float(test.sum()), 3))); blind_need.append((el, c, d, test))
chained = np.concatenate([x[3] for x in blind_need]); real_t = tstat(chained); rng = np.random.default_rng(20261111)
cache = {}
def tw(i, c, d):
    if (i, c) not in cache: cache[(i, c)] = win(keys[i], c, d)
    return cache[(i, c)]
bt = []
for _ in range(2000):
    path = np.concatenate([tw(int(rng.choice(el)), c, d) for el, c, d, _t in blind_need]); bt.append(tstat(path))
bt = np.array([x for x in bt if not math.isnan(x)]); pv = (int((bt >= real_t).sum()) + 1) / (len(bt) + 1)
wf = dict(folds=res, chained_R=round(float(chained.sum()), 3), chained_trades=len(chained), t=round(real_t, 3), p_value=round(pv, 4), verdict='PASS' if chained.sum() > 0 and pv <= 0.10 else 'FAIL')
out = dict(raw=dict(key=RAWK, **raw), eligible=len(elig), top10_dev=[dict(key=k, plateau=round(plateau(k), 3), dev=S[k]['dev']) for k in rank[:10]], finalists=fin, pick=pick, walk_forward=wf)
(F / 'SELECT.json').write_text(json.dumps(out, indent=1)); print(json.dumps(dict(raw_dev=raw['dev'], raw_val=raw['val'], finalists=fin, pick=pick, walk_forward=wf), indent=1))
