"""Owner 2026-12-07: "can we simulate what we have against future prop accounts? ... like topstep and follow the same rules".
Research only (Python replay of frozen ledgers); nothing built, installed or traded.

Signals: Best 1-Step as built (BEST1STEP-20261204B roster) = `Best 1-Step Add Relative Strength 2026-12-05/INPUTS-NEWNF.json`
(native MT5 CFD ledgers 2021-10-07 -> 2026-10-06, filled initial stop + 5-minute floating marks). UK100 Monday dip dropped (no FTSE future at Topstep).
CFD -> futures:  USTEC -> MNQ ($2 / point, x2 per CFD lot)   XAUUSD -> MGC (10 oz, x0.1)   USDJPY -> 6J (12.5M JPY, x125 / price; side flipped, same P&L).
Futures commission round turn (assumed, as in Topstep 50K Plan 2026-11-03): MNQ $1.50, MGC $2.00, 6J $5.00; STRESS adds 1 tick slippage per side.
CFD spread stays inside the prices; no swap (day-flat).

Topstep rules (help.topstep.com, read 2026-12-07; articles 8284197, 8284204, 8284215, 8284233, 8284223):
  Combine 50K / 100K / 150K: target $3,000 / $6,000 / $9,000; MLL $2,000 / $3,000 / $4,500 trailing the END-OF-DAY balance, locks at the starting
  balance, breached when intraday equity (incl. unrealized) touches it; consistency: best day must stay below 55% of the target, going over RAISES the
  target (modelled: pass needs profit >= max(target, best day / 0.55)); minimum 2 trading days; no time limit; optional DLL $1,000 / $2,000 / $3,000
  (flatten + stop for the day, not a fail); max position 5 / 10 / 15 minis (1 mini = 10 micros; 6J counted as 1 mini);
  trading day 17:00 CT -> 15:10 CT, all positions closed by 15:10 CT, no new positions after 15:08 CT; automated trading allowed with conditions.
  XFA: balance starts at $0, MLL -$2,000 / -$3,000 / -$4,500 trailing EOD, locks at $0; after the first payout the MLL is $0.
  Payout Standard: 5 winning days of $150+ (since the last payout) and net profit since the last payout > 0 (first exempt); max 50% of balance,
  caps $2,000 / $3,000 / $5,000; Consistency path: 3 trading days, largest winning day / total net profit <= 40%, caps $3,000 / $4,000 / $6,000;
  minimum $125; 90% split. Scaling-plan tiers are an image on the help page -> ASSUMED (third-party numbers): XFA contract cap from the start tier
  only = 2 / 3 / 3 minis (conservative: no increase with balance).
Sizing: contracts = floor(budget / stop $ per contract); if that is 0, 1 contract when it risks <= 1.5 x budget, else skip; skip if the position cap
would be exceeded. Entries blocked 15:08 -> 17:00 CT and on weekends; everything open is closed at 15:10 CT at the last 5-minute mark.
Payout policy: max allowed (50% / cap), or KEEP = never take the balance below the MLL size (cushion after the MLL moves to $0).
Starts: every weekday. Combine horizon 120 trading days (no time limit, monthly fee); XFA horizon 250 trading days.
python sim.py -> RESULTS.json"""
import json, statistics, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

H = Path(__file__).resolve().parent; B = H.parent; CT = ZoneInfo('America/Chicago')
SRC = B / 'Best 1-Step Add Relative Strength 2026-12-05/INPUTS-NEWNF.json'
COMM = {'USTEC': 1.50, 'XAUUSD': 2.00, 'USDJPY': 5.00}
TICK = {'USTEC': 0.50, 'XAUUSD': 1.00, 'USDJPY': 6.25}           # $ per tick per contract (MNQ 0.25 pt, MGC 0.1, 6J 0.0000005)
MINI = {'USTEC': 0.1, 'XAUUSD': 0.1, 'USDJPY': 1.0}
SIZES = {'50K': dict(target=3000, mll=2000, dll=1000, cap=5, xcap=2, std_cap=2000, con_cap=3000, budgets=(150, 200, 300, 400)),
         '100K': dict(target=6000, mll=3000, dll=2000, cap=10, xcap=3, std_cap=3000, con_cap=4000, budgets=(200, 300, 450, 600)),
         '150K': dict(target=9000, mll=4500, dll=3000, cap=15, xcap=3, std_cap=5000, con_cap=6000, budgets=(300, 450, 675, 900))}
SEG = {'2021-23': ('2021-10-07', '2023-10-06'), '2023-24': ('2023-10-06', '2024-10-06'), 'last 2 years': ('2024-10-06', '2026-10-06'),
       'last year': ('2025-10-06', '2026-10-06'), 'all': ('2021-10-07', '2026-10-06')}


