"""Owner 2026-12-25: win rate / PF / trades / blocked side by side. Same path rules as path2020.py (start date argv[1]); records every guard attempt and every opened entry
(blocked = attempts that reached the guard and were not opened, as in BTC Pair Recheck/path2026c.py), per-trade R and $ in both phases. -> PATHSTATS-<start>.json"""
import json, sys
from datetime import date, timedelta
from pathlib import Path
from collections import defaultdict
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import sim as RC
RC.PATCH = RC.PATCH + [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
                        "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'], p['ea'])); bal += net;"),
                       ("            if guard and c['ea'] not in GB:\n", "            ATT.append((t, c['ea']))\n            if guard and c['ea'] not in GB:\n")]
RC.PATCH = [(a, b.replace("GBNOTE(t, c)", "GBNOTE(t, c); TK.append((t, c['ea']))")) for a, b in RC.PATCH]
y0 = int(sys.argv[1]); out = {}
def st(tr):
    n = len(tr); w = [x for x in tr if x[1] > 0]; gw = sum(x[1] for x in w); gl = -sum(x[1] for x in tr if x[1] <= 0); R = sum(x[1] / x[2] for x in tr if x[2])
    return dict(trades=n, wins=len(w), win=round(100 * len(w) / n, 1) if n else 0, pf=round(gw / gl, 2) if gl else None, R=round(R, 1), net=round(sum(x[1] for x in tr)),
                avg_win=round(gw / len(w)) if w else 0, avg_loss=round(gl / (n - len(w))) if n > len(w) else 0)
for k in (sys.argv[2].split(',') if len(sys.argv) > 2 else ('CUR', 'P3_PICK')):
    F = RC.setup(k, 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; END = FP.pts(date(2026, 12, 15))
    for size in (100000, 25000):
        t = FP.pts(date(y0, 1, 1)); TRall = {'challenge': [], 'funded': []}; att = defaultdict(int); tk = defaultdict(int); blk_ea = defaultdict(int)
        while t < END:
            FP.TR = []; FP.ATT = []; FP.TK = []
            ch = FP.phase(size, True, t, False, END); TRall['challenge'] += FP.TR; A = list(FP.ATT); T = list(FP.TK)
            if ch['status'] == 'passed':
                tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; FP.TR = []; FP.ATT = []; FP.TK = []
                fu = FP.phase(size, True, tf, True, END); TRall['funded'] += FP.TR; A += FP.ATT; T += FP.TK
            c = defaultdict(int)
            for x in A: c[x] += 1
            for x in T:
                if c[x]: c[x] -= 1
            for (tt, ea), nb in c.items(): blk_ea[ea] += nb
            if ch['status'] != 'passed':
                if ch['status'] != 'breach': break
                t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
            if fu['status'] != 'breach': break
            t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
        allt = TRall['challenge'] + TRall['funded']
        per_ea = {}
        for ea in sorted({x[3] for x in allt} | set(blk_ea)):
            s = st([x for x in allt if x[3] == ea]); s['blocked'] = blk_ea.get(ea, 0); per_ea[ea] = s
        days = (END - FP.pts(date(y0, 1, 1))) / 86400; months = days / 30.44
        out[f'{k}_{size}'] = dict(all=dict(st(allt), blocked=sum(blk_ea.values()), per_month=round(len(allt) / months, 1), per_day=round(len(allt) / (days * 5 / 7), 2)),
                                  challenge=st(TRall['challenge']), funded=st(TRall['funded']), eas=per_ea)
        print(k, size, out[f'{k}_{size}']['all'], flush=True)
(H / f'PATHSTATS-{y0}{'-' + sys.argv[2] if len(sys.argv) > 2 else ''}.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
