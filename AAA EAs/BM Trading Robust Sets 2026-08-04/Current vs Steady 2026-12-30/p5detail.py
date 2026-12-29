"""Owner 2026-12-30: P5 = P3 but only close lower-ranked trades with >= 0.5R open profit. Full details of P4 (was P3 (close lower-ranked WINNING trades to make room for a higher-ranked signal; PLAN_PRIORITY.md) vs P0 installed Steady.
starts: every weekday start 2022-01-03 -> 2025-12-15, side.py summary.  paths: one FTMO 1-Step $100k account from 2022-01-03 and from 2026-01-01, with every closed trade,
every priority close and every blocked / shrunk signal logged. -> P3_DETAIL.json"""
import importlib.util, json, statistics as st, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; SRC = H.parent / 'Profiles Swap NightFollow 2026-12-29'; BPS = H.parent / 'Best Profile Search 2026-12-25'; UTC = timezone.utc
s = importlib.util.spec_from_file_location('hs', SRC / 'hardstop.py'); HS = importlib.util.module_from_spec(s); s.loader.exec_module(HS)
s = importlib.util.spec_from_file_location('side', H / 'side.py'); SIDE = importlib.util.module_from_spec(s); s.loader.exec_module(SIDE)
ns = dict(json=json, st=st, defaultdict=defaultdict, datetime=datetime, UTC=UTC, SRC=SRC); t = (H / 'blocked2026.py').read_text(); exec(t[t.index('BP = ['):t.index('\ndef init')], ns); BP = ns['BP']
t = (H / 'prio.py').read_text(); pre = t[t.index('cand = json'):t.index("ROOM = ")]; exec(pre, ns)
exec(t[t.index("ROOM = "):t.index("V = {")], ns); PRI = ns['PRI']
PP = [(a, b.replace("(PMODE == 2 and live[q]['mark'] > 0))", "(PMODE == 2 and live[q]['mark'] > 0) or (PMODE == 3 and live[q]['lots'] * live[q]['mark'] >= 0.5 * live[q]['risk']))").replace("PC[0] += 1", "PC[0] += 1; PCL.append((t, _id, c['id'], net, p['risk'], bal))")) for a, b in ns['PP']]
CLP = [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;", "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); CL.append((t, x['id'], net, p['risk'])); bal += net;")]
cand = {c['id']: c for c in json.loads((SRC / 'INPUTS-STD_OLD_NAS.json').read_text())['candidates']}; RR = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']
V = {'P5 close lower-ranked winners > 0.5R': 3}; F = None
def init(v):
    global F
    s = importlib.util.spec_from_file_location('bps_sim', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM)
    SIM.S = SRC; SIM.PATCH = SIM.PATCH + HS.XP + PP + BP + CLP; F = SIM.setup('STD_OLD_NAS', 0, 0); FP = F.FP; FP.LIM73, FP.RES, FP.LATCH, FP.HARD = HS.V['B no 7/3']; FP.HC = [0]; FP.TRAIL = True
    FP.PRI = PRI; FP.PMODE = V[v]; FP.PC = [0]; FP.PCL = []; FP.BLK = []; FP.SHR = []; FP.CL = []; FP._b = lambda t, c, why, bal: None; HS.F = F
def one(d):
    F.FP.PCL.clear(); F.FP.CL.clear(); r = HS.one((d, 100000, 0)); return r
