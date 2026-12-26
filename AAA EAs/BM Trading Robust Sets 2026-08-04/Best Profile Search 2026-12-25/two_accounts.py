"""Owner 2026-12-25: two FTMO 1-Step $25k accounts in 2026 - account A = current Best 1-Step (CUR), account B = Steady 12 as built (P3_WD). Same path rules as path2020.py
(challenge 2026-01-01, funded 3 days after the pass, payout every 30 days, 90%, new challenge after a loss, fee $463 each assumed as before). Records every OPENED trade
(after the guard) so opposite positions across the two accounts (same symbol, opposite side, open at the same time) can be listed. -> TWO_ACCOUNTS_2026.json"""
import json, sys
from datetime import date, timedelta, datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import sim as RC
RC.PATCH = RC.PATCH + [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
                        "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'], p['ea'], x['op'], x['cl'], x['side'], x['symbol'])); bal += net;")]
FEE = 463; SIZE = 25000; out = {}
for k in ('CUR', 'P3_WD'):
    F = RC.setup(k, 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; END = FP.pts(date(2026, 12, 15))
    M = {}; ev = []; tr = []; t = FP.pts(date(2026, 1, 1)); n = 0
    def row(x): return M.setdefault(FP.pday(x).strftime('%Y-%m'), dict(trades=0, wins=0, net=0.0, R=0.0, gw=0.0, gl=0.0, payout=0.0, fees=0))
    while t < END:
        n += 1; row(t)['fees'] += FEE; FP.TR = []
        ch = FP.phase(SIZE, True, t, False, END); phs = [('challenge', list(FP.TR))]
        if ch['status'] == 'passed':
            ev.append(('Y', FP.pday(ch['t']).isoformat())); tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; FP.TR = []
            fu = FP.phase(SIZE, True, tf, True, END); phs.append(('funded', list(FP.TR)))
            for tt, p in FP.PAYS: row(tt)['payout'] += p
        else: fu = None; ev.append(('X challenge' if ch['status'] == 'breach' else ch['status'], FP.pday(ch['t']).isoformat() if ch.get('t') else None))
        for ph, L in phs:
            for tt, net, rk, ea, op, cl, side, sym in L:
                r = row(tt); r['trades'] += 1; r['wins'] += net > 0; r['net'] += net; r['R'] += net / rk if rk else 0; r['gw' if net > 0 else 'gl'] += abs(net)
                tr.append(dict(ea=ea, symbol=sym, side=side, op=op, cl=cl, net=round(net, 2), R=round(net / rk, 2) if rk else 0, phase=ph, account=n))
        if fu is not None:
            ev.append(('X funded' if fu['status'] == 'breach' else 'alive', FP.pday(fu['t']).isoformat() if fu['status'] == 'breach' else None))
            if fu['status'] != 'breach': break
            t = FP.pts(FP.pday(fu['t']) + timedelta(days=1)); continue
        if ch['status'] != 'breach': break
        t = FP.pts(FP.pday(ch['t']) + timedelta(days=1))
    out[k] = dict(events=ev, months={m: {a: round(b, 2) if isinstance(b, float) else b for a, b in r.items()} for m, r in sorted(M.items())}, trades=tr)
    print(k, ev, 'payouts', round(sum(r['payout'] for r in M.values())), flush=True)
ts = lambda e: datetime.fromtimestamp(e, timezone.utc).strftime('%Y-%m-%d %H:%M')  # noqa: E731
opp = []
for a in out['CUR']['trades']:
    for b in out['P3_WD']['trades']:
        if a['symbol'] == b['symbol'] and a['side'] != b['side'] and a['op'] < b['cl'] and b['op'] < a['cl']:
            s, e = max(a['op'], b['op']), min(a['cl'], b['cl'])
            opp.append(dict(symbol=a['symbol'], overlap_from=ts(s), overlap_to=ts(e), minutes=round((e - s) / 60), A_ea=a['ea'], A_side=a['side'], A_open=ts(a['op']), A_R=a['R'],
                            B_ea=b['ea'], B_side=b['side'], B_open=ts(b['op']), B_R=b['R']))
opp.sort(key=lambda z: z['overlap_from']); out['opposite'] = opp
(H / 'TWO_ACCOUNTS_2026.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print('opposite overlaps', len(opp))
