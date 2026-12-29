"""Owner 2026-12-27: data pack for a Clipper video about the CURRENT profile (Current 12 = Best 1-Step) on FTMO, FTMO prices only.
Stream NAT_FT_CUR (native FTMO-price runs of the installed EX5 + inputs, weekend flat). Engine = Best Profile Search sim.py (guard NEW_US2 as installed, Gold Breakout pending
reservation), FTMO 1-Step $100k, 0.5% both phases, fee $463, payout every 30 days at 90%, new challenge the day after any loss. Paths: 2026-01-01 and 2022-01-03, guard ON vs OFF.
Best / worst 2026 days of the guarded account: every raw signal that day with status (taken / shrunk / blocked), + FTMO M1 bars (UTC) of the symbols that day.
-> video/VIDEO_DATA.json, video/bars_<date>_<symbol>.csv"""
import importlib.util, json, os, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; V = H / 'video'; V.mkdir(exist_ok=True); BPS = H.parent / 'Best Profile Search 2026-12-25'
s = importlib.util.spec_from_file_location('simv', BPS / 'sim.py'); SIM = importlib.util.module_from_spec(s); s.loader.exec_module(SIM); SIM.S = H
SIM.PATCH = SIM.PATCH + [
    ("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
     "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net; TR.append(dict(t=t, net=net, risk=p['risk'], lots=p['lots'], ea=p['ea'], id=x['id'], bal=bal, phase=PHASE));"),
    ("ent += 1; last = t; GBNOTE(t, c)", "ent += 1; last = t; GBNOTE(t, c); ENT.append(dict(t=t, id=c['id'], lots=lot, risk=risk, bal=bal, phase=PHASE))")]
F = SIM.setup('NAT_FT_CUR', 0, 0); FP = F.FP; FP.load(); FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; END = FP.pts(date(2026, 12, 15))
CAND = {c['id']: c for c in json.loads((H / 'INPUTS-NAT_FT_CUR.json').read_text())['candidates']}
SIZE, FEE, DAY = 100000, 463, 86400
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%d %H:%M')


def path(start, guard):
    FP.TR, FP.ENT = [], []; ev = []; pays = []; t = FP.pts(start); n = 0; fees = 0
    while t < END:
        n += 1; fees += FEE; FP.PHASE = f'challenge {n}'; ch = FP.phase(SIZE, guard, t, False, END)
        if ch['status'] != 'passed':
            d = FP.pday(ch['t']) if ch.get('t') else None; ev.append(dict(event=f'challenge {n} FAILED' if ch['status'] == 'breach' else f'challenge {n} still running', date=str(d) if d else None, start=str(FP.pday(t)), why=ch.get('kind')))
            if ch['status'] != 'breach': break
            t = FP.pts(d + timedelta(days=1)); continue
        pd_ = FP.pday(ch['t']); ev.append(dict(event=f'challenge {n} PASSED', date=str(pd_), start=str(FP.pday(t)), days=(pd_ - FP.pday(t)).days + 1))
        tf = FP.pts(pd_ + timedelta(days=3)); FP.PAYS = []; FP.PHASE = f'funded {n}'; fu = FP.phase(SIZE, guard, tf, True, END)
        for tt, p in FP.PAYS: pays.append(dict(account=n, date=str(FP.pday(tt)), payout=round(p))); ev.append(dict(event=f'payout ${round(p):,}', date=str(FP.pday(tt))))
        ev.append(dict(event=f'funded {n} started', date=str(FP.pday(tf))))
        if fu['status'] != 'breach': ev.append(dict(event=f'funded {n} alive at data end', date='2026-12-15')); break
        ev.append(dict(event=f'funded {n} LOST', date=str(FP.pday(fu['t'])), why=fu.get('kind'))); t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
    ev.sort(key=lambda e: (e['date'] or '9', 'started' in e['event']))
    tr = FP.TR; r = [x['net'] / x['risk'] for x in tr if x['risk']]; w = [x['net'] for x in tr if x['net'] > 0]; l = [x['net'] for x in tr if x['net'] < 0]
    daily = defaultdict(float); bal_daily = {}
    for x in tr: dk = datetime.fromtimestamp(x['t'], timezone.utc).date().isoformat(); daily[(dk, x['phase'])] += x['net']; bal_daily[dk] = (round(x['bal'], 2), x['phase'])
    paid = sum(p['payout'] for p in pays)
    return dict(challenges_bought=n, fees=fees, payouts=pays, paid=paid, net=paid - fees, events=ev, trades=len(tr), win_pct=round(100 * len(w) / len(tr), 1) if tr else None,
                PF=round(sum(w) / -sum(l), 2) if l else None, R=round(sum(r), 1), daily_pnl=[dict(date=a, phase=b, pnl=round(v, 2)) for (a, b), v in sorted(daily.items())],
                end_of_day_balance=[dict(date=a, balance=b, phase=p) for a, (b, p) in sorted(bal_daily.items())]), tr, list(FP.ENT)


