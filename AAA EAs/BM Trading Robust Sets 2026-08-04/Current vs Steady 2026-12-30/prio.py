"""PLAN_PRIORITY.md. uv run --with numpy python "<this>" -> PRIO.json"""
import importlib.util, json, statistics as st
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; SRC = H.parent / 'Profiles Swap NightFollow 2026-12-29'; BPS = H.parent / 'Best Profile Search 2026-12-25'; UTC = timezone.utc; DAY = 86400
s = importlib.util.spec_from_file_location('hs', SRC / 'hardstop.py'); HS = importlib.util.module_from_spec(s); s.loader.exec_module(HS)
cand = json.loads((SRC / 'INPUTS-STD_OLD_NAS.json').read_text())['candidates']; RR = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
lim = datetime(2024, 1, 1, tzinfo=UTC).timestamp(); g = defaultdict(list)
for c in cand:
    if c['op'] < lim: g[c['ea']].append(RR(c))
PRI = {k: st.mean(v) for k, v in g.items()}
ROOM = "room = min(0.025 * bal - opn, (4 if (US2 and c['symbol'] == 'USTEC') else 3) * cap - sym, ((RES * C - (anchor - min(e, bal - opn))) if RES else 1e18))"
PP = [("live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol'], ea=c['ea']);", "live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol'], ea=c['ea'], com=c['unit_commission']);"),
      (ROOM, ROOM + "\n"
       "                if PMODE >= 0 and risk > room + 1e-7:\n"
       "                    pr = PRI.get(c['ea'], -9)\n"
       "                    for _id in sorted([q for q in live if PRI.get(live[q]['ea'], -9) < pr and (PMODE == 0 or (PMODE == 1 and live[q]['mark'] <= 0) or (PMODE == 2 and live[q]['mark'] > 0))], key=lambda q: PRI.get(live[q]['ea'], -9)):\n"
       "                        p = live.pop(_id); net = p['lots'] * (p['mark'] + p.get('com', 0.0)); bal += net; losses += net < 0; n += 1; dk = pday(t); day_pnl[dk] = day_pnl.get(dk, 0.0) + net; PC[0] += 1\n"
       "                        e = eq(); cap = 0.005 * bal; opn = sum(q['risk'] for q in live.values()); sym = sum(q['risk'] for q in live.values() if q['sym'] == c['symbol']); pt, ps = PEND(t, c, live, bal); opn += pt; sym += ps\n"
       "                        " + ROOM + "\n"
       "                        if risk <= room + 1e-7: break")]
V = {'P0 installed': -1, 'P1 close any lower-ranked': 0, 'P2 close lower-ranked losers': 1, 'P3 close lower-ranked winners': 2}
F = None
def init(v):
    global F
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = SRC; SIM.PATCH = SIM.PATCH + HS.XP + PP; F = SIM.setup('STD_OLD_NAS', 0, 0); FP = F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = HS.V['B no 7/3']; FP.HC = [0]; FP.TRAIL = True
    FP.PRI = PRI; FP.PMODE = V[v]; FP.PC = [0]; HS.F = F
def one(d):
    r = HS.one((d, 100000, 0)); r['prio_closes'] = F.FP.PC[0]; F.FP.PC[0] = 0; return r
def paths(_):
    o = {}
    for n, x in (('from2022', date(2022, 1, 3)), ('from2026', date(2026, 1, 1))): F.FP.PC[0] = 0; o[n] = dict(HS.path(x), prio_closes=F.FP.PC[0])
    return o
def summ(res):
    n = len(res); ps = [x for x in res if x['ch'] == 'passed']; pdays = [x['pass_days'] for x in ps]; f3 = [x for x in ps if x.get('full3y')]
    fp = [x['pays'][0][1] for x in ps if x.get('pays')]; tot = [sum(p for _, p in x['pays']) for x in f3]
    pm = [sum(p for _, p in x['pays']) / (x['alive_days'] / 30.4375) for x in ps if x.get('alive_days', 0) >= 30]
    return dict(starts=n, pass_60=round(100 * sum(d <= 60 for d in pdays) / n, 1), pass_total=round(100 * len(ps) / n, 1), failed=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1),
                days_mean=round(st.mean(pdays), 1) if pdays else None, first_payout_mean=round(st.mean(fp)) if fp else None, per_month_mean=round(st.mean(pm)) if pm else None,
                funded_lost_12m=round(100 * sum(x['fu_end'] == 'breach' and x['alive_days'] <= 365 for x in ps) / max(1, len(ps)), 1),
                funded_lost_3y=round(100 * sum(x['fu_end'] == 'breach' for x in f3) / max(1, len(f3)), 1), total_3y_mean=round(st.mean(tot)) if tot else None, total_3y_median=round(st.median(tot)) if tot else None,
                prio_closes_per_start=round(st.mean(x.get('prio_closes', 0) for x in res), 1))
if __name__ == '__main__':
    print('ranking (dev mean R per trade):', {k: round(v, 3) for k, v in sorted(PRI.items(), key=lambda kv: -kv[1])}, flush=True)
    first = date(2022, 1, 3); starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    P = H / 'PRIO.json'; out = json.loads(P.read_text()) if P.exists() else {'ranking': PRI}
    for v in V:
        if v in out: continue
        with ProcessPoolExecutor(8, initializer=init, initargs=(v,)) as ex:
            res = list(ex.map(one, starts, chunksize=20)); pth = ex.submit(paths, 0).result()
        out[v] = {'all starts': summ(res), '2024-25 starts': summ([x for x in res if x['start'] >= '2024']), 'paths': pth}
        P.write_text(json.dumps(out, indent=1)); print(v, json.dumps(out[v]), flush=True)
