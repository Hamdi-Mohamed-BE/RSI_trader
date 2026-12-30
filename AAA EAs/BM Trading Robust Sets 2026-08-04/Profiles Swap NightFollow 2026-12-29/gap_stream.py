"""Owner 2026-12-29: "add the gap trading block and sim it". FTMO forbidden practice "gap trading": opening trades <= 2 h before a market closes for >= 2 h.
FTMO breaks read from the live FTMO M1 bars (read-only, 6 weeks to 2026-12-24): US100.cash / XAUUSD daily break 75 min (< 2 h, not a gap), weekend from Friday ~16:50-17:00 NY,
holiday early closes (e.g. Thanksgiving 300 min), USDJPY only the weekend. -> remove every candidate entry of the installed Steady 12 stream that opens inside a gap window:
non-crypto Friday 15:00 -> 16:30 NY (the weekend flat already covers 16:30 on), US holiday windows from 90 min before the holiday flat start (12:00 NY -> 10:30 NY).
BTC not changed (Steady BTC Gold Breakout is weekdays only). Writes INPUTS-STD_OLD_NAS_GAP.json + GAP_CUT.json (what was removed)."""
import importlib.util, json, collections
from datetime import datetime, timedelta, UTC
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); W = importlib.util.module_from_spec(s); s.loader.exec_module(W)
def gap(t, cls):
    if cls == 0: return None
    u = datetime.fromtimestamp(t, UTC); ny = u - timedelta(hours=4 if W.ny_dst(u) else 5); m = ny.hour * 60 + ny.minute
    if ny.weekday() == 4 and 15 * 60 <= m < 16 * 60 + 30: return 'friday'
    for a, b, c in W.HOL:
        if (c & cls) and a - 90 * 60 <= t < a: return 'holiday'
    return None
d = json.loads((H / 'INPUTS-STD_OLD_NAS.json').read_text()); keep, cut = [], []
for c in d['candidates']:
    why = gap(c['op'], W.sym_class(c['symbol']))
    (cut if why else keep).append((c, why))
R = lambda c: c['unit_gross'] / c['unit_risk'] if c['unit_risk'] else 0
by = collections.defaultdict(lambda: [0, 0.0])
for c, why in cut: by[(c['ea'], why)][0] += 1; by[(c['ea'], why)][1] += R(c)
out = dict(d); out['candidates'] = [c for c, _ in keep]; out['_note'] = 'STD_OLD_NAS minus gap-window entries (gap_stream.py)'
(H / 'INPUTS-STD_OLD_NAS_GAP.json').write_text(json.dumps(out), encoding='utf-8')
summ = dict(total=len(d['candidates']), removed=len(cut), removed_R_gross=round(sum(R(c) for c, _ in cut), 2),
            by_ea={f'{k[0]} ({k[1]})': dict(trades=v[0], R_gross=round(v[1], 2)) for k, v in sorted(by.items(), key=lambda x: -x[1][0])})
(H / 'GAP_CUT.json').write_text(json.dumps(summ, indent=1), encoding='utf-8'); print(json.dumps(summ, indent=1))
