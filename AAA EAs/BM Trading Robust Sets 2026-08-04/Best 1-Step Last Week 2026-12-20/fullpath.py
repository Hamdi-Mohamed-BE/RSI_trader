"""Owner 2026-12-20: "if I run an FTMO 10k account today, when do I expect the challenge to pass, pass rate, first payout when and how much; guard and no guard".
Full path per start day: FTMO 1-Step challenge -> funded account (HANDOVER_DAYS later, fresh) -> first reward. Same replay as week.py (matched the live demo trade
for trade 2026-12-14..18), on the since-2019 12-EA stream (Best 1-Step 13 Since 2019 2026-12-15/INPUTS-C13S.json: native Model 4, weekend / holiday flat, 5-min marks).
Rules (FTMO 1-Step as in the frozen engine): target +10% of C on balance with best day <= 50% of the total profit and no open position; daily loss 3% of C from the
Prague-midnight balance (equity); max loss 10% of C below the highest end-of-day balance (floor capped at C). Funded: same loss rules; first reward can be requested
at a Prague midnight >= 14 days after the funded start, when flat, profit > 0 and best day <= 50% of the cycle profit; reward = 90% of the profit.
Guard = installed rules (week.py): 0.5% of balance rounded DOWN (min lot if <= 1.5x), 7 entries / 3 losses a day, 2.5% day latch + reserve (exact stops), best-day cap +4.5%,
open risk 2.5%, symbol 3x; floor stop OFF (Ready for FTMO). No guard = 0.5% of balance rounded UP (min lot). Both: no new challenge entries once target + best day are met (you stop the EAs; frozen-engine target gate).
Not modelled: news guard (funded), fees, FTMO verification time beyond HANDOVER_DAYS, slippage beyond the backtest fills, margin.
python fullpath.py [workers] -> FULLPATH.json"""
import bisect, json, math, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
H = Path(__file__).resolve().parent; PR = ZoneInfo('Europe/Prague')
SRC = H.parent / 'Best 1-Step 13 Since 2019 2026-12-15' / 'INPUTS-C13S.json'
SIM_START, END = date(2019, 7, 16), date(2026, 12, 15); HANDOVER_DAYS = 3
SEG = {'dev': (SIM_START, date(2023, 12, 15)), 'val': (date(2023, 12, 15), date(2024, 12, 15)), 'oos': (date(2024, 12, 15), END)}
SPEC = {'USTEC': (0.05, 0.01), 'USDJPY': (0.01, 0.01), 'XAUUSD': (0.01, 0.01)}
pts = lambda d: datetime(d.year, d.month, d.day, tzinfo=PR).timestamp()
pday = lambda e: datetime.fromtimestamp(e, PR).date()
EV = T = None


def load():
    global EV, T
    c = json.loads(SRC.read_text())['candidates']; ev = []
    for x in c:
        ev.append((x['op'], 2, 'o', x)); ev.append((x['cl'] or pts(END), 0, 'c', x))
        for mt, mv in x.get('marks', []): ev.append((mt, 1, 'm', (x['id'], mv)))
    d = SIM_START
    while d <= END: ev.append((pts(d), -1, 'n', None)); d += timedelta(days=1)
    ev.sort(key=lambda e: (e[0], e[1])); EV = ev; T = [e[0] for e in ev]


def lots_for(bal, c, guard, r=0.005):
    mn, st = SPEC[c['symbol']]; cap = bal * r; raw = cap / c['unit_risk']
    if not guard: return round(max(math.ceil(raw / st - 1e-9) * st, mn), 2)
    lot = math.floor(raw / st + 1e-9) * st
    if lot >= mn - 1e-9: return round(lot, 2)
    return mn if mn * c['unit_risk'] <= 1.5 * cap + 1e-9 else 0.0