def tday(ep):
    t = datetime.fromtimestamp(ep, CT); d = t.date() if t.hour < 17 else t.date() + timedelta(days=1)
    while d.weekday() >= 5: d += timedelta(days=1)
    return d


def flat_epoch(d): return datetime(d.year, d.month, d.day, 15, 10, tzinfo=CT).timestamp()


def blocked(ep):
    t = datetime.fromtimestamp(ep, CT); m = t.hour * 60 + t.minute
    return 15 * 60 + 8 <= m < 17 * 60 or t.weekday() == 5 or (t.weekday() == 6 and m < 17 * 60) or (t.weekday() == 4 and m >= 15 * 60 + 8)


def mult(c):
    return {'USTEC': 2.0, 'XAUUSD': 0.1}.get(c['symbol']) or 125.0 / c['open_price']


def trades():
    d = json.loads(SRC.read_text(encoding='utf-8')); out = []; info = defaultdict(lambda: dict(n=0, used=0, forced=0))
    for c in d['candidates']:
        if c['symbol'] == 'UK100': continue
        info[c['ea']]['n'] += 1
        if c['end_censored'] or c['cl'] is None or blocked(c['op']): continue
        m = mult(c); td = tday(c['op']); fl = flat_epoch(td); marks = [(t, f * m) for t, f, *_ in c['marks'] if t < min(c['cl'], fl)]
        if c['cl'] <= fl: cl, gross = c['cl'], c['unit_gross'] * m
        else: cl, gross = fl, (marks[-1][1] if marks else 0.0); info[c['ea']]['forced'] += 1
        info[c['ea']]['used'] += 1
        out.append(dict(ea=c['ea'], sym=c['symbol'], op=c['op'], cl=cl, day=td, unit=c['unit_risk'] * m, gross=gross, marks=marks))
    return sorted(out, key=lambda r: r['op']), {k: dict(v) for k, v in info.items()}


