"""Best 1-Step (12 EAs, BEST1STEP-20261204B as built by Ready for FTMO) on FTMO prices, last two months of FTMO ticks: 2026-09-22 -> 2026-11-20 (export end).
Input: native/nw-<key>-FTMO (run2m.py: each EA alone, $10k, 1% of balance, Model 4 on FTMO-Server4 real ticks). Initial stop of every trade from the EA's own
journal order line; money per point per lot from the trade (gross / (move x volume)); FTMO commission added (XAUUSD $3 / lot / side measured, USDJPY $2.5 ASSUMED,
US100 / UK100 $0). 3 Way Gold partial closes merged into one trade.

Replay on a $10k FTMO 1-Step account, risk 0.5% on EVERY EA (Nasdaq factor 1), guard = CalyxFTMOGuard of Best 1-Step as built (FTMO1FloorStop=false):
  sizing      budget = min(0.5% of the saved $10k, 0.5% of equity); lots round DOWN (step 0.01); below 0.01 lot: minimum lot if it risks <= 1.5x the budget, else blocked
  blocks      latched day stop (equity <= midnight balance - 2.5%) / breach; 7 entries or 3 losing closes per Prague day; best-day cap (today >= +4.5%);
              challenge target gate (balance >= +10% and best day <= 50% of profit); open initial risk total <= 4.5x budget, per symbol <= 3x;
              projected daily loss (min(equity, balance - 1.25 x open risk) - 1.25 x new risk - 0.05%) <= 2.5%; 3 s between entries (frozen-model rule)
  firm rules  breach at equity <= highest Prague-midnight balance - 10%, or <= midnight balance - 3%
  weekend     Calyx Weekend Flat ON: positions still open at Friday 16:25 New York are closed at the FTMO M1 close of that minute
Modes: CHALLENGE (target gate on), FUNDED (no target gate), NOGUARD (same sizing, no limits; what every signal would have done).
Equity marked every minute on the FTMO M1 closes (shorts at close + bar spread). Not modelled: margin, news closes (challenge: OFF), trailing stops
lowering the open risk the guard counts (initial stop used = conservative), EAs re-entering after a block (a blocked signal is lost).
python replay2m.py  -> REPLAY_2M.json"""
import gzip, json, math, os, re
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Best1Step'
CAL = Path(os.environ['APPDATA']) / 'MetaQuotes/Terminal/Common/Files/CalyxFTMO'
DT = np.dtype([('t', '<i8'), ('o', '<f8'), ('h', '<f8'), ('l', '<f8'), ('c', '<f8'), ('v', '<i8'), ('s', '<i4')])
FILE = {'US100.ftmo': 'US100', 'XAUUSD.ftmo': 'XAUUSD', 'USDJPY.ftmo': 'USDJPY', 'UK100.ftmo': 'UK100'}
POINT = {'US100.ftmo': 0.01, 'UK100.ftmo': 0.01, 'XAUUSD.ftmo': 0.01, 'USDJPY.ftmo': 0.001}
COMM = {'US100.ftmo': 0.0, 'UK100.ftmo': 0.0, 'XAUUSD.ftmo': 3.0, 'USDJPY.ftmo': 2.5}
REF, RISK, MINLOT_X = 10000.0, 0.005, 1.5
START = datetime(2026, 9, 22, tzinfo=timezone.utc); END = datetime(2026, 11, 21, tzinfo=timezone.utc)
ts = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731


def nth_sunday(y, m, n):
    d = datetime(y, m, 1, tzinfo=timezone.utc); d += timedelta(days=(6 - d.weekday()) % 7); return d + timedelta(weeks=n - 1)


def last_sunday(y, m):
    d = datetime(y, m + 1, 1, tzinfo=timezone.utc) - timedelta(days=1); return d - timedelta(days=(d.weekday() + 1) % 7)


def prague_day(t):
    u = datetime.fromtimestamp(t, timezone.utc); y = u.year
    off = 2 if last_sunday(y, 3) + timedelta(hours=1) <= u < last_sunday(y, 10) + timedelta(hours=1) else 1
    return (u + timedelta(hours=off)).date()


