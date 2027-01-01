"""Owner 2026-12-31: re-check the FTMO sims with the gap-trading block (guard FTMOGapBlock + Calyx Weekend Flat marks, 2 h before a >= 2 h close)
and list the 2026 entries it blocks per EA. The sims so far never modelled the block. Rules mirrored from the helper (New York wall clock, UTC epochs):
  weekly    : non-crypto, Friday 15:00 NY (17:00 - 120 min) until Sunday 17:00 NY
  early-halt: US index / metal (cls 1) on MLK, Presidents, Memorial, Juneteenth, July 4 (observed), Labor, Thanksgiving: block 10:30 NY -> 18:30 NY;
              day after Thanksgiving 10:30 -> 23:00 NY; July 3 (Mon-Thu) 10:30 -> 18:30 NY
  Good Friday (cls 1|4, not FX): v1.10 block from 10:30 NY on the previous weekday; v1.20 from 15:00 NY (2 h before the 17:00 NY close); until Monday 00:00
  Christmas / New Year (cls 1|2|4): eve block from 10:30 NY (v1.10 both; v1.20 New Year eve 15:00 NY); v1.10 until the next weekday 00:00 UTC, v1.20 until
              18:00 NY on the holiday
An entry whose open time falls in a block window is removed (the guard refuses it; nothing replaces it). Broker session breaks are < 2 h on these symbols.
Streams: Best Plus 16 Out Of Sample 2026-12-30 CMP_{BP18,STD}_{IN,OOS}_BTCC (FTMO prices + real BTC commission). Engines as BTC Commission Resim 2026-12-31.
  python gap.py count   -> BLOCKED.json      python gap.py sims  -> RESULTS.json"""
import json, sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; O = H.parent / 'Best Plus 16 Out Of Sample 2026-12-30'
UTC = timezone.utc


def nth(y, m, wd, n):   # wd Mon=0
    d = date(y, m, 1); return d + timedelta(days=(wd - d.weekday()) % 7 + 7 * (n - 1))


def last(y, m, wd):
    d = (date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)); return d - timedelta(days=(d.weekday() - wd) % 7)


def ny_dst(u):
    on = datetime.combine(nth(u.year, 3, 6, 2), datetime.min.time(), UTC) + timedelta(hours=7)
    off = datetime.combine(nth(u.year, 11, 6, 1), datetime.min.time(), UTC) + timedelta(hours=6); return on <= u < off


def ny(d, minutes):   # NY wall clock -> UTC epoch
    g = datetime.combine(d, datetime.min.time(), UTC) + timedelta(minutes=minutes, hours=5)
    return int((datetime.combine(d, datetime.min.time(), UTC) + timedelta(minutes=minutes, hours=4 if ny_dst(g) else 5)).timestamp())


def observed(d): return d - timedelta(days=1) if d.weekday() == 5 else (d + timedelta(days=1) if d.weekday() == 6 else d)
def prevwd(d):
    x = d - timedelta(days=1)
    while x.weekday() >= 5: x -= timedelta(days=1)
    return x
def nextwd(d):
    x = d + timedelta(days=1)
    while x.weekday() >= 5: x += timedelta(days=1)
    return x


def easter(y):
    a, b, c = y % 19, y // 100, y % 100; d, e = b // 4, b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3; h = (19 * a + b - d - g + 15) % 30; i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451; return date(y, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def windows(ver):
    W = []   # (from, to, cls mask, label)
    B, E = 10 * 60 + 30, 15 * 60   # block start: 12:00 flat - 90 min; eve block 17:00 close - 120 min
    for y in range(2016, 2028):
        for d, nm in ((nth(y, 1, 0, 3), 'MLK'), (nth(y, 2, 0, 3), 'Presidents'), (last(y, 5, 0), 'Memorial'), (observed(date(y, 6, 19)), 'Juneteenth'),
                      (observed(date(y, 7, 4)), 'July 4'), (nth(y, 9, 0, 1), 'Labor'), (nth(y, 11, 3, 4), 'Thanksgiving')):
            W.append((ny(d, B), ny(d, 18 * 60 + 30), 1, nm))
        tg = nth(y, 11, 3, 4) + timedelta(days=1); W.append((ny(tg, B), ny(tg, 23 * 60), 1, 'Thanksgiving Fri'))
        j3 = date(y, 7, 3)
        if j3.weekday() <= 3: W.append((ny(j3, B), ny(j3, 18 * 60 + 30), 1, 'July 3'))
        gf = easter(y) - timedelta(days=2); W.append((ny(prevwd(gf), B if ver == 110 else E), int(datetime.combine(nextwd(gf), datetime.min.time(), UTC).timestamp()), 1 | 4, 'Good Friday'))
        for d, nm in ((observed(date(y, 12, 25)), 'Christmas'), (observed(date(y + 1, 1, 1)), 'New Year')):
            start = ny(prevwd(d), E if (ver == 120 and nm == 'New Year') else B)
            end = int(datetime.combine(nextwd(d), datetime.min.time(), UTC).timestamp()) if ver == 110 else ny(d, 18 * 60)
            W.append((start, end, 1 | 2 | 4, nm))
    return W


