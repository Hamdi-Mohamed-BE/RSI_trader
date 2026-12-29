"""Owner 2026-12-30 rule: pending orders (Gold / BTC breakout stops) do NOT count in the open-risk caps until they fill; a market signal has full priority, and the pending orders are
resized to the room left (minimum lot floor). Sim: PEND reservation = 0; a breakout fill is sized min(full 0.5%, room left at the fill) with the broker minimum lot as floor
(live resizes at each market entry, the sim at the fill: slightly optimistic). Steady as installed, 2022-25 starts + paths 2022 / 2026; with and without P5. -> PN.json"""
import importlib.util, json, random, statistics as st, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; SRC = H.parent / 'Profiles Swap NightFollow 2026-12-29'; BPS = H.parent / 'Best Profile Search 2026-12-25'; OOS = H.parent / 'FTMO Out Of Sample 2018-2019 2026-12-27'
UTC = timezone.utc; DAY = 86400
s = importlib.util.spec_from_file_location('hs', SRC / 'hardstop.py'); HS = importlib.util.module_from_spec(s); s.loader.exec_module(HS)
RR = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
cand22 = json.loads((SRC / 'INPUTS-STD_OLD_NAS.json').read_text())['candidates']; lim = datetime(2024, 1, 1, tzinfo=UTC).timestamp(); g = defaultdict(list)
for c in cand22:
    if c['op'] < lim: g[c['ea']].append(RR(c))
EAS = sorted(g)
RANK = {'dev mean R (P5)': {k: st.mean(v) for k, v in g.items()},
        'A1 dev profit factor': {k: sum(x for x in v if x > 0) / max(1e-9, -sum(x for x in v if x < 0)) for k, v in g.items()}}
for sd in (1, 2, 3):
    o = EAS[:]; random.Random(sd).shuffle(o); RANK[f'A{sd + 1} random ranking seed {sd}'] = {k: -i for i, k in enumerate(o)}
# 2017-2020 Steady as installed = Steady 13 + Nasdaq 5M lane (from the Current stream of the same study)
OST = H / 'INPUTS-O17_STDNAS_S8.json'
if not OST.exists():
    a = json.loads((OOS / 'INPUTS-O17_STD_S8.json').read_text()); b = json.loads((OOS / 'INPUTS-O17_CUR_S8.json').read_text())
    a['candidates'] = sorted(a['candidates'] + [c for c in b['candidates'] if c['ea'] == 'nasdaq-5m-candle-momentum'], key=lambda c: c['op']); a['_note'] = 'O17 Steady 13 + Nasdaq 5M, S8 (p5checks.py)'
    assert len({c['id'] for c in a['candidates']}) == len(a['candidates']); OST.write_text(json.dumps(a, separators=(',', ':')))
ROOM = "room = min(0.025 * bal - opn, (4 if (US2 and c['symbol'] == 'USTEC') else 3) * cap - sym, ((RES * C - (anchor - min(e, bal - opn))) if RES else 1e18))"
PNP = [("            if guard and c['ea'] not in GB:\n", "            if guard and c['ea'] in GB and PN:\n"
        "                e = eq(); cap = 0.005 * bal; opn = sum(p['risk'] for p in live.values()); sym = sum(p['risk'] for p in live.values() if p['sym'] == c['symbol'])\n"
        "                room = min(0.025 * bal - opn, (4 if (US2 and c['symbol'] == 'USTEC') else 3) * cap - sym, ((RES * C - (anchor - min(e, bal - opn))) if RES else 1e18))\n"
        "                mn, st = SPEC[c['symbol']]; l2 = round(math.floor(max(room, 0.0) / c['unit_risk'] / st + 1e-9) * st, 2)\n"
        "                if l2 < lot: lot = max(l2, mn); risk = lot * c['unit_risk']\n"
        "            if guard and c['ea'] not in GB:\n")]
PP = [("live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol'], ea=c['ea']);", "live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol'], ea=c['ea'], com=c['unit_commission']);"),
      (ROOM, ROOM + "\n"
       "                if PMODE >= 0 and risk > room + 1e-7:\n"
       "                    pr = PRI.get(c['ea'], -9)\n"
       "                    for _id in sorted([q for q in live if PRI.get(live[q]['ea'], -9) < pr and live[q]['lots'] * live[q]['mark'] >= THR * live[q]['risk']], key=lambda q: PRI.get(live[q]['ea'], -9)):\n"
       "                        p = live.pop(_id); net = p['lots'] * (p['mark'] + p.get('com', 0.0)); bal += net; losses += net < 0; n += 1; dk = pday(t); day_pnl[dk] = day_pnl.get(dk, 0.0) + net; PC[0] += 1\n"
       "                        e = eq(); cap = 0.005 * bal; opn = sum(q['risk'] for q in live.values()); sym = sum(q['risk'] for q in live.values() if q['sym'] == c['symbol']); pt, ps = PEND(t, c, live, bal); opn += pt; sym += ps\n"
       "                        " + ROOM + "\n"
       "                        if risk <= room + 1e-7: break")]