OUT = dict(_note=__doc__)
for st in (date(2026, 1, 1), date(2022, 1, 3)):
    for g in (True, False):
        res, tr, ent = path(st, g); OUT[f"path {st.year} guard {'ON' if g else 'OFF'}"] = res
        print(st, g, {k: res[k] for k in ('challenges_bought', 'paid', 'net', 'trades', 'win_pct', 'PF', 'R')}, len(res['payouts']), flush=True)
        if st.year == 2026 and g: TR26, ENT26 = tr, ent
        if st.year == 2026 and not g: TR26NG = tr

# best / worst day of the guarded 2026 account (by closed P&L), each with every raw signal opened that UTC day
day = defaultdict(float)
for x in TR26: day[datetime.fromtimestamp(x['t'], timezone.utc).date()] += x['net']
picks = {'best day': max(day, key=day.get), 'worst day': min(day, key=day.get)}
taken = {e['id']: e for e in ENT26}; taken_ng = {x['id']: x for x in TR26NG}; closed = {x['id']: x for x in TR26}
DT = [('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')]
FN = {'USTEC': 'US100', 'XAUUSD': 'XAUUSD', 'USDJPY': 'USDJPY'}; F2 = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO2'
for name, d in picks.items():
    lo = datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp(); hi = lo + DAY
    sig = []
    for c in sorted(CAND.values(), key=lambda c: c['op']):
        if not (lo <= c['op'] < hi or (c['cl'] and lo <= c['cl'] < hi)): continue
        R = (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']; e = taken.get(c['id'])
        stt = 'blocked by guard' if not e else ('taken SMALLER (shrink to fit)' if e['risk'] < 0.9 * 0.005 * e['bal'] else 'taken')
        sig.append(dict(ea=c['ea'], symbol=c['symbol'], side=c['side'], open_utc=iso(c['op']), close_utc=iso(c['cl']) if c['cl'] else None, entry=c['open_price'], stop=c['sl'],
                        target=c['tp'] or None, exit=round(c['close_price'], 3), R=round(R, 2), guard_status=stt, risk_usd=round(e['risk']) if e else 0,
                        pnl_usd=round(closed[c['id']]['net']) if c['id'] in closed else 0, no_guard_pnl_usd=round(taken_ng[c['id']]['net']) if c['id'] in taken_ng else None))
    OUT[name] = dict(date=str(d), account_pnl_usd=round(day[d]), phase=next((x['phase'] for x in TR26 if datetime.fromtimestamp(x['t'], timezone.utc).date() == d), None), signals=sig)
    for sym in sorted({x['symbol'] for x in sig}):
        a = np.fromfile(F2 / f'{FN[sym]}_m1.bin', dtype=DT); a = a[(a['t'] >= lo) & (a['t'] < hi)]
        b5 = defaultdict(list)
        for r in a: b5[int(r['t'] // 300 * 300)].append(r)
        with open(V / f'bars_{d}_{sym}.csv', 'w') as f:
            f.write('time_utc,open,high,low,close\n')
            for k in sorted(b5): rs = b5[k]; f.write(f"{iso(k)},{rs[0]['o']},{max(x['h'] for x in rs)},{min(x['l'] for x in rs)},{rs[-1]['c']}\n")
    print(name, d, round(day[d]), len(sig), flush=True)
(V / 'VIDEO_DATA.json').write_text(json.dumps(OUT, indent=1, default=str), encoding='utf-8'); print('saved')
