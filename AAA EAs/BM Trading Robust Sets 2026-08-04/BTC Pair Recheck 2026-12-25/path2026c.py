"""2026-12-25 owner: "show full detailed 2026 run on 25k and 100k". Single 2026 path, FTMO 1-Step, challenge 2026-01-01, funded 3 days after the pass, payout every 30 days (90%),
new account after a loss, fee $463 per challenge at both sizes (assumed). Corrected guard model of recheck.py (pending Gold Breakout reservation + unchecked GB fills) on NEW_US2.
Streams CUR / CUR_GB / CUR_NB / CUR_GBNB. Month rows: trades, wins, closed net, R, payouts; per-EA totals; blocked = entries that reached the guard and were not opened. -> PATH2026C.json"""
import json, importlib.util
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('rc', H / 'recheck.py'); RC = importlib.util.module_from_spec(s); s.loader.exec_module(RC)
RC.PATCH = RC.PATCH + [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
                        "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'], p['ea'])); bal += net;"),
                       ("            if guard and c['ea'] not in GB:\n", "            ATT.append((t, c['ea']))\n            if guard and c['ea'] not in GB:\n")]
RC.PATCH = [(a, b.replace("GBNOTE(t, c)", "GBNOTE(t, c); TK.append((t, c['ea']))")) for a, b in RC.PATCH]
FEE = 463; out = {}
for k in ('CUR', 'CUR_GB', 'CUR_NB', 'CUR_GBNB'):
    F = RC.setup(k, 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; END = FP.pts(date(2026, 12, 15))
    for size in (25000, 100000):
        M = {}; EA = {}; ev = []; fees = 0; t = FP.pts(date(2026, 1, 1))
        def row(x): return M.setdefault(FP.pday(x).strftime('%Y-%m'), dict(trades=0, wins=0, net=0.0, R=0.0, payout=0.0, blocked=0, phase=''))
        def book(ph):
            for tt, net, rk, ea in FP.TR:
                r = row(tt); r['trades'] += 1; r['wins'] += net > 0; r['net'] += net; rr = net / rk if rk else 0; r['R'] += rr
                r['phase'] = ph if r['phase'] in ('', ph) else 'challenge+funded'
                e = EA.setdefault(ea, dict(trades=0, wins=0, net=0.0, R=0.0, blocked=0)); e['trades'] += 1; e['wins'] += net > 0; e['net'] += net; e['R'] += rr
            att = {}; [att.__setitem__((tt, ea), att.get((tt, ea), 0) + 1) for tt, ea in FP.ATT]
            for tt, ea in FP.TK: 
                if att.get((tt, ea)): att[(tt, ea)] -= 1
            for (tt, ea), nb in att.items():
                if nb: row(tt)['blocked'] += nb; EA.setdefault(ea, dict(trades=0, wins=0, net=0.0, R=0.0, blocked=0))['blocked'] += nb
        while t < END:
            fees += FEE; FP.TR = []; FP.ATT = []; FP.TK = []
            ch = FP.phase(size, True, t, False, END); book('challenge')
            if ch['status'] != 'passed':
                ev.append(f"challenge {FP.pday(t)} -> {ch['status']}" + (f" {FP.pday(ch['t'])}" if ch.get('t') else ''))
                if ch['status'] != 'breach': break
                t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
            ev.append(f"challenge {FP.pday(t)} passed {FP.pday(ch['t'])}"); tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; FP.TR = []; FP.ATT = []; FP.TK = []
            fu = FP.phase(size, True, tf, True, END); book('funded')
            for tt, p in FP.PAYS: row(tt)['payout'] += p
            ev.append(f"funded {FP.pday(tf)} -> " + (f"LOST {FP.pday(fu['t'])}" if fu['status'] == 'breach' else 'alive at data end') + f", {len(FP.PAYS)} payouts ${sum(p for _, p in FP.PAYS):,.0f}"
                      + ' [' + ', '.join(f"{FP.pday(tt)} ${p:,.0f}" for tt, p in FP.PAYS) + ']')
            if fu['status'] != 'breach': break
            t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
        pays = sum(r['payout'] for r in M.values())
        out[f'{k}_{size}'] = dict(events=ev, challenges=fees // FEE, fees=fees, payouts=round(pays), net=round(pays - fees),
                                  months={m: {a: round(b, 1) if isinstance(b, float) else b for a, b in r.items()} for m, r in sorted(M.items())},
                                  eas={e: {a: round(b, 1) if isinstance(b, float) else b for a, b in r.items()} for e, r in sorted(EA.items(), key=lambda z: -z[1]['R'])})
        print(k, size, ev, 'net', round(pays - fees), flush=True)
(H / 'PATH2026C.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
