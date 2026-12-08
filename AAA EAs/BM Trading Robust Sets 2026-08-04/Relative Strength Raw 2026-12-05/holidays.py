"""Execution audit: trades on NYSE full holidays (the sheet skips them; CFD quotes still run on some, e.g. Labor Day / MLK / Presidents with
early futures halts) and trades held past the trade day. Writes HOLIDAYS.json; MAIN-without-holiday-trades sensitivity in R."""
import gzip, json
from datetime import date, timedelta, datetime
from pathlib import Path
H = Path(__file__).resolve().parent; DEP = 10000


def nth(y, m, wd, n):
    d = date(y, m, 1); d += timedelta(days=(wd - d.weekday()) % 7); return d + timedelta(weeks=n - 1)


def last(y, m, wd):
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1); return d - timedelta(days=(d.weekday() - wd) % 7)


def obs(d): return d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d


def easter(y):
    a = y % 19; b, c = divmod(y, 100); d, e = divmod(b, 4); f = (b + 8) // 25; g = (b - f + 1) // 3; h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4); l_ = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l_) // 451; mo = (h + l_ - 7 * m + 114) // 31; dy = (h + l_ - 7 * m + 114) % 31 + 1
    return date(y, mo, dy)


HOL = set()
for y in range(2019, 2027):
    HOL |= {obs(date(y, 1, 1)), nth(y, 1, 0, 3), nth(y, 2, 0, 3), easter(y) - timedelta(days=2), last(y, 5, 0), obs(date(y, 7, 4)), nth(y, 9, 0, 1), nth(y, 11, 3, 4), obs(date(y, 12, 25))}
    if y >= 2022: HOL.add(obs(date(y, 6, 19)))
HOL |= {date(2025, 1, 9)}   # national day of mourning (Carter)
out = {}
for v in ('MAIN', 'LONG', 'SHORT', 'Z10', 'Z15', 'NOBETA', 'OWNMOVE'):
    T = sorted(json.loads(gzip.open(H / 'native' / f'nw-USTEC-{v}-all' / 'trades.json.gz').read()), key=lambda t: t['close_time']); bal = DEP; hol = []; cross = []; tot = 0
    for t in T:
        r = t['net_profit'] / (0.01 * bal); bal += t['net_profit']; tot += r
        o = datetime.fromisoformat(t['open_time'][:19]) - timedelta(hours=4); c = datetime.fromisoformat(t['close_time'][:19]) - timedelta(hours=4)
        if o.date() in HOL: hol.append((t['open_time'][:10], round(r, 2)))
        if c.date() != o.date(): cross.append((t['open_time'][:10], t['close_time'][:16], round(r, 2)))
    out[v] = dict(trades=len(T), total_r=round(tot, 1), holiday_trades=len(hol), holiday_r=round(sum(x[1] for x in hol), 2), without_holiday_r=round(tot - sum(x[1] for x in hol), 1),
                  held_past_day=len(cross), held_past_day_r=round(sum(x[2] for x in cross), 2), holiday_list=hol, held_list=cross)
    print(v, {k: out[v][k] for k in ('trades', 'total_r', 'holiday_trades', 'holiday_r', 'without_holiday_r', 'held_past_day', 'held_past_day_r')})
print('MAIN held', out['MAIN']['held_list'])
(H / 'HOLIDAYS.json').write_text(json.dumps(out, indent=1))
