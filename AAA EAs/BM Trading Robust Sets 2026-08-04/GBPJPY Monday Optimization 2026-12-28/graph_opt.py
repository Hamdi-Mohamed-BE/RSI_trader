"""Optimisation graph: cumulative R of RAW, the finalists (and declared post-hoc leads) with dev / validation / OOS shading. python graph_opt.py <folder> <title> <oos start> <val start>"""
import importlib.util, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
F = Path(sys.argv[1]); TITLE = sys.argv[2]; OOS = datetime.fromisoformat(sys.argv[3]); VAL = datetime.fromisoformat(sys.argv[4])
s = importlib.util.spec_from_file_location('eng', F / 'engine.py'); E = importlib.util.module_from_spec(s); s.loader.exec_module(E)
sel = json.loads((F / 'SELECT.json').read_text()); lines = [('RAW', sel['raw']['key'])]
seen = set()
for i, f in enumerate(sel['finalists']):
    if f['dev'] in [x for x in seen]: continue
    seen.add(json.dumps(f['dev'])) if False else None
    if any(sel['finalists'][j]['dev'] == f['dev'] for j in range(i)): continue
    lines.append((f'Finalist {i + 1}', f['key']))
extra = json.loads((F / 'LEADS.json').read_text()) if (F / 'LEADS.json').exists() else []
lines += [(l['label'], l['key']) for l in extra]
def parse(k):
    c = {}
    for kv in k.split('|'):
        a, b = kv.split('='); c[a] = next(v for v in E.SPACE[a] if str(v) == b)
    return c
Ds = {}
def data(c):
    dm = c.get('DEC')
    if dm not in Ds: Ds[dm] = E.Data(dec_min=dm) if dm is not None else E.Data()
    return Ds[dm]
fig, ax = plt.subplots(figsize=(12.5, 6), dpi=140); cols = ['#555555', '#2a6fdb', '#e8890c', '#7b3fb5', '#1a9850']; out = {}
for (lab, k), col in zip(lines, cols):
    c = parse(k); tr = E.run(data(c), c)
    if isinstance(tr, list): t = np.array([x['cl'] for x in tr]); r = np.array([x['r'] for x in tr])
    else: o = np.argsort(tr['cl'], kind='stable'); t = tr['cl'][o]; r = tr['r'][o]
    d = [datetime.fromtimestamp(int(x), timezone.utc) for x in t]; e = np.cumsum(r)
    ax.plot(d, e, color=col, lw=2.2 if lab == 'RAW' else 1.8, label=f'{lab}: {e[-1]:+.1f}R, {len(r)} trades')
    out[lab] = dict(key=k, R=round(float(e[-1]), 2), trades=int(len(r)))
ax.axvspan(VAL, OOS, color='#f2c14e', alpha=0.15, lw=0); ax.axvspan(OOS, datetime.now(), color='#7fbf7f', alpha=0.12, lw=0)
yl = ax.get_ylim(); ax.text(VAL, yl[1], ' validation', va='top', fontsize=9, color='#8a6d00'); ax.text(OOS, yl[1], ' out of sample', va='top', fontsize=9, color='#2e6b2e')
ax.axhline(0, color='#999', lw=0.6); ax.set_ylabel('Cumulative R'); ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
ax.legend(loc='upper left', frameon=False, fontsize=9.5); ax.set_title(TITLE, fontsize=11); fig.tight_layout(); fig.savefig(F / 'OPTIMIZATION.png'); (F / 'GRAPH.json').write_text(json.dumps(out, indent=1)); print(out)