def ny(t):
    u = datetime.fromtimestamp(t, timezone.utc); y = u.year
    off = -4 if nth_sunday(y, 3, 2) + timedelta(hours=7) <= u < nth_sunday(y, 11, 1) + timedelta(hours=6) else -5
    return u + timedelta(hours=off)


def friday_cutoffs():
    out = []; d = START
    while d < END + timedelta(days=7):
        if d.weekday() == 4:
            for h in (20, 21):   # 16:25 NY = 20:25 UTC (DST) / 21:25 UTC
                c = int((d.replace(hour=h, minute=25)).timestamp())
                if ny(c).hour == 16 and ny(c).minute == 25: out.append(c)
        d += timedelta(days=1)
    return out


def bars(sym):
    a = np.fromfile(CAL / f'{FILE[sym]}_m1.bin', dtype=DT); a = a[(a['t'] >= START.timestamp() - 86400) & (a['t'] <= END.timestamp() + 86400)]
    return np.ascontiguousarray(a['t']), np.ascontiguousarray(a['c']), a['s'].astype(float)


def price_at(B_, sym, t, side):
    tt, cc, ss = B_[sym]; i = int(np.searchsorted(tt, t, side='right')) - 1
    if i < 0: return None
    return cc[i] + (0 if side > 0 else ss[i] * POINT[sym])


