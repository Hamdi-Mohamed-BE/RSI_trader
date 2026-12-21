"""Owner 2026-12-20: "simulate the profile results for last full week on 10k and 100k ftmo account with and without guard, break the results day by day,
mention trades still open overnight or over the weekend". Week = Mon 2026-12-14 00:00 Prague -> Sat 2026-12-19 (FTMO day = Prague midnight).
Trades = INPUTS-WEEK.json (native runs of the installed no-guard package, Exness Model 4, Nasdaq DI ON, weekend / holiday flat applied, 5-minute marks).
A fresh account starts Monday (nothing carried in). Lots: no guard = 0.5% of balance rounded UP to the lot step, broker minimum if below (no-guard package);
guard = floor(0.5% of balance / stop risk per lot), broker minimum allowed if it risks <= 1.5x (Ready for FTMO -MinLot 1.5), else skipped.
Guard rules = frozen f1_profile.Profile.limits with the INSTALLED patch (Best 1-Step 13 Since 2019/sims.py): day latch at -2.5% equity from the midnight balance,
7 entries / 3 losing trades a day, best-day cap +4.5%, open stop risk <= 2.5% of balance, same symbol <= 3 x the per-entry cap, projected loss reserve 2.5%
(exact stop losses, CalyxFTMOGuard.mqh line 345), 3 s between entries; floor stop OFF (Ready for FTMO). Margin proxy not modelled. FTMO checks on equity at every mark:
3% daily from the midnight balance, 10% below the highest end-of-day balance. Specs = the engine's (US100 min 0.05, gold / USDJPY 0.01).
python week.py -> WEEK.json + printed tables."""
import json, math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; PR = ZoneInfo('Europe/Prague'); NY = ZoneInfo('America/New_York')
SPEC = {'USTEC': dict(minimum=0.05, step=0.01), 'USDJPY': dict(minimum=0.01, step=0.01), 'XAUUSD': dict(minimum=0.01, step=0.01)}
NICE = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M', 'viewer-ndq-nx': 'Nasdaq Efficiency Breakout', 'twin-mom': 'Morning Momentum', 'overnight-bias-orb': 'Overnight Bias ORB',
        'us100-selective-orb-v3': 'US100 Selective ORB V3', 'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed', 'usdjpy-london-open-momentum': 'USDJPY London',
        'usdjpy-gotobi': 'USDJPY Gotobi', 'gold-breakout-ql-a': 'Gold Breakout QL', 'ema3': 'EMA3', 'xau-rsi-vwap': 'XAU RSI VWAP', '3-way-gold#930930101': '3 Way Gold (breakout)'}
import sys
START = sys.argv[1] if len(sys.argv) > 1 and __name__ == '__main__' else '2026-12-14'   # 2026-12-20 owner: 'do the same since 24-11-2026' -> python week.py 2026-11-24
A = datetime(*map(int, START.split('-')), tzinfo=PR).timestamp(); Z = datetime(2026, 12, 19, tzinfo=PR).timestamp()
pday = lambda e: datetime.fromtimestamp(e, PR).date()


def lots_for(bal, c, guard, r=0.005):
    sp = SPEC[c['symbol']]; cap = bal * r; raw = cap / c['unit_risk']
    if not guard:
        lot = math.ceil(raw / sp['step'] - 1e-9) * sp['step']; return round(max(lot, sp['minimum']), 2), None
    lot = math.floor(raw / sp['step'] + 1e-9) * sp['step']
    if lot >= sp['minimum'] - 1e-9: return round(lot, 2), None
    if sp['minimum'] * c['unit_risk'] <= 1.5 * cap + 1e-9: return sp['minimum'], None
    return 0.0, 'minimum_lot_over_1.5x'


