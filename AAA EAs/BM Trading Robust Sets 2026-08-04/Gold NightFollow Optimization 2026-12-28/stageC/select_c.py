"""Frozen selection (same rules as select_pick.py) with walk-forward from compact window stats: t of concatenated trades = from summed n / sum / sum of squares (identical maths)."""
import importlib.util, json, math, sys
from pathlib import Path
import numpy as np
F = Path(__file__).resolve().parent; MIN = 200
s = importlib.util.spec_from_file_location('eng', F / 'engine.py'); E = importlib.util.module_from_spec(s); s.loader.exec_module(E)
S = json.loads((F / 'SEARCH.json').read_text()); RAWK = E.key(E.RAW); raw = S[RAWK]; WF = json.loads((F / 'WFSTATS.json').read_text())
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
wins = [tuple(w) for w in WF['windows']]; widx = {w: i for i, w in enumerate(wins)}; keys = list(WF['stats']); A = np.array([WF['stats'][k] for k in keys], float); idx = {k: i for i, k in enumerate(keys)}
def tstat(n, s1, s2):
    if n < 2: return float('nan')
    m = s1 / n; v = (s2 - n * m * m) / (n - 1); return m / math.sqrt(v / n) if v > 0 else float('nan')
res = []; blind = []
for f in WF['folds']:
    tr = A[:, widx[(f[0], f[1])]]; te = A[:, widx[(f[2], f[3])]]
    t = np.array([tstat(*x) if x[0] >= 30 else -np.inf for x in tr]); t = np.where(np.isnan(t), -np.inf, t)
    sc = np.full(len(keys), -np.inf)
    for i, k in enumerate(keys):
        if t[i] == -np.inf: continue
        g = [t[i]] + [t[idx[n]] for n in nb.get(k, []) if n in idx and t[idx[n]] != -np.inf]; sc[i] = float(np.mean(g))
    ch = int(np.argmax(sc)); res.append(dict(choice=keys[ch], test_trades=int(te[ch, 0]), test_R=round(float(te[ch, 1]), 3))); blind.append((np.nonzero(sc != -np.inf)[0], te, ch))
tot = sum(b[1][b[2]] for b in blind); real_t = tstat(*tot); rng = np.random.default_rng(20261111); bt = []
for _ in range(2000):
    x = sum(b[1][int(rng.choice(b[0]))] for b in blind); bt.append(tstat(*x))
bt = np.array([x for x in bt if not math.isnan(x)]); pv = (int((bt >= real_t).sum()) + 1) / (len(bt) + 1)
wf = dict(folds=res, chained_R=round(float(tot[1]), 3), chained_trades=int(tot[0]), t=round(real_t, 3), p_value=round(pv, 4), verdict='PASS' if tot[1] > 0 and pv <= 0.10 else 'FAIL')
out = dict(raw=dict(key=RAWK, **raw), eligible=len(elig), top10_dev=[dict(key=k, plateau=round(plateau(k), 3), dev=S[k]['dev']) for k in rank[:10]], finalists=fin, pick=pick, walk_forward=wf)
(F / 'SELECT.json').write_text(json.dumps(out, indent=1)); print(json.dumps(dict(raw_dev=raw['dev'], raw_val=raw['val'], finalists=fin, pick=pick, walk_forward=wf), indent=1))
