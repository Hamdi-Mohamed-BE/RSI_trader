"""How much worse is a market entry at the break than the tester's exact stop fill? For every LIVE_STOP trade (stop filled at the range level in the tester), the first Dukascopy real
tick that crosses the level (ask >= level for a buy, bid <= level for a sell; window -3 / +15 min around the tester fill) gives the price a live stop order or the guarded market entry gets.
Slippage in R = (fill - level) x side / (1% of the level). Dukascopy and Exness quotes differ by a small offset -> estimate only. -> FILL_TICKS.json"""
import gzip, importlib.util, json, statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; s = importlib.util.spec_from_file_location('ticks', H.parents[1] / 'Research Data/Dukascopy Ticks/ticks.py'); TK = importlib.util.module_from_spec(s); s.loader.exec_module(TK)
T = json.loads(gzip.open(H / 'native/LIVE_STOP/trades.json.gz').read()); out = []; cache = {}
for t in T:
    o = datetime.fromisoformat(t['open_time']).replace(tzinfo=timezone.utc); d = o.date()
    if d not in cache: cache.clear(); cache[d] = TK.load('XAUUSD', d)
    tt, b, a = cache[d]
    if not len(tt): continue
    ms = int(o.timestamp() * 1000); i0, i1 = np.searchsorted(tt, ms - 180000), np.searchsorted(tt, ms + 900000)
    lvl = t['open_price']; side = 1 if t['side'] == 'Long' else -1
    seg = a[i0:i1] if side > 0 else b[i0:i1]
    hit = np.nonzero(seg >= lvl)[0] if side > 0 else np.nonzero(seg <= lvl)[0]
    if not len(hit): out.append(None); continue
    fill = seg[hit[0]]; out.append((fill - lvl) * side / (0.01 * lvl))
v = [x for x in out if x is not None]; yr = defaultdict(list)
for t, x in zip(T, out):
    if x is not None: yr[t['open_time'][:4]].append(x)
res = dict(trades=len(T), matched=len(v), not_found=len(out) - len(v), mean_slip_R=round(statistics.mean(v), 4), median_slip_R=round(statistics.median(v), 4),
           p90_slip_R=round(float(np.percentile(v, 90)), 4), total_slip_R=round(sum(v), 1), by_year={y: round(statistics.mean(x), 4) for y, x in sorted(yr.items())})
print(res); (H / 'FILL_TICKS.json').write_text(json.dumps(res, indent=1))
