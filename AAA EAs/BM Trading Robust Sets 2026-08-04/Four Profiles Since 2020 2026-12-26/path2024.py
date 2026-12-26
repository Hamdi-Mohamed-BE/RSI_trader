"""Owner 2026-12-26 (copy of Best Profile Search path_wd_2020.py, streams in this folder, guard and no guard): single path from 2024-01-01 from 2020-01-01 to 2026-12-15, FTMO 1-Step, $100k and $25k, CUR vs P3_PICK. Challenge -> funded 3 days after the pass, payout every 30 days (90%),
on any loss a new challenge starts the next day (fee $463 assumed at both sizes, as before). Engine sim.py (corrected guard). Records every closed trade, payout and event -> PATHWD2020.json."""
import json, sys
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / 'Best Profile Search 2026-12-25'))
import sim as RC
RC.S = H
RC.PATCH = RC.PATCH + [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
                        "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'], p['ea'])); bal += net;")]
FEE = 463; out = {}
GUARD = sys.argv[2] == 'guard'
for k in sys.argv[1].split(','):
    F = RC.setup(k, 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; END = FP.pts(date(2026, 12, 15))
    for size in (100000,):
        M = {}; ev = []; pts = []; fees = 0; t = FP.pts(date(2024, 1, 1)); n = 0; PL = []
        def row(x): return M.setdefault(FP.pday(x).strftime('%Y-%m'), dict(trades=0, wins=0, net=0.0, R=0.0, payout=0.0, fees=0, phase=''))
        while t < END:
            n += 1; fees += FEE; row(t)['fees'] += FEE; FP.TR = []
            ch = FP.phase(size, GUARD, t, False, END); bal = size; pts.append((FP.pday(t).isoformat(), size, 'C', n))
            for tt, net, rk, ea in FP.TR:
                r = row(tt); r['trades'] += 1; r['wins'] += net > 0; r['net'] += net; r['R'] += net / rk if rk else 0; r['phase'] = r['phase'] or 'challenge'
                bal += net; pts.append((FP.pday(tt).isoformat(), round(bal, 2), 'C', n))
            if ch['status'] != 'passed':
                d = FP.pday(ch['t']) if ch.get('t') else None; ev.append(dict(n=n, kind='X' if ch['status'] == 'breach' else ch['status'], phase='challenge', start=FP.pday(t).isoformat(), date=d and d.isoformat()))
                if ch['status'] != 'breach': break
                t = FP.pts(d + timedelta(days=1)); continue
            ev.append(dict(n=n, kind='Y', phase='challenge', start=FP.pday(t).isoformat(), date=FP.pday(ch['t']).isoformat()))
            tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; FP.TR = []
            fu = FP.phase(size, GUARD, tf, True, END)
            seq = sorted([(tt, 'T', net, rk) for tt, net, rk, ea in FP.TR] + [(tt, 'P', p, 0) for tt, p in FP.PAYS]); bal = size; pts.append((FP.pday(tf).isoformat(), size, 'F', n))
            for tt, kind, v, rk in seq:
                r = row(tt)
                if kind == 'T': r['trades'] += 1; r['wins'] += v > 0; r['net'] += v; r['R'] += v / rk if rk else 0; bal += v; r['phase'] = 'funded' if r['phase'] in ('', 'funded') else 'challenge+funded'
                else: r['payout'] += v; PL.append(dict(n=n, date=FP.pday(tt).isoformat(), payout=round(v), funded_start=FP.pday(tf).isoformat())); bal -= v / 0.9   # reward = 90% of the withdrawn profit
                pts.append((FP.pday(tt).isoformat(), round(bal, 2), 'F', n))
            ev.append(dict(n=n, kind='X' if fu['status'] == 'breach' else 'alive', phase='funded', start=FP.pday(tf).isoformat(), date=FP.pday(fu['t']).isoformat() if fu['status'] == 'breach' else None,
                           payouts=len(FP.PAYS), paid=round(sum(p for _, p in FP.PAYS))))
            if fu['status'] != 'breach': break
            t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
        pays = sum(r['payout'] for r in M.values())
        out[f'{k}_{size}_{sys.argv[2]}'] = dict(pays=PL, events=ev, challenges=n, fees=fees, payouts=round(pays), net=round(pays - fees), points=pts,
                                  months={m: {a: round(b, 1) if isinstance(b, float) else b for a, b in r.items()} for m, r in sorted(M.items())})
        print(k, size, 'challenges', n, 'payouts', round(pays), 'net', round(pays - fees), [(e['kind'], e['phase'], e['date']) for e in ev], flush=True)
(H / f"PATH2024-{sys.argv[1]}-{sys.argv[2]}.json").write_text(json.dumps(out), encoding='utf-8')