def path(start):
    FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']
    FP.BLK = []; FP.SHR = []; FP.PCL = []; FP.CL = []; FP._b = lambda t, c, why, bal: FP.BLK.append((t, c['id'], why, bal))
    END = FP.pts(date(2026, 12, 15)); t = FP.pts(start); ev = []; pays = []; fees = 0
    while t < END:
        fees += 463; ch = FP.phase(100000, True, t, False, END); ev.append(dict(kind='challenge', start=str(FP.pday(t)), end=str(FP.pday(ch['t'])) if ch['t'] else None, result=ch['status'], why=ch.get('kind')))
        if ch['status'] != 'passed':
            if ch['status'] != 'breach': break
            t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
        tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; fu = FP.phase(100000, True, tf, True, END)
        pays += [(str(FP.pday(x)), p) for x, p in FP.PAYS]
        ev.append(dict(kind='funded', start=str(FP.pday(tf)), end=str(FP.pday(fu['t'])) if fu['t'] else None, result=fu['status'], why=fu.get('kind'), payouts=len(FP.PAYS), paid=round(sum(p for _, p in FP.PAYS))))
        if fu['status'] != 'breach': break
        t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    yr = lambda tt: datetime.fromtimestamp(tt, UTC).year
    trades = [(tt, cid, net, rk) for tt, cid, net, rk in FP.CL] + [(tt, cid, net, rk) for tt, cid, _, net, rk, _ in FP.PCL]
    R = [net / rk for _, _, net, rk in trades if rk > 0]; W = [r for r in R if r > 0]; L = [r for r in R if r < 0]
    months = (date(2026, 12, 15) - start).days / 30.4375
    stats = dict(trades=len(R), per_month=round(len(R) / months, 1), per_day=round(len(R) / months / 21.74, 2), R=round(sum(R), 1), usd=round(sum(n for _, _, n, _ in trades)),
                 win=round(100 * len(W) / len(R), 1), PF=round(sum(W) / -sum(L), 2), avg_win=round(st.mean(W), 2), avg_loss=round(st.mean(L), 2))
    # priority closes: what the closed trade made at the forced close vs if held to its own exit; what the new trade made
    pc = defaultdict(lambda: dict(closed=0, R_at_close=0.0, R_if_held=0.0, usd_at_close=0.0, usd_if_held=0.0))
    pn = defaultdict(lambda: dict(entries=0, R=0.0)); pyear = defaultdict(lambda: dict(closes=0, given_up_usd=0.0))
    for tt, cid, nid, net, rk, bal in FP.PCL:
        c = cand[cid]; held = RR(c) * rk; d = pc[c['ea']]; d['closed'] += 1; d['R_at_close'] += net / rk; d['R_if_held'] += RR(c); d['usd_at_close'] += net; d['usd_if_held'] += held
        y = pyear[yr(tt)]; y['closes'] += 1; y['given_up_usd'] += held - net
        n = cand[nid]; pn[n['ea']]['entries'] += 1; pn[n['ea']]['R'] += RR(n)
    seen = set(); newcount = defaultdict(int)
    for tt, cid, nid, *_ in FP.PCL:
        if nid not in seen: seen.add(nid); newcount[cand[nid]['ea']] += 1
    per = defaultdict(lambda: dict(blocked=0, R=0.0, usd=0.0, wins=0, losses=0, shrunk=0, shrunk_R_lost=0.0)); by = defaultdict(lambda: dict(blocked=0, R=0.0, usd=0.0))
    for tt, cid, why, bal in FP.BLK:
        c = cand[cid]; r = RR(c); p = per[c['ea']]; p['blocked'] += 1; p['R'] += r; p['usd'] += r * 0.005 * bal; p['wins'] += r > 0; p['losses'] += r < 0
        b = by[yr(tt)]; b['blocked'] += 1; b['R'] += r; b['usd'] += r * 0.005 * bal
    for tt, cid, frac, bal in FP.SHR: c = cand[cid]; per[c['ea']]['shrunk'] += 1; per[c['ea']]['shrunk_R_lost'] += RR(c) * (1 - frac)
    py = defaultdict(float)
    for d, p in pays: py[d[:4]] += p
    rnd = lambda d: {k: (round(v, 1) if isinstance(v, float) else v) for k, v in d.items()}
    return dict(events=ev, challenges=fees // 463, fees=fees, paid=round(sum(p for _, p in pays)), net=round(sum(p for _, p in pays) - fees), payouts=len(pays),
                payout_mean=round(st.mean(p for _, p in pays)) if pays else 0, paid_per_year={k: round(v) for k, v in sorted(py.items())}, trade_stats=stats,
                prio=dict(closes=len(FP.PCL), new_trades_made_room=len(seen), closed_by_ea={k: rnd(v) for k, v in sorted(pc.items(), key=lambda kv: -kv[1]['closed'])},
                          new_entries_by_ea={k: dict(entries=newcount[k], R=round(v['R'] / max(1, v['entries']) * newcount[k], 1)) for k, v in pn.items()},
                          per_year={k: rnd(v) for k, v in sorted(pyear.items())}),
                blocked=dict(total=len(FP.BLK), R=round(sum(v['R'] for v in per.values()), 1), usd=round(sum(v['usd'] for v in per.values())), shrunk=len(FP.SHR),
                             per_ea={k: rnd(v) for k, v in sorted(per.items(), key=lambda kv: -kv[1]['blocked'])}, per_year={k: rnd(v) for k, v in sorted(by.items())}))
