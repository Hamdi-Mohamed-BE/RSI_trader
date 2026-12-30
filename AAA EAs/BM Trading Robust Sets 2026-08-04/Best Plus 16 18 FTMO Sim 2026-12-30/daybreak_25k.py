"""2026-12-30 owner: "best and worst day broken down to each EA part of that day" for the 2026 $25k one-click path (run2026_25k.py, imported: it re-runs the path).
Day = FTMO day (Prague midnight); a trade's closed P&L (R x its real risk $) is booked on its close day. -> DAYBREAK_25K.json"""
import importlib.util, json
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('r25', H / 'run2026_25k.py'); M = importlib.util.module_from_spec(s); s.loader.exec_module(M)
FP, cand, R = M.FP, M.cand, M.R


def prague(t):
    u = datetime.fromtimestamp(t, timezone.utc); y = u.year
    ls = lambda m: (lambda z: z - timedelta(days=(z.weekday() + 1) % 7))(datetime(y, m, 31, 1, tzinfo=timezone.utc))  # noqa: E731
    return (u + timedelta(hours=2 if ls(3) <= u < ls(10) else 1)).date()


day = defaultdict(lambda: defaultdict(lambda: [0, 0.0, 0.0])); bal_at = {}
for t, cid, risk, bal in FP.TAK:
    c = cand[cid]; d = prague(c['cl']); e = day[d][c['ea']]; r = R(c); e[0] += 1; e[1] += r * risk; e[2] += r * risk / (0.0025 * bal if t < M.FP.pts(datetime(2026, 2, 16).date()) else 0.002 * bal)
    bal_at.setdefault(d, bal)
tot = {d: sum(v[1] for v in eas.values()) for d, eas in day.items()}
out = {}
for name, d in (('best', max(tot, key=tot.get)), ('worst', min(tot, key=tot.get))):
    eas = sorted(day[d].items(), key=lambda kv: -kv[1][1])
    out[name] = dict(day=str(d), weekday=d.strftime('%a'), usd=round(tot[d], 0), pct_of_25k=round(100 * tot[d] / 25000, 2), trades=sum(v[0] for v in day[d].values()),
                     per_ea=[dict(ea=k, trades=v[0], usd=round(v[1], 0), R=round(v[2], 2)) for k, v in eas])
top = sorted(tot.items(), key=lambda kv: kv[1]); out['worst5'] = [(str(d), round(v)) for d, v in top[:5]]; out['best5'] = [(str(d), round(v)) for d, v in top[-5:][::-1]]
(H / 'DAYBREAK_25K.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
