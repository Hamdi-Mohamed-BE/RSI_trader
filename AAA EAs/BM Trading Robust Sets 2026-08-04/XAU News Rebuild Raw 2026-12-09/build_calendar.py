"""XAU News Rebuild Raw 2026-12-09 - official NFP / CPI / FOMC calendar 2016-01 -> 2026-12-04.
2020-01 -> 2026-10-02: copied from `US100 News Reversion Pipeline 2020-2024 2026-10-08/calendar.json` (official BLS schedule / Fed receipts, 2026-10-08).
2016-2019 + Oct-Dec 2026: dates from the official archive pages read 2026-12-09 (dates from the archive link file names):
  https://www.bls.gov/bls/news-release/empsit.htm, https://www.bls.gov/bls/news-release/cpi.htm,
  https://www.federalreserve.gov/monetarypolicy/fomchistorical2016.htm .. 2019.htm, https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm
Times: BLS Employment Situation and CPI 08:30 New York; FOMC statement 14:00 New York; press conference (PC) 14:30 New York.
ASSUMPTION (archive pages show no time): every 2016-2019 / late-2026 BLS release at 08:30 ET and every FOMC statement at 14:00 ET (standard since 2013).
Unscheduled 2019-10-04 call and 2020 emergency dates excluded. 2026-12-09 FOMC excluded (after the tick data end). python calendar.py"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
NFP = '''2016-01-08 2016-02-05 2016-03-04 2016-04-01 2016-05-06 2016-06-03 2016-07-08 2016-08-05 2016-09-02 2016-10-07 2016-11-04 2016-12-02
2017-01-06 2017-02-03 2017-03-10 2017-04-07 2017-05-05 2017-06-02 2017-07-07 2017-08-04 2017-09-01 2017-10-06 2017-11-03 2017-12-08
2018-01-05 2018-02-02 2018-03-09 2018-04-06 2018-05-04 2018-06-01 2018-07-06 2018-08-03 2018-09-07 2018-10-05 2018-11-02 2018-12-07
2019-01-04 2019-02-01 2019-03-08 2019-04-05 2019-05-03 2019-06-07 2019-07-05 2019-08-02 2019-09-06 2019-10-04 2019-11-01 2019-12-06
2026-11-06 2026-12-04'''.split()
CPI = '''2016-01-20 2016-02-19 2016-03-16 2016-04-14 2016-05-17 2016-06-16 2016-07-15 2016-08-16 2016-09-16 2016-10-18 2016-11-17 2016-12-15
2017-01-18 2017-02-15 2017-03-15 2017-04-14 2017-05-12 2017-06-14 2017-07-14 2017-08-11 2017-09-14 2017-10-13 2017-11-15 2017-12-13
2018-01-12 2018-02-14 2018-03-13 2018-04-11 2018-05-10 2018-06-12 2018-07-12 2018-08-10 2018-09-13 2018-10-11 2018-11-14 2018-12-12
2019-01-11 2019-02-13 2019-03-12 2019-04-10 2019-05-10 2019-06-12 2019-07-11 2019-08-13 2019-09-12 2019-10-10 2019-11-13 2019-12-11
2026-10-14 2026-11-10'''.split()
FOMC = {'2016-01-27': 0, '2016-03-16': 1, '2016-04-27': 0, '2016-06-15': 1, '2016-07-27': 0, '2016-09-21': 1, '2016-11-02': 0, '2016-12-14': 1,
        '2017-02-01': 0, '2017-03-15': 1, '2017-05-03': 0, '2017-06-14': 1, '2017-07-26': 0, '2017-09-20': 1, '2017-11-01': 0, '2017-12-13': 1,
        '2018-01-31': 0, '2018-03-21': 1, '2018-05-02': 0, '2018-06-13': 1, '2018-08-01': 0, '2018-09-26': 1, '2018-11-08': 0, '2018-12-19': 1,
        '2019-01-30': 1, '2019-03-20': 1, '2019-05-01': 1, '2019-06-19': 1, '2019-07-31': 1, '2019-09-18': 1, '2019-10-30': 1, '2019-12-11': 1,
        '2026-10-28': 1}


def ny_offset(d):   # US DST: second Sunday of March 02:00 -> first Sunday of November 02:00
    y = d.year
    mar = datetime(y, 3, 8); mar += timedelta(days=(6 - mar.weekday()) % 7)
    nov = datetime(y, 11, 1); nov += timedelta(days=(6 - nov.weekday()) % 7)
    return -4 if mar <= d < nov else -5


def ev(kind, day, hh, mm, src, pc=None):
    local = datetime.fromisoformat(day).replace(hour=hh, minute=mm); off = ny_offset(local)
    utc = (local - timedelta(hours=off)).replace(tzinfo=timezone.utc)
    e = dict(kind=kind, release_utc=utc.isoformat(), release_ny=local.isoformat() + f'{off:+03d}:00', epoch=int(utc.timestamp()), source=src)
    if pc is not None: e['press_conference'] = bool(pc)
    return e


def main():
    old = json.loads((B / 'US100 News Reversion Pipeline 2020-2024 2026-10-08/calendar.json').read_text(encoding='utf-8'))['events']
    out = []
    for e in old:
        x = dict(kind=e['kind'], release_utc=e['release_utc'], release_ny=e['release_ny'], epoch=e['epoch'], source=e['source'])
        if e['kind'] == 'FOMC': x['press_conference'] = True   # every scheduled meeting since 2019 has a press conference
        out.append(x)
    out += [ev('NFP', d, 8, 30, 'https://www.bls.gov/bls/news-release/empsit.htm') for d in NFP]
    out += [ev('CPI', d, 8, 30, 'https://www.bls.gov/bls/news-release/cpi.htm') for d in CPI]
    out += [ev('FOMC', d, 14, 0, ('https://www.federalreserve.gov/monetarypolicy/fomchistorical%s.htm' % d[:4]) if d < '2020' else 'https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm', pc) for d, pc in FOMC.items()]
    out.sort(key=lambda e: e['epoch'])
    assert len({e['epoch'] for e in out}) == len(out), 'duplicate event time'
    for e in out:   # sanity: NFP/CPI 08:30 NY, FOMC 14:00 NY, weekdays
        t = datetime.fromisoformat(e['release_ny'][:19]); assert t.weekday() < 5 and (t.hour, t.minute) == ((14, 0) if e['kind'] == 'FOMC' else (8, 30)), e
    cnt = {}
    for e in out: cnt.setdefault(e['release_utc'][:4], {}).setdefault(e['kind'], 0); cnt[e['release_utc'][:4]][e['kind']] += 1
    (H / 'calendar.json').write_text(json.dumps(dict(events=out, counts_by_year=cnt, note=__doc__), indent=1), encoding='utf-8')
    print(len(out), json.dumps(cnt))


if __name__ == '__main__':
    main()