def paths(v):
    init(v); return {n: path(x) for n, x in (('from2022', date(2022, 1, 3)), ('from2026', date(2026, 1, 1)))}
if __name__ == '__main__':
    P = H / 'P5_DETAIL.json'; out = json.loads(P.read_text()) if P.exists() else {}
    with ProcessPoolExecutor(2) as ex: res = dict(zip(V, ex.map(paths, V)))
    out['paths'] = res; P.write_text(json.dumps(out, indent=1)); print('paths done', flush=True)
    for v in V:
        for n, r in res[v].items(): print(v, n, {k: r[k] for k in ('challenges', 'net', 'payouts', 'payout_mean', 'paid_per_year', 'trade_stats')}, 'closes', r['prio']['closes'], 'blocked', r['blocked']['total'], r['blocked']['R'], flush=True)
    first = date(2022, 1, 3); starts = [first + timedelta(days=i) for i in range((date(2025, 12, 15) - first).days) if (first + timedelta(days=i)).weekday() < 5]
    with ProcessPoolExecutor(8, initializer=init, initargs=('P5 close lower-ranked winners > 0.5R',)) as ex: res3 = list(ex.map(one, starts, chunksize=20))
    def summ(res):
        n = len(res); ps = [x for x in res if x['ch'] == 'passed']; pdays = [x['pass_days'] for x in ps]; f3 = [x for x in ps if x.get('full3y')]; fp = [x['pays'][0] for x in ps if x.get('pays')]
        tot3 = [sum(p for _, p in x['pays']) for x in f3]; pm = [sum(p for _, p in x['pays']) / (x['alive_days'] / 30.4375) for x in ps if x.get('alive_days', 0) >= 30]
        return dict(starts=n, pass_30=round(100 * sum(d <= 30 for d in pdays) / n, 1), pass_60=round(100 * sum(d <= 60 for d in pdays) / n, 1), pass_90=round(100 * sum(d <= 90 for d in pdays) / n, 1),
                    pass_total=round(100 * len(ps) / n, 1), failed=round(100 * sum(x['ch'] == 'breach' for x in res) / n, 1), days_mean=round(st.mean(pdays), 1), days_median=st.median(pdays),
                    first_payout_mean=round(st.mean(p for _, p in fp)), first_payout_median=round(st.median(p for _, p in fp)), first_payout_day_mean=round(st.mean(d for d, _ in fp), 1),
                    per_month_mean=round(st.mean(pm)), per_month_median=round(st.median(pm)), lost_12m_pct=round(100 * sum(x['fu_end'] == 'breach' and x['alive_days'] <= 365 for x in ps) / len(ps), 1),
                    lost_3y_pct=round(100 * sum(x['fu_end'] == 'breach' for x in f3) / max(1, len(f3)), 1), total_3y_mean=round(st.mean(tot3)) if tot3 else None,
                    total_3y_median=round(st.median(tot3)) if tot3 else None, total_3y_min=round(min(tot3)) if tot3 else None, total_3y_max=round(max(tot3)) if tot3 else None)
    out['starts_P5'] = {'all starts': summ(res3), '2024-25 starts': summ([x for x in res3 if x['start'] >= '2024']), '2022-23 starts': summ([x for x in res3 if x['start'] < '2024'])}
    P.write_text(json.dumps(out, indent=1)); print(json.dumps(out['starts_P5']), flush=True)