def cls(sym):
    s = sym.upper()
    if any(k in s for k in ('BTC', 'ETH')): return 0
    if any(k in s for k in ('XAU', 'XAG', 'US100', 'USTEC', 'US30', 'US500', 'NAS')): return 1
    if len(s) >= 6 and s[:6].isalpha(): return 2
    return 4


def blocked(c, W):
    k = cls(c['symbol'])
    if k == 0: return None
    u = datetime.fromtimestamp(c['op'], UTC); n = u - timedelta(hours=4 if ny_dst(u) else 5); m = n.hour * 60 + n.minute
    if (n.weekday() == 4 and m >= 15 * 60) or n.weekday() == 5 or (n.weekday() == 6 and m < 17 * 60): return 'Friday (2 h before the weekend)'
    for a, b, mask, nm in W:
        if a <= c['op'] < b and mask & k: return nm
    return None


R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']   # noqa: E731


def count():
    out = {}
    for nm in ('BP18', 'STD'):
        for w in ('IN', 'OOS'):
            d = json.loads((O / f'INPUTS-CMP_{nm}_{w}_BTCC.json').read_text())
            for ver in (110, 120):
                W = windows(ver); keep, rows = [], []
                for c in d['candidates']:
                    why = blocked(c, W)
                    (rows if why else keep).append((c, why))
                f = O / f'INPUTS-CMP_{nm}_{w}_GAP{ver}.json'
                f.write_text(json.dumps(dict(d, candidates=[c for c, _ in keep], _note=d.get('_note', '') + f' | gap block v{ver/100:.2f} applied (Gap Block Sims 2026-12-31)')), encoding='utf-8')
                key = f'{nm} {w} v{ver/100:.2f}'; yr = defaultdict(lambda: [0, 0.0])
                for c, _ in rows: y = datetime.fromtimestamp(c['op'], UTC).year; yr[y][0] += 1; yr[y][1] += R(c)
                r26 = [(c, why) for c, why in rows if datetime.fromtimestamp(c['op'], UTC).year == 2026]
                ea26 = defaultdict(lambda: [0, 0.0, Counter()])
                for c, why in r26: e = ea26[c['ea']]; e[0] += 1; e[1] += R(c); e[2][why] += 1
                out[key] = dict(total=len(d['candidates']), blocked=len(rows), blocked_R=round(sum(R(c) for c, _ in rows), 2),
                                by_year={y: [v[0], round(v[1], 2)] for y, v in sorted(yr.items())},
                                y2026={k: dict(trades=v[0], R=round(v[1], 2), why=dict(v[2])) for k, v in sorted(ea26.items(), key=lambda x: -x[1][0])},
                                y2026_list=[dict(ea=c['ea'], open_utc=datetime.fromtimestamp(c['op'], UTC).strftime('%Y-%m-%d %H:%M'), side=c['side'], R=round(R(c), 2), why=why) for c, why in r26])
                print(key, out[key]['blocked'], out[key]['blocked_R'], flush=True)
    (H / 'BLOCKED.json').write_text(json.dumps(out, indent=1, default=str)); return out


def sims():
    sys.path.insert(0, str(O)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards')); sys.path.insert(0, str(H.parent / 'BTC Commission Resim 2026-12-31'))
    import ftmo2step as F2, best2s as B2, compare as CP, resim as RS
    P = H / 'RESULTS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    win = {'IN': (date(2022, 1, 3), date(2025, 12, 15)), 'OOS': (date(2020, 1, 2), date(2021, 6, 30))}
    for nm, lab in (('BP18', 'Best Plus 16'), ('STD', 'Steady 12')):
        for w in ('IN', 'OOS'):
            for tag in ('BTCC', 'GAP120'):   # v1.10 2-Step IN also in RESULTS.json (identical to BTCC within 0.3 pt)
                fname = f'CMP_{nm}_{w}_{tag}'
                k2 = f'2-Step | {lab} | {w} | {tag}'
                if k2 not in OUT and nm == 'BP18':
                    ss = F2.starts(*win[w]); res = {}
                    with ProcessPoolExecutor(11, initializer=RS.init2, initargs=(fname,)) as ex:
                        r = .0025; res['0.25%'] = F2.summ(list(ex.map(F2.one, [(s, (r, 0, 0, 1), (r, 0, 0, 0)) for s in ss], chunksize=24)))
                        if w == 'IN':
                            p = ex.submit(B2.path2026, r).result(); res['0.25%']['path2026'] = {x: p[x] for x in ('events', 'challenges', 'paid', 'net')}
                    OUT[k2] = res; P.write_text(json.dumps(OUT, indent=1, default=str)); print(k2, json.dumps(res), flush=True)
                k1 = f'1-Step | {lab} | {w} | {tag}'
                if k1 not in OUT:
                    a, b, _ = CP.WIN[w]; ss = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
                    with ProcessPoolExecutor(11, initializer=CP.init, initargs=(fname, w)) as ex:
                        res = list(ex.map(CP.one, [(CP.STDC if nm == 'STD' else CP.P1, d) for d in ss], chunksize=16))
                    OUT[k1] = CP.summ(res); P.write_text(json.dumps(OUT, indent=1, default=str)); print(k1, json.dumps(OUT[k1]), flush=True)
    print('DONE')


if __name__ == '__main__': {'count': count, 'sims': sims}[sys.argv[1]]()