def run(C, guard):
    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]
    ev = []
    for c in cands:
        ev.append((c['op'], 2, 'open', c)); ev.append((c['cl'] if c['cl'] else Z, 0, 'close', c))
        for mt, mv in c.get('marks', []): ev.append((mt, 1, 'mark', (c, mv)))
    d = pday(A)
    while d <= pday(Z - 1): ev.append((datetime(d.year, d.month, d.day, tzinfo=PR).timestamp(), -1, 'midnight', None)); d += timedelta(days=1)
    ev.sort(key=lambda x: (x[0], x[1]))
    bal = float(C); hwm = float(C); anchor = float(C); live = {}; trades = []; rej = []; failed = None; latch = False; ent = 0; losses = 0; last = -1e9; mineq = (float(C), A)
    k = C / 10000; daylow = {}; dayend = {}

    def eq(): return bal + sum(p['lots'] * p['mark'] for p in live.values())
    for t, _, kind, x in ev:
        if failed: break
        if kind == 'midnight':
            hwm = max(hwm, bal); anchor = bal; latch = False; ent = 0; losses = 0; continue
        if kind == 'mark':
            c, mv = x
            if c['id'] in live: live[c['id']]['mark'] = mv
        elif kind == 'close':
            p = live.pop(x['id'], None)
            if not p: continue
            net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net; losses += net < 0
            trades.append(dict(ea=x['ea'], symbol=x['symbol'], side=x['side'], op=x['op'], cl=x['cl'], lots=p['lots'], risk=round(p['risk'], 2), net=round(net, 2),
                               R=round(net / p['risk'], 2), flat_cut=bool(x.get('weekend_flat_cut')), open_at_end=bool(x.get('end_censored'))))
        else:
            c = x; lot, why = lots_for(bal, c, guard); risk = lot * c['unit_risk']
            if guard and not why:
                e = eq(); cap = 0.005 * bal
                if latch: why = 'daily_latch_2.5'
                elif ent >= 7: why = 'daily_7_entry_limit'
                elif losses >= 3: why = 'daily_3_losing_trades'
                elif e - anchor >= 0.045 * C - 1e-8: why = 'best_day_cap_4.5'
                elif sum(p['risk'] for p in live.values()) + risk > 0.025 * bal + 1e-7: why = 'open_risk_2.5'
                elif sum(p['risk'] for p in live.values() if p['symbol'] == c['symbol']) + risk > 3 * cap + 1e-7: why = 'same_symbol_3x'
                else:
                    reserve = sum(p['risk'] for p in live.values()); projected = min(e, bal - reserve) - risk   # installed guard 2026-12-09: exact loss if every stop is hit
                    if anchor - projected > 0.025 * C + 1e-8: why = 'daily_reserve_2.5'
                    elif t < last + 3: why = 'entry_3s_spacing'
            if why or lot <= 0: rej.append(dict(ea=c['ea'], t=c['op'], why=why or 'zero_lot')); continue
            live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, symbol=c['symbol']); ent += 1; last = t
        e = eq(); mineq = min(mineq, (e, t)); dk = pday(t).isoformat(); daylow[dk] = min(daylow.get(dk, e), e); dayend[dk] = bal
        if guard and e <= anchor - 0.025 * C + 1e-8: latch = True
        if e <= anchor - 0.03 * C + 1e-8: failed = dict(kind='daily 3%', t=t, equity=round(e, 2))
        elif e <= hwm - 0.10 * C + 1e-8: failed = dict(kind='trailing 10%', t=t, equity=round(e, 2))
    return dict(size=C, guard=guard, day_low_equity={k_: round(v, 2) for k_, v in daylow.items()}, day_end_balance={k_: round(v, 2) for k_, v in dayend.items()}, trades=trades, blocked=rej, end_balance=round(bal, 2), failed=failed, lowest_equity=round(mineq[0], 2),
                lowest_equity_time=datetime.fromtimestamp(mineq[1], timezone.utc).isoformat() if mineq[1] else None)


def overnight(trades):
    """Positions held through the US cash close (16:00 New York) into the next trading day, and positions open at the weekend."""
    out = []
    for x in trades:
        o, c = datetime.fromtimestamp(x['op'], NY), datetime.fromtimestamp(x['cl'], NY)
        if c.date() > o.date() and not (o.hour >= 18 and c.date() == o.date() + timedelta(days=1) and c.hour < 18): out.append(x)
        elif c.date() > o.date(): out.append(x)
    return out


if __name__ == '__main__':
    res = {}
    for C in (10000, 100000):
        for g in (False, True): res[f"{C // 1000}k_{'guard' if g else 'noguard'}"] = run(C, g)
    (H / ('WEEK.json' if START == '2026-12-14' else f'RANGE-{START}.json')).write_text(json.dumps(res, indent=1, default=str))
    for n, r in res.items():
        days = defaultdict(lambda: [0, 0.0])
        for x in r['trades']: days[pday(x['cl']).isoformat()][0] += 1; days[pday(x['cl']).isoformat()][1] += x['net']
        print(n, 'trades', len(r['trades']), 'net', round(sum(x['net'] for x in r['trades']), 2), 'blocked', len(r['blocked']), 'failed', r['failed'], 'low', r['lowest_equity'], r['lowest_equity_time'])
        print('   days', {k: (v[0], round(v[1], 2)) for k, v in sorted(days.items())})
