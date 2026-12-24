"""2026-12-21 owner: "show a 100k account run since 2024 start broken down month by month with guard and no guard, when it gets funded, each month end payout,
when it breaks say; run it for current profile vs current with relative strength" (run in parallel).
One FTMO 1-Step $100k path starting 2024-01-01 (first Prague midnight): challenge -> funded (fresh $100k, HANDOVER_DAYS after the pass) -> rewards.
Replay logic = Best 1-Step Last Week 2026-12-20/fullpath.py (rules, guard as installed, no guard = 0.5% of balance rounded UP), with:
  - payouts every 30 days (owner rule 2026-12-21): first request >= 30 days after the first funded trade, then >= 30 days after the previous reward; at a Prague
    midnight, flat, profit > 0, best day <= 50% of the cycle profit; reward = 90% of the profit; balance back to $100k and the trailing limit reset (frozen engine rule).
  - ONE ACCOUNT: the run stops at the first breach (challenge or funded). RESTART: after a breach a new challenge starts at the next event (fees not counted here).
Streams: CUR = BEST1STEP-20261221-DONCHIAN-12EA (S_3WG), CURRS = CUR + Relative Strength (Best 1-Step Add RS Donchian 2026-12-21). 1R = $500 (0.5% of $100k).
In-sample replay of the native ledgers; not a forecast. Not modelled: news guard, fees, slippage beyond the backtest, margin.
python path.py [YYYY-MM-DD start, default 2024-01-01] [ch=<challenge risk %, default 0.5; funded stays 0.5%>] -> PATH.json / PATH-<year>.json + printed month tables"""
import bisect, json, math, sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; B = H.parent; PR = ZoneInfo('Europe/Prague')
SRC = {'CUR': B / 'Best 1-Step Add RS Donchian 2026-12-21/INPUTS-CUR.json', 'CURRS': B / 'Best 1-Step Add RS Donchian 2026-12-21/INPUTS-CURRS.json'}
START = date.fromisoformat(next((a for a in sys.argv[1:] if a[:2] == '20'), '2024-01-01')); END = date(2026, 12, 15); CH_RISK = float(next((a[3:] for a in sys.argv[1:] if a.startswith('ch=')), '0.5')) / 100; HANDOVER_DAYS = 3; CYCLE = 30; C = 100000.0; R1 = 500.0
SPEC = {'USTEC': (0.05, 0.01), 'USDJPY': (0.01, 0.01), 'XAUUSD': (0.01, 0.01)}
pts = lambda d: datetime(d.year, d.month, d.day, tzinfo=PR).timestamp()  # noqa: E731
pday = lambda e: datetime.fromtimestamp(e, PR).date()  # noqa: E731


def events(name):
    c = json.loads(SRC[name].read_text())['candidates']; ev = []; t0 = pts(START) - 40 * 86400
    for x in c:
        if (x['cl'] or 1e12) < t0: continue
        ev.append((x['op'], 2, 'o', x)); ev.append((x['cl'] or pts(END), 0, 'c', x))
        for mt, mv in x.get('marks', []): ev.append((mt, 1, 'm', (x['id'], mv)))
    d = START - timedelta(days=40)
    while d <= END: ev.append((pts(d), -1, 'n', None)); d += timedelta(days=1)
    ev.sort(key=lambda e: (e[0], e[1])); return ev


def lots_for(bal, c, guard, r=0.005):
    mn, st = SPEC[c['symbol']]; cap = bal * r; raw = cap / c['unit_risk']
    if not guard: return round(max(math.ceil(raw / st - 1e-9) * st, mn), 2)
    lot = math.floor(raw / st + 1e-9) * st
    if lot >= mn - 1e-9: return round(lot, 2)
    return mn if mn * c['unit_risk'] <= 1.5 * cap + 1e-9 else 0.0


