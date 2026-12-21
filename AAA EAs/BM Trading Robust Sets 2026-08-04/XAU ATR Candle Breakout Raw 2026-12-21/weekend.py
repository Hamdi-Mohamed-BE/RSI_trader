"""G11 with the Best 1-Step weekend / holiday flat applied (profile lane() of Best 1-Step 13 Since 2019, exits matched per position by analyze.positions). R after costs.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import importlib.util, json
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('an', H / 'analyze.py'); A = importlib.util.module_from_spec(s); s.loader.exec_module(A); BD = A.b13
def pos(key):
    ps, _ = A.positions(H / 'native/nw-XAUUSD-G11_MAIN-all'); O, D = BD.tables(H / 'native/nw-XAUUSD-G11_MAIN-all'); out = []
    ec = {(BD.ts(r[0]), BD.num(r[6]), BD.num(r[5])): BD.num(r[8]) for r in D if r[4] == 'in'}
    for p in ps:
        t, px, v = p['exits'][0]; e = ec[(p['op'], p['fill'], p['vol'])]; com = 2 * e; out.append(dict(p, com=com, entry_com=e, swap=p['cost'] - com, gross=p['side'] * (px - p['fill']) * 100 * v, exits=[(t, px, v, 0, '')], cmt=''))
    return out
BD.positions = pos; BD.NAME['g11'] = 'atr-candle-breakout-xau'; W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); cs, st, med = BD.lane('g11', W, BD.bars())
from datetime import datetime, timezone
x = sorted([dict(o=datetime.fromtimestamp(c['op'], timezone.utc).isoformat(), c=datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc).isoformat(), r=BD.R(c)) for c in cs], key=lambda r: r['c'])
o = dict(flat=st, usd_per_point=med, windows={k: A.ST.stats(x, *v) for k, v in A.ST.WINDOWS.items()}, years={y: A.ST.stats(x, *v).get('total_r') for y, v in A.ST.YEARS})
(H / 'WEEKEND_FLAT.json').write_text(json.dumps(o, indent=1), encoding='utf-8'); print(json.dumps(o))
