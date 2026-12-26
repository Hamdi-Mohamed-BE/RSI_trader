"""Real-edge profile streams (owner 2026-12-25: "build profile with what you think is real edges"). EDGE8 = the 8 strong edges; EDGE9 = EDGE8 + Gold Breakout QL A.
Lanes from Aggressive Top EAs 2026-12-24/INPUTS-AGG.json (2020-01-01 -> 2026-12-15) + rel-strength from Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13S.json (same build, clipped to 2020+)."""
import json
from pathlib import Path
from datetime import datetime, timezone
H = Path(__file__).resolve().parent; B = H.parent
EDGE8 = ['usdjpy-london-open-momentum', 'overnight-bias-orb', 'twin-mom', 'usdjpy-gotobi', 'viewer-ndq-nx', 'noise-band-ql2-nq', 'usdjpy-breakout-nyc']
agg = json.loads((B / 'Aggressive Top EAs 2026-12-24/INPUTS-AGG.json').read_text()); f13 = json.loads((B / 'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13S.json').read_text())
lo = agg['year_begin_epoch']; hi = agg['year_end_exclusive_epoch']
rs = [x for x in f13['candidates'] if x['ea'] == 'rel-strength' and x['op'] >= lo and (x['cl'] or hi) < hi]
out = {}
for name, eas in (('EDGE8', EDGE8), ('EDGE9', EDGE8 + ['gold-breakout-ql-a'])):
    c = [x for x in agg['candidates'] if x['ea'] in eas] + rs
    d = dict(agg, candidates=sorted(c, key=lambda x: x['op']), _note=f'{name}: ' + ', '.join(eas + ['rel-strength']))
    (H / f'INPUTS-{name}.json').write_text(json.dumps(d), encoding='utf-8')
    R = sum((x['unit_gross'] + x['unit_commission'] + x['unit_swap']) / x['unit_risk'] for x in c)
    out[name] = dict(eas=len(eas) + 1, trades=len(c), R=round(R, 1)); print(name, out[name], 'rs', len(rs))
(H / 'STREAMS.json').write_text(json.dumps(out, indent=1))