def day_rows(T, budget, cap, dll, stress):
    """per trading day: (pnl without DLL, min equity, pnl with DLL, trades, skipped). Positions never carry overnight (flat 15:10 CT)."""
    openl = []; ev = defaultdict(list); skipped = defaultdict(int); ntr = defaultdict(int); per_ea = defaultdict(lambda: [0, 0.0])
    for r in T:
        openl = [o for o in openl if o[0] > r['op']]
        n = int(budget // r['unit'])
        if n == 0: n = 1 if r['unit'] <= 1.5 * budget else 0
        if n == 0 or sum(o[1] for o in openl) + n * MINI[r['sym']] > cap + 1e-9: skipped[r['day']] += 1; continue
        openl.append((r['cl'], n * MINI[r['sym']])); cost = n * (COMM[r['sym']] + (2 * TICK[r['sym']] if stress else 0.0))
        prev = 0.0
        for t, f in r['marks']: ev[r['day']].append((t, n * f - prev)); prev = n * f
        final = n * r['gross'] - cost; ev[r['day']].append((r['cl'], final - prev)); ntr[r['day']] += 1
        per_ea[r['ea']][0] += 1; per_ea[r['ea']][1] += final
    rows = {}
    for d, e in ev.items():
        e.sort(); eq = 0.0; mn = 0.0; cut = None; mncut = None
        for t, x in e:
            eq += x; mn = min(mn, eq)
            if cut is None and eq <= -dll: cut = eq; mncut = mn
        rows[d] = (eq, mn, cut if cut is not None else eq, ntr[d], skipped[d], mncut if cut is not None else mn)
    return rows, {k: dict(trades=v[0], net=round(v[1], 0)) for k, v in per_ea.items()}


def tdays(a, b):
    d = date.fromisoformat(a) if isinstance(a, str) else a; e = date.fromisoformat(b) if isinstance(b, str) else b; out = []
    while d < e:
        if d.weekday() < 5: out.append(d)
        d += timedelta(days=1)
    return out


ALL = tdays('2021-10-07', '2026-10-06')


def combine(rows, i0, p, use_dll, horizon=120):
    bal = 0.0; level = -p['mll']; high = 0.0; best = 0.0; traded = 0
    for k, d in enumerate(ALL[i0:i0 + horizon]):
        r = rows.get(d)
        if r is None: continue
        pnl, mn, cut, n, _, mnc = r
        lo = mnc if use_dll else mn
        if bal + lo <= level + 1e-9: return 'fail', k + 1
        day = cut if use_dll else pnl
        bal += day; traded += n > 0; best = max(best, day); high = max(high, bal); level = min(0.0, high - p['mll'])
        if traded >= 2 and bal >= max(p['target'], best / 0.55): return 'pass', k + 1
    return ('open' if i0 + horizon <= len(ALL) else 'censored'), horizon


def xfa(rows, i0, p, path, use_dll, horizon=250, keep=0.0):
    bal = 0.0; level = -p['mll']; high = 0.0; paid = 0.0; npay = 0; first = None; wins = 0; since = 0.0; daysn = 0; bestw = 0.0
    for k, d in enumerate(ALL[i0:i0 + horizon]):
        r = rows.get(d)
        if r is None: continue
        pnl, mn, cut, n, _, mnc = r
        lo = mnc if use_dll else mn
        if bal + lo <= level + 1e-9: return dict(end='breach', day=k + 1, paid=paid, npay=npay, first=first)
        day = cut if use_dll else pnl
        bal += day; since += day
        if n > 0: daysn += 1
        if day >= 150: wins += 1
        bestw = max(bestw, day)
        if npay == 0: high = max(high, bal); level = min(0.0, high - p['mll'])
        if path == 'standard': ok = wins >= 5 and (npay == 0 or since > 0); capv = p['std_cap']
        else: ok = daysn >= 3 and since > 0 and bestw <= 0.40 * since; capv = p['con_cap']
        amt = min(0.5 * bal, capv, bal - keep)
        if ok and amt >= 125:
            bal -= amt; paid += 0.9 * amt; npay += 1; first = first or k + 1; level = 0.0; wins = 0; since = 0.0; daysn = 0; bestw = 0.0
    return dict(end='alive' if i0 + horizon <= len(ALL) else 'censored', day=horizon, paid=paid, npay=npay, first=first)


def seg_idx(a, b):
    a, b = date.fromisoformat(a), date.fromisoformat(b); return [i for i, d in enumerate(ALL) if a <= d < b]


def summ_c(res):
    res = [r for r in res if r[0] != 'censored']; n = len(res)
    if not n: return None
    c = lambda o, h=999: round(100 * sum(1 for x in res if x[0] == o and x[1] <= h) / n, 1)  # noqa: E731
    pd = [x[1] for x in res if x[0] == 'pass']
    return dict(n=n, pass_20=c('pass', 20), pass_40=c('pass', 40), pass_60=c('pass', 60), pass_120=c('pass'), fail_120=c('fail'), open=c('open'),
                median_days_pass=statistics.median(pd) if pd else None)


def summ_x(res):
    res = [r for r in res if r['end'] != 'censored']; n = len(res)
    if not n: return None
    paid = sorted(r['paid'] for r in res)
    return dict(n=n, breach_pct=round(100 * sum(r['end'] == 'breach' for r in res) / n, 1), any_payout_pct=round(100 * sum(r['npay'] > 0 for r in res) / n, 1),
                median_paid=round(paid[n // 2]), mean_paid=round(sum(paid) / n), p10=round(paid[n // 10]), p90=round(paid[(9 * n) // 10]),
                median_payouts=statistics.median(r['npay'] for r in res), median_first_day=statistics.median([r['first'] for r in res if r['first']] or [0]))


def main():
    T, info = trades(); print('trades used', len(T), json.dumps(info), flush=True)
    out = dict(info=info, n_trades=len(T), per_month=round(len(T) / 60.0, 1), per_day=round(len(T) / len(ALL), 2), results={})
    for size, p in SIZES.items():
        for budget in p['budgets']:
            for stress in (False, True):
                rows, per_ea = day_rows(T, budget, p['cap'], p['dll'], stress); xrows, _ = day_rows(T, budget, p['xcap'], p['dll'], stress)
                used = sum(r[3] for r in rows.values()); skip = sum(r[4] for r in rows.values())
                for use_dll in (False, True):
                    key = f"{size}|${budget}|{'DLL' if use_dll else 'noDLL'}|{'stress' if stress else 'base'}"
                    rec = dict(trades=used, skipped=skip, per_month=round(used / 60.0, 1), per_day=round(used / len(ALL), 2), per_ea=per_ea, combine={}, xfa={})
                    for s, (a, b) in SEG.items():
                        idx = seg_idx(a, b)
                        rec['combine'][s] = summ_c([combine(rows, i, p, use_dll) for i in idx])
                        for path in ('standard', 'consistency'):
                            rec['xfa'][f'{path}|{s}'] = summ_x([xfa(xrows, i, p, path, use_dll) for i in idx])
                            rec['xfa'][f'{path}-keep|{s}'] = summ_x([xfa(xrows, i, p, path, use_dll, keep=p['mll']) for i in idx])
                    out['results'][key] = rec
                    print(key, 'trades', used, 'skip', skip, 'combine all', rec['combine']['all'], 'xfa std all', rec['xfa']['standard|all'], flush=True)
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')


if __name__ == '__main__':
    main()