def phase(C, guard, t0, funded, t_end):
    """One account from t0. Returns dict(status=passed/paid/breach/open, t, payout, trades)."""
    i = bisect.bisect_left(T, t0); bal = float(C); hwm = float(C); anchor = float(C); live = {}; latch = False; ent = losses = 0; last = -1e9
    day_pnl = {}; n = 0; target_hit = False; cycle_ok_from = t0 + 14 * 86400
    def eq(): return bal + sum(p['lots'] * p['mark'] for p in live.values())
    def best_ok(): prof = bal - C; return prof > 0 and max(day_pnl.values(), default=0) <= 0.5 * prof + 1e-9
    while i < len(EV) and EV[i][0] < t_end:
        t, _, k, x = EV[i]; i += 1
        if k == 'n':
            hwm = max(hwm, bal); anchor = bal; latch = False; ent = losses = 0
            if funded and t >= cycle_ok_from and not live and best_ok(): return dict(status='paid', t=t, payout=round(0.9 * (bal - C), 2), trades=n)
            continue
        if k == 'm':
            if x[0] in live: live[x[0]]['mark'] = x[1]
        elif k == 'c':
            p = live.pop(x['id'], None)
            if not p: continue
            net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net; losses += net < 0; n += 1
            dk = pday(t); day_pnl[dk] = day_pnl.get(dk, 0.0) + net
            if not funded and not live and bal >= 1.1 * C - 1e-9 and best_ok(): return dict(status='passed', t=t, payout=0.0, trades=n)
        else:
            c = x; lot = lots_for(bal, c, guard); risk = lot * c['unit_risk']
            if lot <= 0: continue
            if not funded and bal >= 1.1 * C - 1e-9 and best_ok(): continue   # target + best day met: no new entries, wait to be flat (both builds; frozen engine target gate)
            if guard:
                e = eq(); cap = 0.005 * bal
                if (latch or ent >= 7 or losses >= 3 or e - anchor >= 0.045 * C - 1e-8 or (not funded and bal >= 1.1 * C - 1e-9 and best_ok())
                        or sum(p['risk'] for p in live.values()) + risk > 0.025 * bal + 1e-7
                        or sum(p['risk'] for p in live.values() if p['sym'] == c['symbol']) + risk > 3 * cap + 1e-7
                        or anchor - (min(e, bal - sum(p['risk'] for p in live.values())) - risk) > 0.025 * C + 1e-8 or t < last + 3): continue
            live[c['id']] = dict(lots=lot, risk=risk, mark=0.0, sym=c['symbol']); ent += 1; last = t
        e = eq()
        if guard and e <= anchor - 0.025 * C + 1e-8: latch = True
        if e <= anchor - 0.03 * C + 1e-8 or e <= min(hwm - 0.10 * C, C) + 1e-8: return dict(status='breach', t=t, payout=0.0, trades=n,
                                                                                           kind='daily' if e <= anchor - 0.03 * C + 1e-8 else 'max loss')
    return dict(status='open', t=None, payout=0.0, trades=n)


def one(args):
    C, guard, d = args
    if EV is None: load()
    t0 = pts(d); te = pts(END); ch = phase(C, guard, t0, False, te); out = dict(start=d.isoformat(), size=C, guard=guard, challenge=ch['status'],
                                                                            ch_kind=ch.get('kind'), ch_trades=ch['trades'])
    if ch['status'] == 'passed':
        pd_ = pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; fd = pd_ + timedelta(days=HANDOVER_DAYS)
        fu = phase(C, guard, pts(fd), True, te); out.update(funded=fu['status'], fu_kind=fu.get('kind'), payout=fu['payout'], fu_trades=fu['trades'])
        if fu['status'] == 'paid': out['payout_days'] = (pday(fu['t']) - d).days + 1
    return out


if __name__ == '__main__':
    starts = [SIM_START + timedelta(days=i) for i in range((END - SIM_START).days) if (SIM_START + timedelta(days=i)).weekday() < 5]
    jobs = [(C, g, d) for C in (10000, 100000) for g in (True, False) for d in starts]
    with ProcessPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex: res = list(ex.map(one, jobs, chunksize=40))
    (H / 'FULLPATH.json').write_text(json.dumps(res)); print('done', len(res))