def run(args):
    name, guard, restart = args; peak = C; attempts = 1; EV = events(name); T = [e[0] for e in EV]
    month = defaultdict(lambda: dict(trades=0, net=0.0, wins=0, payouts=[], events=[], phase=set(), end_balance=None, low_equity=None))
    log = []; status = 'challenge'; t_start = pts(START); i = bisect.bisect_left(T, t_start)
    bal = hwm = anchor = C; live = {}; latch = False; ent = losses = 0; last = -1e9; day_pnl = {}; first_trade = None; next_ok = None; paid_total = 0.0; npay = 0
    funded_from = None
    def mk(t): return pday(t).strftime('%Y-%m')
    def eq(): return bal + sum(p['lots'] * p['mark'] for p in live.values())
    def best_ok(): prof = bal - C; return prof > 0 and max(day_pnl.values(), default=0) <= 0.5 * prof + 1e-9
    def reset_account():
        nonlocal bal, hwm, anchor, live, latch, ent, losses, day_pnl
        bal = hwm = anchor = C; live = {}; latch = False; ent = losses = 0; day_pnl = {}
    while i < len(EV) and EV[i][0] < pts(END):
        t, _, k, x = EV[i]; i += 1
        if status == 'handover':
            if t >= funded_from:
                status = 'funded'; reset_account(); month[mk(t)]['events'].append(f'{pday(t)} funded account starts ($100k)'); log.append(('funded_start', str(pday(t))))
            else: continue
        m = month[mk(t)]; m['phase'].add(status)
        if k == 'n':
            hwm = max(hwm, bal); peak = max(peak, hwm) if status == 'challenge' else peak; anchor = bal; latch = False; ent = losses = 0; m['end_balance'] = round(bal, 2)
            if status == 'funded' and next_ok and t >= next_ok and not live and best_ok():
                pay = round(0.9 * (bal - C), 2); paid_total += pay; npay += 1
                m['payouts'].append(dict(day=str(pday(t)), profit=round(bal - C, 2), payout=pay)); m['events'].append(f'{pday(t)} reward #{npay}: ${pay:,.0f}')
                log.append(('payout', str(pday(t)), pay)); reset_account(); next_ok = t + CYCLE * 86400; m['end_balance'] = round(bal, 2)
            continue
        if k == 'm':
            if x[0] in live: live[x[0]]['mark'] = x[1]
        elif k == 'c':
            p = live.pop(x['id'], None)
            if not p: continue
            net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net; losses += net < 0
            m['trades'] += 1; m['net'] += net; m['wins'] += net > 0
            dk = pday(t); day_pnl[dk] = day_pnl.get(dk, 0.0) + net
            if status == 'challenge' and not live and bal >= 1.1 * C - 1e-9 and best_ok():
                m['events'].append(f'{pday(t)} CHALLENGE PASSED (balance ${bal:,.0f}, day {(pday(t) - START).days + 1})'); log.append(('passed', str(pday(t))))
                status = 'handover'; funded_from = pts(pday(t) + timedelta(days=HANDOVER_DAYS)); live = {}; continue
        else:
            c = x
            if c['op'] < t_start: continue
            rr = CH_RISK if status == 'challenge' else 0.005; lot = lots_for(bal, c, guard, rr); risk = lot * c['unit_risk']
            if lot <= 0: continue
            if status == 'challenge' and bal >= 1.1 * C - 1e-9 and best_ok(): continue
            if guard:
                e = eq(); cap = rr * bal
                if (latch or ent >= 7 or losses >= 3 or e - anchor >= 0.045 * C - 1e-8
                        or sum(p['risk'] for p in live.values()) + risk > 0.025 * bal + 1e-7
                        or sum(p['risk'] for p in live.values() if p['sym'] == c['symbol']) + risk > 3 * cap + 1e-7
                        or anchor - (min(e, bal - sum(p['risk'] for p in live.values())) - risk) > 0.025 * C + 1e-8 or t < last + 3): continue
            live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol']); ent += 1; last = t
            if status == 'funded' and first_trade is None: first_trade = t; next_ok = pts(pday(t) + timedelta(days=CYCLE))
        e = eq(); m['low_equity'] = round(e, 2) if m['low_equity'] is None else round(min(m['low_equity'], e), 2)
        if guard and e <= anchor - 0.025 * C + 1e-8: latch = True
        if e <= anchor - 0.03 * C + 1e-8 or e <= min(hwm - 0.10 * C, C) + 1e-8:
            kind = 'daily loss (3%)' if e <= anchor - 0.03 * C + 1e-8 else 'max loss (10% trailing)'
            m['events'].append(f'{pday(t)} ACCOUNT BROKEN in {status}: {kind}, equity ${e:,.0f}'); log.append(('breach', status, str(pday(t)), kind, round(hwm, 2)))
            if not restart: status = 'broken'; break
            attempts += 1; status = 'challenge'; reset_account(); first_trade = next_ok = None; m['events'].append(f'{pday(t)} new challenge #{attempts} bought'); continue
    out = dict(name=name, guard=guard, restart=restart, challenges=attempts, status=status, paid_total=round(paid_total, 2), payouts=npay, log=log, months={})
    for k_ in sorted(month):
        v = month[k_]; out['months'][k_] = dict(phase='/'.join(sorted(v['phase'])), trades=v['trades'], r=round(v['net'] / R1, 1), net=round(v['net'], 2),
                                                win=round(100 * v['wins'] / v['trades'], 1) if v['trades'] else None, end_balance=v['end_balance'], low_equity=v['low_equity'],
                                                payouts=v['payouts'], events=v['events'])
    return out


if __name__ == '__main__':
    jobs = [(n, g, rs) for rs in (False, True) for n in ('CUR', 'CURRS') for g in (True, False)]
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(run, jobs))
    (H / (('PATH.json' if START == date(2024, 1, 1) else f'PATH-{START.year}.json') if CH_RISK == 0.005 else f'PATH-{START.isoformat()}-ch{CH_RISK * 100:g}.json')).write_text(json.dumps(res, indent=1), encoding='utf-8')
    for r in res:
        print(f"\n== {r['name']} {'GUARD' if r['guard'] else 'NO GUARD'} {'RESTART' if r['restart'] else 'ONE ACCOUNT'}: status {r['status']}, challenges {r['challenges']}, payouts {r['payouts']}, paid ${r['paid_total']:,.0f}", r['log'][:3])
        for k, v in r['months'].items(): print(k, v['phase'], v['trades'], v['r'], v['win'], v['end_balance'], v['low_equity'], [p['payout'] for p in v['payouts']], v['events'])