F = None
def init(job):
    global F
    stream, rank, oos, pn = job
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = H if oos else SRC; SIM.PATCH = SIM.PATCH + HS.XP + PP + PNP; F = SIM.setup(stream, 0, 0); FP = F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = HS.V['B no 7/3']; FP.HC = [0]; FP.TRAIL = True
    FP.PRI = RANK.get(rank, {}); FP.PMODE = -1 if rank is None else 0; FP.THR = 0.5; FP.PC = [0]; HS.F = F; FP.PN = pn
    if pn: FP.PEND = lambda *a: (0.0, 0.0)
    if oos: FP.SIM_START, FP.END = date(2016, 12, 31), date(2021, 1, 1)
def one(d): F.FP.PC[0] = 0; r = HS.one((d, 100000, 0)); r['pc'] = F.FP.PC[0]; return r
def path(start):
    FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PC[0] = 0
    END = FP.pts(FP.END); t = FP.pts(start); ev = []; pays = []; fees = 0; lost = failed = 0
    while t < END:
        fees += 463; ch = FP.phase(100000, True, t, False, END)
        if ch['status'] != 'passed':
            ev.append(f"challenge {FP.pday(t)} -> {ch['status']} {FP.pday(ch['t']) if ch['t'] else ''}")
            if ch['status'] != 'breach': break
            failed += 1; t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        ev.append(f"challenge {FP.pday(t)} -> passed {FP.pday(ch['t'])}")
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(100000, True, tf, True, END); pays += [(str(FP.pday(x)), p) for x, p in FP.PAYS]
        ev.append(f"funded {FP.pday(tf)} -> {fu['status']} {FP.pday(fu['t']) if fu['t'] else ''} ({len(FP.PAYS)} payouts ${sum(p for _, p in FP.PAYS):,.0f})")
        if fu['status'] != 'breach': break
        lost += 1; t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    py = defaultdict(float)
    for d, p in pays: py[d[:4]] += p
    return dict(challenges=fees // 463, failed=failed, funded_lost=lost, payouts=len(pays), paid=round(sum(p for _, p in pays)), net=round(sum(p for _, p in pays) - fees),
                paid_per_year={k: round(v) for k, v in sorted(py.items())}, prio_closes=FP.PC[0], events=ev)
def summ(res):
    n = len(res); ps = [x for x in res if x['ch'] == 'passed']; pdays = [x['pass_days'] for x in ps]; f3 = [x for x in ps if x.get('full3y')]; fp = [x['pays'][0] for x in ps if x.get('pays')]
    tot3 = [sum(p for _, p in x['pays']) for x in f3]; pm = [sum(p for _, p in x['pays']) / (x['alive_days'] / 30.4375) for x in ps if x.get('alive_days', 0) >= 30]
    obs12 = [x for x in ps if x['fu_end'] == 'breach' or x['alive_days'] >= 365]
    m = lambda v: round(st.mean(v)) if v else None
    return dict(starts=n, pass_30=round(100 * sum(d <= 30 for d in pdays) / n, 1), pass_60=round(100 * sum(d <= 60 for d in pdays) / n, 1), pass_90=round(100 * sum(d <= 90 for d in pdays) / n, 1),
                pass_total=round(100 * len(ps) / n, 1), failed=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1), still_running=round(100 * sum(x['ch'] == 'open' for x in res) / n, 1),
                days_mean=round(st.mean(pdays), 1) if pdays else None, days_median=st.median(pdays) if pdays else None, first_payout_mean=m([p for _, p in fp]),
                per_month_mean=m(pm), funded_lost_12m=round(100 * sum(x['fu_end'] == 'breach' and x['alive_days'] <= 365 for x in obs12) / max(1, len(obs12)), 1),
                funded_lost_any=round(100 * sum(x['fu_end'] == 'breach' for x in ps) / max(1, len(ps)), 1), total_3y_mean=m(tot3), total_3y_median=round(st.median(tot3)) if tot3 else None,
                prio_closes_per_start=round(st.mean(x['pc'] for x in res), 1))
def days(a, b): return [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
def run(job, starts, path_starts, split):
    with ProcessPoolExecutor(8, initializer=init, initargs=(job,)) as ex:
        res = list(ex.map(one, starts, chunksize=20)); pth = {str(p): ex.submit(path, p).result() for p in path_starts}
    o = {'all starts': summ(res)}
    if split: o[f'starts from {split}'] = summ([x for x in res if x['start'] >= split])
    o['paths'] = pth; return o
if __name__ == '__main__':
    P = H / 'PN.json'; out = json.loads(P.read_text()) if P.exists() else {}
    for lab, rank, pn in (('P0 installed', None, False), ('PN pending not counted + resized', None, True), ('P5 + PN', 'dev mean R (P5)', True)):
        if lab in out: continue
        out[lab] = run(('STD_OLD_NAS', rank, False, pn), days(date(2022, 1, 3), date(2025, 12, 15)), [date(2022, 1, 3), date(2026, 1, 1)], '2024')
        P.write_text(json.dumps(out, indent=1)); print(lab, json.dumps({k: v for k, v in out[lab].items() if k != 'paths'}), {k: {a: b for a, b in v.items() if a != 'events'} for k, v in out[lab]['paths'].items()}, flush=True)
