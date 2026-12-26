"""2026-12-24 owner: "re show me last year breakdown month by month side by side". Same single 2026 path as path2026.py (FTMO 1-Step $100k (2026-12-25 owner: same since 2020, payout every 30 d, restart a new account after a loss), challenge 2026-01-01, funded 3 days after
the pass, payout every 30 days), old installed guard (CUR) vs new rules (NEW_US2 = shrink-to-fit, no 3 s refusal, best day 4.9%, USTEC 2%). Adds per-month trades, blocked signals,
closed P&L and payouts. Blocked = signals reaching the guard check that were not opened (target-gate waits excluded). In-sample replay."""
import json, importlib.util
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('f3', H / 'full3y.py'); F3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F3); FP = F3.FP
src = F3.src
for a, b in [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
              "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'])); bal += net;"),
             ("            if guard:\n                e = eq(); cap = 0.005 * bal; opn", "            ATT.append(t)\n            if guard:\n                e = eq(); cap = 0.005 * bal; opn"),
             ("live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol']); ent += 1; last = t", "live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol']); ent += 1; last = t; TK.append(t)")]:
    assert src.count(a) == 1, a[:70]; src = src.replace(a, b)
exec(compile(src, 'phase', 'exec'), FP.__dict__)
FEE = 463; END = FP.pts(date(2026, 12, 15)); out = {}
for v in ('CUR', 'NEW_US2'):
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F3.VARS[v]; FP.TR = []; FP.ATT = []; FP.TK = []; M = {}
    def m(t): return FP.pday(t).strftime('%Y-%m')
    def row(k): return M.setdefault(k, dict(trades=0, wins=0, blocked=0, net=0.0, R=0.0, payout=0.0, fee=0, phase=''))
    t = FP.pts(date(2020, 1, 1)); events = []
    while t < END:
        row(m(t))['fee'] += FEE; ph0 = len(FP.TR)
        FP.TR = []; FP.ATT = []; FP.TK = []
        ch = FP.phase(100000, True, t, False, END)
        for tt, net, rk in FP.TR: r = row(m(tt)); r['trades'] += 1; r['wins'] += net > 0; r['net'] += net; r['R'] += net / rk if rk else 0; r['phase'] = r['phase'] or 'challenge'
        for tt in FP.ATT: row(m(tt))['blocked'] += 1
        for tt in FP.TK: row(m(tt))['blocked'] -= 1
        if ch['status'] != 'passed':
            events.append(f"challenge {FP.pday(t)} -> {ch['status']}")
            if ch['status'] != 'breach': break
            t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        events.append(f"challenge passed {FP.pday(ch['t'])}"); tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; FP.TR = []; FP.ATT = []; FP.TK = []
        fu = FP.phase(100000, True, tf, True, END)
        for tt, net, rk in FP.TR: r = row(m(tt)); r['trades'] += 1; r['wins'] += net > 0; r['net'] += net; r['R'] += net / rk if rk else 0; r['phase'] = 'funded' if r['phase'] in ('', 'funded') else 'chall+funded'
        for tt in FP.ATT: row(m(tt))['blocked'] += 1
        for tt in FP.TK: row(m(tt))['blocked'] -= 1
        for tt, p in FP.PAYS: row(m(tt))['payout'] += p
        events.append(f"funded {FP.pday(tf)} -> " + (f"LOST {FP.pday(fu['t'])}" if fu['status'] == 'breach' else 'alive at data end'))
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    out[v] = dict(events=events, months={k: {a: (round(b, 2) if isinstance(b, float) else b) for a, b in r.items()} for k, r in sorted(M.items())})
(H / 'MONTH2020_100K.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for v in out:
    print(v, out[v]['events'])
    for k, r in out[v]['months'].items(): print(' ', k, r)
