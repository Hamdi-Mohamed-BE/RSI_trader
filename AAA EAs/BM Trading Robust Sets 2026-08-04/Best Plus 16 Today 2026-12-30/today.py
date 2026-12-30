"""2026-12-30 owner: "re run today sim based on the data and show what should have happened" (Best Plus 16 one-click applied today on the live FTMO $10k account).
Copy of Steady Last Two Weeks week.py v2 with the Best Plus 16 one-click CHALLENGE rules: risk 0.25% of the balance, same-symbol cap 3x = 0.75% (USTEC 2.0%), open 2.5%,
daily reserve 2.5%, best day 4.9%, no 7/3, every EA's pending buy + sell pair counted once (Gold Breakout XAU / BTC and USDJPY NYC / Daily). Fresh install at today 00:00 Prague
from the real day-start balance $9,748.25 (live: $9,698.44 now + $49.81 closed loss today); only trades opened today. Times in INPUTS-TODAY.json are shifted -7 days.
Original docstring:
v2 2026-12-30 (owner "fix the week sim and rerun it"; v1 kept in v1/): Gold Breakout XAU + BTC PENDING stop orders now count like the live guard (FTMOCountPendingRisk
default, OCO pair counted once per magic = max(buy, sell)): in the 2.5% total open risk, the same-symbol cap and the 2.5% daily reserve of every other EA's entry. Orders = the
native report's Orders table (open -> done time, price, S/L), sized for this account like the live guard (0.5% of balance rounded down, else the minimum lot); Gold Breakout
entries likewise never skip (FTMOStopOrdersNoChecks: selected risk else minimum lot). Found 2026-12-30: the live FTMO account opened Donchian 0.01 / ONB 0.07 on 12-29 where v1 gave 0.02 / 0.25.
Owner 2026-12-30: "sim steady profile results for the last week and this week". Fresh FTMO 1-Step account from Mon 2026-12-21 00:00 Prague to the end of the tester data
(last week = Mon 12-21 -> Fri 12-25, Christmas flat from Thu 12-24 12:00 NY; this week = Mon 12-28 -> today). Trades = INPUTS-WEEKS.json (native Exness Model 4 runs of the
installed Steady 12 no-guard package, Nasdaq DI ON, weekend / holiday flat applied, 5-minute marks). Method = Best 1-Step Last Week 2026-12-20/week.py with the Steady one-click
FTMO rules (Ready-Steady-FTMO.ps1): risk 0.5% of the balance, guard lots rounded DOWN, broker minimum if it risks <= 1.5x; entries SHRINK to the room left (refused below the
minimum lot or 0.1% of the balance) for total open risk 2.5%, same-symbol cap 1.5% (USTEC 2.0%) and the 2.5% projected daily reserve; day latch at -2.5% equity; best day 4.9%;
NO 7 entries / 3 losses limit (DailyLimits OFF); the 3 s spacing is a wait-and-retry in the live guard (audit H5), not a refusal, so it is not a block here. Gold Breakout (XAU + BTC) stop orders skip all guard checks (FTMOStopOrdersNoChecks) and their pending-order
reservation is NOT modelled. Priority close (P5 BATs) not modelled. No guard: 0.5% rounded UP, minimum lot if below. FTMO checks at every mark: 3% daily from the midnight balance,
10% below the highest end-of-day balance. python week.py -> WEEKS.json"""
import gzip, html, json, math, re
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; PR = ZoneInfo('Europe/Prague')
SPEC = {'USTEC': (0.05, 0.01), 'USDJPY': (0.01, 0.01), 'XAUUSD': (0.01, 0.01), 'BTCUSD': (0.01, 0.01)}
NOCHECK = {'gold-breakout-ql-a', 'btc-gold-breakout'}
A = datetime(2026, 12, 23, tzinfo=PR).timestamp(); MID = A; Z = datetime(2026, 12, 24, tzinfo=PR).timestamp(); SHIFT = 7 * 86400; START_BAL = 9748.25; RISK = 0.0025
pday = lambda e: datetime.fromtimestamp(e, PR).date()
CONTRACT = {'XAUUSD': 100.0, 'BTCUSD': 1.0, 'USDJPY': None}
PEND_SRC = {'gold-breakout-ql-a': 'gold-breakout-ql', 'btc-gold-breakout': 'btc-gold-breakout', 'usdjpy-breakout-nyc': 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily': 'usdjpy-breakout-daily'}   # stream ea -> native folder (Exness tester clock = UTC)


def pending_orders():
    out = []
    for ea, key in PEND_SRC.items():
        f = next((H / 'native' / key).glob('*.htm.gz')); t = gzip.open(f).read().decode('utf-16'); t = t[t.find('>Orders<'):]
        for r in re.findall(r'<tr[^>]*>(.*?)</tr>', t, re.S):
            c = [html.unescape(re.sub('<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', r, re.S)]
            if len(c) < 10 or c[3] not in ('buy stop', 'sell stop'): continue
            ts = lambda x: datetime.strptime(x, '%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp()
            sym = {'US100.fs7': 'USTEC', 'XAUUSD.fs7': 'XAUUSD', 'USDJPY.fs7': 'USDJPY', 'BTCUSD.fs7': 'BTCUSD'}.get(c[2], c[2]); px, sl = float(c[5].replace(' ', '')), float(c[6].replace(' ', '') or 0)
            if sl <= 0: continue
            out.append(dict(ea=ea, symbol=sym, a=ts(c[0]), b=ts(c[8]), rpl=abs(px - sl) * (100000.0 / px if sym == 'USDJPY' else CONTRACT[sym])))
    return out
PEND = None
import sys
PROF = sys.argv[1] if len(sys.argv) > 1 else 'STD'   # 2026-12-30: 'CUR' = Current 12 (Best 1-Step Ready for FTMO: same guard rules + 7 entries / 3 losing trades a day ON)
SFX = ''; DAILY_LIMITS = False


def run(C, guard):
    cands = [c for c in json.loads((H / 'INPUTS-TODAY.json').read_text())['candidates'] if A <= c['op'] < Z]
    ev = []
    for c in cands:
        ev.append((c['op'], 2, 'open', c)); ev.append((c['cl'] if c['cl'] else Z, 0, 'close', c))
        for mt, mv in c.get('marks', []): ev.append((mt, 1, 'mark', (c, mv)))
    t = A
    while t < Z: ev.append((t, -1, 'midnight', None)); t += 86400
    ev.sort(key=lambda x: (x[0], x[1]))
    global PEND
    if PEND is None: PEND = pending_orders()
    bal = float(START_BAL); hwm = float(C); anchor = bal; live = {}; trades = []; rej = []; shr = []; failed = None; latch = False; ent = 0; losses = 0; last = -1e9; mineq = (bal, A); daylow = {}
    eq = lambda: bal + sum(p['lots'] * p['mark'] for p in live.values())
    def pend(t, symbol=None):   # live guard: each Gold Breakout magic's pending pair counts once (max of its sides), sized for this account
        best = {}
        for o in PEND:
            if o['a'] <= t < o['b'] and (symbol is None or o['symbol'] == symbol):
                mn, st = SPEC[o['symbol']]; lot = max(math.floor(RISK * bal / o['rpl'] / st + 1e-9) * st, mn); best[o['ea']] = max(best.get(o['ea'], 0.0), lot * o['rpl'])
        return sum(best.values())
    for t, _, kind, x in ev:
        if failed: break
        if kind == 'midnight': hwm = max(hwm, bal); anchor = bal; latch = False; ent = 0; losses = 0; continue
        if kind == 'mark':
            c, mv = x
            if c['id'] in live: live[c['id']]['mark'] = mv
        elif kind == 'close':
            p = live.pop(x['id'], None)
            if not p: continue
            net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net; losses += net < 0
            trades.append(dict(ea=x['ea'], symbol=x['symbol'], side=x['side'], op=x['op'], cl=x['cl'], lots=p['lots'], risk=round(p['risk'], 2), net=round(net, 2), R=round(net / p['risk'], 2),
                               flat_cut=bool(x.get('weekend_flat_cut')), open_at_end=bool(x.get('end_censored')), shrunk=p['shrunk']))
        else:
            c = x; mn, st = SPEC[c['symbol']]; cap = RISK * bal; raw = cap / c['unit_risk']; why = None; shrunk = False
            if not guard: lot = max(math.ceil(raw / st - 1e-9) * st, mn)
            else:
                lot = math.floor(raw / st + 1e-9) * st
                if lot < mn - 1e-9: lot = mn if (c['ea'] in NOCHECK or mn * c['unit_risk'] <= 1.5 * cap + 1e-9) else 0.0
                if lot <= 0: why = 'minimum_lot_over_1.5x'
                elif c['ea'] not in NOCHECK:
                    e = eq(); pr = pend(t); opn = sum(p['risk'] for p in live.values()) + pr; sym = sum(p['risk'] for p in live.values() if p['symbol'] == c['symbol']) + pend(t, c['symbol'])
                    if latch: why = 'daily_latch_2.5'
                    elif DAILY_LIMITS and ent >= 7: why = 'daily_7_entry_limit'
                    elif DAILY_LIMITS and losses >= 3: why = 'daily_3_losing_trades'
                    elif e - anchor >= 0.049 * C - 1e-8: why = 'best_day_cap_4.9'
                    else:
                        room = min(0.025 * bal - opn, (0.02 if c['symbol'] == 'USTEC' else 3 * RISK) * bal - sym, (min(e, bal - opn) - (anchor - 0.025 * C)))
                        if lot * c['unit_risk'] > room + 1e-7:
                            nl = math.floor(max(room, 0) / c['unit_risk'] / st + 1e-9) * st
                            if nl < mn - 1e-9 or nl * c['unit_risk'] < 0.001 * bal: why = 'no_room_' + ('open_2.5' if 0.025 * bal - opn <= room + 1e-9 else 'symbol_cap' if (0.02 if c['symbol'] == 'USTEC' else 3 * RISK) * bal - sym <= room + 1e-9 else 'daily_reserve_2.5')
                            else: lot = nl; shrunk = True
            if why: rej.append(dict(ea=c['ea'], t=c['op'], why=why)); continue
            lot = round(lot, 2); risk = lot * c['unit_risk']; live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, symbol=c['symbol'], shrunk=shrunk); last = t; ent += 1
            if shrunk: shr.append(dict(ea=c['ea'], t=c['op'], risk=round(risk, 2), full=round(cap, 2), pending_reserved=round(pr, 2)))
        e = eq(); mineq = min(mineq, (e, t)); dk = pday(t).isoformat(); daylow[dk] = min(daylow.get(dk, e), e)
        if guard and e <= anchor - 0.025 * C + 1e-8: latch = True
        if e <= anchor - 0.03 * C + 1e-8: failed = dict(kind='daily 3%', t=datetime.fromtimestamp(t, timezone.utc).isoformat(), equity=round(e, 2))
        elif e <= hwm - 0.10 * C + 1e-8: failed = dict(kind='trailing 10%', t=datetime.fromtimestamp(t, timezone.utc).isoformat(), equity=round(e, 2))
    return dict(size=C, guard=guard, trades=trades, blocked=rej, shrunk=shr, end_balance=round(bal, 2), still_open=len(live), failed=failed, lowest_equity=round(mineq[0], 2),
                lowest_equity_time=datetime.fromtimestamp(mineq[1], timezone.utc).isoformat(), day_low_equity={k: round(v, 2) for k, v in daylow.items()})


if __name__ == '__main__':
    fmt = lambda e: datetime.fromtimestamp(e + SHIFT, timezone.utc).strftime('%H:%M')  # noqa: E731  real UTC time
    res = {k: run(10000, g) for k, g in (('guard', True), ('no guard', False))}
    (H / 'TODAY.json').write_text(json.dumps(res, indent=1, default=str))
    for n, r in res.items():
        print('==', n, 'start', START_BAL, 'end', r['end_balance'], 'day P&L', round(r['end_balance'] - START_BAL, 2), 'failed', r['failed'], 'low', r['lowest_equity'])
        for t in r['trades']: print(f"   {fmt(t['op'])}->{fmt(t['cl'])} {'OPEN' if t['open_at_end'] else 'closed'} {t['ea']:28s} {t['symbol']:7s} {t['side']:5s} lots {t['lots']:.2f} {t['R']:+.2f}R ${t['net']:+.2f}{' shrunk' if t['shrunk'] else ''}")
        for b in r['blocked']: print(f"   BLOCKED {fmt(b['t'])} {b['ea']} {b['why']}")
