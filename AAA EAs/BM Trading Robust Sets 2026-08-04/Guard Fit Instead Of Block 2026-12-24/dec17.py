"""17 Dec 2026 (and the week 14-18 Dec) under no guard / installed guard / NEW guard (shrink-to-fit, no 3 s refusal, best-day stop 4.9%).
Same native week stream and replay as Best 1-Step Last Week 2026-12-20 (fresh account Monday 14 Dec; roster as installed then: 3 Way Gold instead of Donchian, older Nasdaq 5M trail)."""
import json, math
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; WD = H.parent / 'Best 1-Step Last Week 2026-12-20'; W = WD / 'week.py'
src = W.read_text(encoding='utf-8')
OLD = src[src.index("            if guard and not why:\n"):src.index("            if why or lot <= 0:")]
NEW = """            if guard and not why:
                e = eq(); cap = 0.005 * bal; opn = sum(p['risk'] for p in live.values()); sym = sum(p['risk'] for p in live.values() if p['symbol'] == c['symbol'])
                if latch: why = 'daily_latch_2.5'
                elif ent >= 7: why = 'daily_7_entry_limit'
                elif losses >= 3: why = 'daily_3_losing_trades'
                elif e - anchor >= BESTCAP * C - 1e-8: why = 'best_day_cap'
                elif SPACING and t < last + 3: why = 'entry_3s_spacing'
                else:
                    room = min(0.025 * bal - opn, (4 if (US2 and c['symbol'] == 'USTEC') else 3) * cap - sym, 0.025 * C - (anchor - min(e, bal - opn)))
                    if risk > room + 1e-7:
                        if not FIT: why = 'no_room_2.5'
                        else:
                            mn, st = SPEC[c['symbol']]['minimum'], SPEC[c['symbol']]['step']; lot = round(math.floor(room / c['unit_risk'] / st + 1e-9) * st, 2); risk = lot * c['unit_risk']
                            if lot < mn - 1e-9 or risk < 0.001 * bal: why = 'no_room_2.5'
                            else: SHR[c['id']] = round(risk / cap, 2)
"""
src = src.replace(OLD, NEW); src = src.replace('        if failed: break\n', '')
code = compile(src.split("if __name__ == '__main__':")[0], 'w', 'exec'); NY = ZoneInfo('America/New_York')
out = {}
for size in (100000, 10000):
    for v, (g, f, sp, bc, u2) in {'NO GUARD': (False, False, True, 0.045, False), 'CURRENT GUARD': (True, False, True, 0.045, False), 'NEW GUARD': (True, True, False, 0.049, False),
                                     'CURRENT + USTEC 2%': (True, False, True, 0.045, True), 'NEW + USTEC 2%': (True, True, False, 0.049, True)}.items():
        G = dict(__name__='wk', __file__=str(W)); exec(code, G); G['FIT'], G['SPACING'], G['BESTCAP'], G['SHR'], G['US2'] = f, sp, bc, {}, u2
        G['SPEC'] = {k: (dict(minimum=x[0], step=x[1]) if isinstance(x, tuple) else x) for k, x in G['SPEC'].items()}
        r = G['run'](float(size), g); PR = G['PR']
        d17 = lambda t: datetime.fromtimestamp(t, PR).date().isoformat() == '2026-12-17'
        tr = [t for t in r['trades'] if d17(t['op'])]; bl = [b for b in r['blocked'] if d17(b['t'])]
        out[f'{size} {v}'] = dict(day_trades=[dict(ea=t['ea'], time=datetime.fromtimestamp(t['op'], NY).strftime('%m-%d %H:%M NY'), side=t['side'], R=t['R'], net=t['net'], risk=t['risk']) for t in tr],
                                 day_net=round(sum(t['net'] for t in tr), 2), blocked=[dict(ea=b['ea'], why=b['why']) for b in bl],
                                 week_trades=len(r['trades']), week_net=round(sum(t['net'] for t in r['trades']), 2), week_blocked=len(r['blocked']), shrunk={k: v for k, v in G['SHR'].items()})
        print(size, v, 'day', out[f'{size} {v}']['day_net'], [ (x['ea'], x['R'], x['net'], x['risk']) for x in out[f'{size} {v}']['day_trades']], 'blocked', out[f'{size} {v}']['blocked'], '| week', len(r['trades']), out[f'{size} {v}']['week_net'], 'blocked', len(r['blocked']), 'shrunk', len(G['SHR']))
(H / 'DEC17.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