ORDER = re.compile(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+(?:CTrade::OrderSend: )?(?:market )?(buy|sell)(?: stop| limit)? ([\d.]+) (\S+)(?: at [\d.]+)? sl: ([\d.]+)')


def load(key):
    folder = H / 'native' / f'nw-{key}-FTMO'; T = json.loads(gzip.open(folder / 'trades.json.gz').read())
    jl = gzip.open(folder / 'journal.txt.gz').read().decode('utf-8', 'replace').splitlines(); orders = []
    for line in jl:
        m = ORDER.search(line)
        if m: orders.append((ts(m[1].replace('.', '-').replace(' ', 'T')), 1 if m[2] == 'buy' else -1, float(m[3]), float(m[5])))
    groups = defaultdict(list)
    for t in T: groups[(t['open_time'], t['side'], round(t['open_price'], 5))].append(t)
    out = []
    for (ot, side, op), rows in sorted(groups.items()):
        d = 1 if side == 'Long' else -1; vol = round(sum(r['volume'] for r in rows), 2); o = ts(ot)
        cl = ts(max(r['close_time'] for r in rows)); cp = sum(r['close_price'] * r['volume'] for r in rows) / vol
        gross = sum(r['gross_profit'] for r in rows); swap = sum(r['swap'] for r in rows); move = (cp - op) * d
        cand = [x for x in orders if x[0] <= o + 1 and x[1] == d]
        same = [x for x in cand if abs(x[2] - rows[0]['volume']) < 1e-9 or abs(x[2] - vol) < 1e-9]
        sl = (same or cand)[-1][3] if (same or cand) else None
        out.append(dict(ea=key, symbol=rows[0]['symbol'], dir=d, op=o, cl=cl, open=op, close=cp, vol=vol, gross=gross, swap=swap, move=move, sl=sl,
                        exit=rows[-1].get('exit_comment', ''), parts=len(rows)))
    return out


def prepare():
    ents = json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries']; labels = {e['key']: e['label'] for e in ents}
    trades = [t for e in ents for t in load(e['key'])]
    mpp = defaultdict(list)
    for t in trades:
        if abs(t['move']) > 5 * POINT[t['symbol']]: t['mpp'] = t['gross'] / (t['move'] * t['vol']); mpp[t['symbol']].append(t['mpp'])
    for t in trades:
        if 'mpp' not in t: t['mpp'] = float(np.median(mpp[t['symbol']]))
        t['rpl'] = abs(t['open'] - t['sl']) * t['mpp'] if t['sl'] else None
        if not t['rpl'] or t['rpl'] <= 0: t['rpl'] = 100.0 / t['vol']; t['sl_source'] = 'estimated (1% / volume)'
    B_ = {s: bars(s) for s in FILE}; cuts = friday_cutoffs()
    for t in trades:   # Calyx Weekend Flat
        c = next((c for c in cuts if t['op'] < c < t['cl']), None)
        if c is not None:
            px = price_at(B_, t['symbol'], c, t['dir']); nights_all = max(1, (t['cl'] - t['op']) / 86400); share = min(1.0, (c - t['op']) / 86400 / nights_all)
            t.update(cl=c, close=px, move=(px - t['open']) * t['dir'], gross=(px - t['open']) * t['dir'] * t['mpp'] * t['vol'], swap=t['swap'] * share, exit='weekend flat')
        t['gpl'] = t['gross'] / t['vol']; t['spl'] = t['swap'] / t['vol']; t['cpl'] = -2 * COMM[t['symbol']]
    return trades, labels, B_


def replay(trades, B_, mode):
    guard = mode != 'NOGUARD'; challenge = mode == 'CHALLENGE'
    ev = [(t['op'], 1, i) for i, t in enumerate(trades)] + [(t['cl'], 0, i) for i, t in enumerate(trades)]
    m0 = int(START.timestamp()) // 60 * 60; ev += [(m, 2, -1) for m in range(m0, int(END.timestamp()), 60)]
    ev.sort()
    bal = eq = REF; hwm = REF; day = None; anchor = REF; ent = loss = 0; stop = False; breached = None; passed = None; last = -1e9
    best_day = 0.0; day_net = defaultdict(float); openp = {}; res = {}; minlot = 0; peak = REF; maxdd = 0.0; day_low = {}
    for t, kind, i in ev:
        d = prague_day(t)
        if d != day:
            if day is not None: hwm = max(hwm, bal)
            day = d; anchor = bal; ent = loss = 0; stop = False
        if kind == 0:
            if i not in openp: continue
            p = openp.pop(i); tr = trades[i]; net = p['vol'] * (tr['gpl'] + tr['spl'] + tr['cpl']); bal += net; day_net[d] += net
            if net < 0: loss += 1
            res[i].update(net=round(net, 2), R=round(net / p['risk'], 3))
        elif kind == 1:
            tr = trades[i]; budget = min(RISK * REF, RISK * eq); rpl = tr['rpl']
            vol = math.floor(budget / rpl / 0.01 + 1e-9) * 0.01; reason = None; used_min = False
            if vol < 0.01 - 1e-9:
                if rpl * 0.01 <= MINLOT_X * RISK * REF + 1e-9: vol = 0.01; used_min = True
                else: reason = 'minimum lot risks more than 1.5x the budget'
            risk = vol * rpl
            if guard and reason is None:
                if breached: reason = 'account breached'
                elif challenge and passed: reason = 'challenge passed (target gate)'
                elif stop: reason = 'daily 2.5% latch'
                elif ent >= 7: reason = '7 entries today'
                elif loss >= 3: reason = '3 losing trades today'
                elif eq - anchor >= 0.045 * REF - 1e-8: reason = 'best-day cap +4.5%'
                else:
                    tot = sum(p['risk'] for p in openp.values()); same = sum(p['risk'] for p in openp.values() if trades[p['i']]['symbol'] == tr['symbol'])
                    reserve = sum(1.25 * p['risk'] + 5 for p in openp.values()); proj = min(eq, bal - reserve) - 1.25 * risk - 0.0005 * REF
                    if tot + risk > 4.5 * RISK * REF + 1e-7: reason = 'open-risk cap 4.5x'
                    elif same + risk > 3 * RISK * REF + 1e-7: reason = 'same-symbol cap 3x'
                    elif anchor - proj > 0.025 * REF + 1e-8: reason = 'projected daily loss > 2.5%'
                    elif t < last + 3: reason = '3 s between entries'
            if not guard and breached: reason = reason or None   # NOGUARD keeps trading after a breach (shows the raw signals)
            res[i] = dict(ea=tr['ea'], time=datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%d %H:%M'), side='buy' if tr['dir'] > 0 else 'sell', blocked=reason)
            if reason is None:
                openp[i] = dict(i=i, vol=vol, risk=risk); ent += 1; last = t; minlot += used_min; res[i].update(lots=round(vol, 2), risk=round(risk, 2), min_lot=used_min)
        else:
            fl = 0.0
            for p in openp.values():
                tr = trades[p['i']]; px = price_at(B_, tr['symbol'], t, tr['dir'])
                if px is not None: fl += (px - tr['open']) * tr['dir'] * tr['mpp'] * p['vol']
            eq = bal + fl; peak = max(peak, eq); maxdd = max(maxdd, peak - eq); day_low[d] = min(day_low.get(d, 0.0), eq - anchor)
            if guard and eq <= anchor - 0.025 * REF + 1e-8: stop = True
            if breached is None and (eq <= hwm - 0.10 * REF + 1e-8 or eq <= anchor - 0.03 * REF + 1e-8):
                breached = (datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%d %H:%M'), 'daily 3%' if eq <= anchor - 0.03 * REF + 1e-8 else 'max loss 10%')
            if challenge and passed is None and bal >= REF * 1.10 and not openp:
                prof = bal - REF; bd = max(day_net.values(), default=0)
                if bd <= 0.5 * prof + 1e-6: passed = datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%d')
    return dict(mode=mode, rows=res, final_balance=round(bal, 2), max_equity_dd=round(maxdd, 2), breached=breached, passed=passed, min_lot_trades=minlot,
                worst_day_intraday=round(min(day_low.values()), 2), best_day_closed=round(max(day_net.values(), default=0), 2), worst_day_closed=round(min(day_net.values(), default=0), 2),
                open_at_end=len(openp))


def stats(rows):
    T = [r for r in rows if r.get('blocked') is None and 'R' in r]; Rs = [r['R'] for r in T]; W = [x for x in Rs if x > 0]; L = [x for x in Rs if x <= 0]
    g = sum(x['net'] for x in T if x['net'] > 0); l = -sum(x['net'] for x in T if x['net'] < 0)
    return dict(taken=len(T), wins=len(W), win_rate=round(100 * len(W) / len(T), 1) if T else None, avg_win_R=round(sum(W) / len(W), 2) if W else None,
                avg_loss_R=round(sum(L) / len(L), 2) if L else None, RR=round((sum(W) / len(W)) / abs(sum(L) / len(L)), 2) if W and L and sum(L) else None,
                R=round(sum(Rs), 2), net=round(sum(x['net'] for x in T), 2), PF=round(g / l, 2) if l else None)


def main():
    trades, labels, B_ = prepare(); out = dict(window='2026-09-22 -> 2026-11-20 (FTMO tick export end)', account=REF, risk_percent=100 * RISK, modes={})
    months = (END - START).days / 30.4375; wdays = sum(1 for k in range((END - START).days) if (START + timedelta(days=k)).weekday() < 5)
    out['signals'] = dict(total=len(trades), per_month=round(len(trades) / months, 1), per_weekday=round(len(trades) / wdays, 2),
                          stop_from_journal=sum('sl_source' not in t for t in trades), weekend_flat_cut=sum(t['exit'] == 'weekend flat' for t in trades))
    for mode in ('CHALLENGE', 'FUNDED', 'NOGUARD'):
        r = replay(trades, B_, mode); rows = list(r.pop('rows').values()); per = {}
        for key, lab in labels.items():
            rr = [x for x in rows if x['ea'] == key]; blocked = defaultdict(int)
            for x in rr:
                if x['blocked']: blocked[x['blocked']] += 1
            per[lab] = dict(signals=len(rr), **stats(rr), blocked=dict(blocked))
        allb = defaultdict(int)
        for x in rows:
            if x['blocked']: allb[x['blocked']] += 1
        tot = stats(rows); tot.update(signals=len(rows), taken_per_month=round(tot['taken'] / months, 1), taken_per_weekday=round(tot['taken'] / wdays, 2), blocked=dict(allb))
        out['modes'][mode] = dict(r, total=tot, per_ea=per, trades=sorted(rows, key=lambda x: x['time']))
    (H / 'REPLAY_2M.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
    for mode, m in out['modes'].items():
        print(mode, {k: v for k, v in m.items() if k not in ('per_ea', 'trades')})
    print(json.dumps(out['signals']))


if __name__ == '__main__':
    main()
