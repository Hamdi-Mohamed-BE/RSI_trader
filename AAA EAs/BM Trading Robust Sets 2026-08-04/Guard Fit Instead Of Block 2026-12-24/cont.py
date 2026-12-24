"""Continuous account (no target / breach stop / withdrawals), $100k, guard variants of fit.py, 2026 and 2020-26, current profile stream: R, $, PF, closed / floating DD,
worst day, blocked and shrunk counts. Engine = Best 1-Step Last Week 2026-12-20/week.py run() with its guard block replaced."""
import json, math, sys
from collections import Counter
from datetime import datetime
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; W = H.parent / 'Best 1-Step Last Week 2026-12-20/week.py'
src = W.read_text(encoding='utf-8')
OLD = src[src.index("            if guard and not why:\n"):src.index("            if why or lot <= 0:")]
NEW = """            if guard and not why:
                e = eq(); cap = 0.005 * bal; opn = sum(p['risk'] for p in live.values()); sym = sum(p['risk'] for p in live.values() if p['symbol'] == c['symbol'])
                if latch: why = 'daily_latch_2.5'
                elif LIM7 and ent >= 7: why = 'daily_7_entry_limit'
                elif LOSS3 and losses >= 3: why = 'daily_3_losing_trades'
                elif BESTCAP and e - anchor >= (0.049 if FIT and not SPACING else 0.045) * C - 1e-8: why = 'best_day_cap_4.5'
                elif SPACING and t < last + 3: why = 'entry_3s_spacing'
                else:
                    room = min(0.025 * bal - opn, (4 if (US2 and c['symbol'] == 'USTEC') else 3) * cap - sym, 0.025 * C - (anchor - min(e, bal - opn)))
                    if risk > room + 1e-7:
                        if not FIT: why = 'no_room_2.5'
                        else:
                            mn, st = SPEC[c['symbol']]['minimum'], SPEC[c['symbol']]['step']; lot = round(math.floor(room / c['unit_risk'] / st + 1e-9) * st, 2); risk = lot * c['unit_risk']
                            if lot < mn - 1e-9 or risk < 0.001 * bal: why = 'no_room_2.5'
                            else: SHR.append(risk / cap)
"""
src = src.replace(OLD, NEW)
for a, b in [("    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]", "    cands = [c for c in json.loads(SRCF.read_text())['candidates'] if A <= c['op'] < Z]"),
             ('        if failed: break\n', ''), ("        e = eq(); mineq = min(mineq, (e, t));", "        EQ.append((t, eq(), bal)); e = eq(); mineq = min(mineq, (e, t));"),
             ('c = x; lot, why = lots_for(bal, c, guard)', 'c = x; lot, why = lots_for(FIXC if FIXC else bal, c, guard)')]:
    assert src.count(a) == 1, a[:40]; src = src.replace(a, b)
code = compile(src.split("if __name__ == '__main__':")[0], 'cont', 'exec')
VARS = {'NO GUARD': None, 'CUR_US2': (False, True, True, True, True, True), 'NEW_US2': (True, False, True, True, True, True), 'CUR': (False, True, True, True, True), 'FIT': (True, True, True, True, True), 'NOSP': (False, False, True, True, True), 'FITNS': (True, False, True, True, True),
        'FITNB': (True, False, False, True, True), 'FITNS_NOL3': (True, False, True, False, True), 'FITNS_NOL3_NO7': (True, False, True, False, False)}
out = {}
for win, a, z in (('2026', (2026, 1, 1), (2026, 12, 15)), ('2020-26', (2020, 1, 1), (2026, 12, 15))):
    for v, f in VARS.items():
        G = dict(__name__='wk', __file__=str(W)); exec(code, G); G['SRCF'] = H.parent / 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json'; G['EQ'] = []; G['SHR'] = []; G['FIXC'] = 100000.0
        vv = (f if f else (False, True, True, True, True)); vv = tuple(vv) + (False,) * (6 - len(vv)); G['FIT'], G['SPACING'], G['BESTCAP'], G['LOSS3'], G['LIM7'], G['US2'] = vv
        G['A'] = datetime(*a, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(*z, tzinfo=G['PR']).timestamp()
        G['SPEC'] = {k: (dict(minimum=v_[0], step=v_[1]) if isinstance(v_, tuple) else v_) for k, v_ in G['SPEC'].items()}
        r = G['run'](100000.0, f is not None); tr = r['trades']; eqv = np.array([x[1] for x in G['EQ']]); balv = np.array([x[2] for x in G['EQ']])
        w = sum(x['net'] for x in tr if x['net'] > 0); l = -sum(x['net'] for x in tr if x['net'] < 0); pk = np.maximum.accumulate(eqv); pkb = np.maximum.accumulate(balv)
        days = {}; [days.__setitem__(k, days.get(k, 0) + x['net']) for x in tr for k in [datetime.fromtimestamp(x['cl'] or x['op'], G['PR']).date()]]
        out[f'{win} {v}'] = dict(trades=len(tr), R=round(sum(x['net'] for x in tr) / 500, 1), net=round(sum(x['net'] for x in tr)), PF=round(w / l, 2), closed_dd=round(float((pkb - balv).max())),
                                 floating_dd=round(float((pk - eqv).max())), worst_day=round(min(days.values())), best_day=round(max(days.values())), blocked=len(r['blocked']),
                                 shrunk=len(G['SHR']), shrunk_avg_size=round(float(np.mean(G['SHR'])), 2) if G['SHR'] else None, why=dict(Counter(b['why'] for b in r['blocked']).most_common()))
        print(win, v, json.dumps(out[f'{win} {v}']), flush=True)
(H / 'CONT.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print('saved')
