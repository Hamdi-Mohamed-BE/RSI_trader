"""Nasdaq 5M RR table + Topstep sim. python analyze.py -> RESULTS.json
Stats: native MT5 ledgers (R = net / initial-stop risk, same ledger() as Nasdaq 5M QuantLab Video 2026-12-24/adaptive.py, incl. its 0.625 / lot cost).
Topstep (help.topstep.com read 2026-12-26 via the official articles 8284197, 8284215, 8284233, 8284208, 14289835, 8284223, 10305426):
  Combine 50K / 100K / 150K: target $3,000 / $6,000 / $9,000; MLL $2,000 / $3,000 / $4,500 trailing the end-of-day balance, locks at the start balance,
  fail when intraday equity (incl. open P&L) touches it; best day must stay <= 55% of the target (going over raises the target -> pass needs
  profit >= max(target, best day / 0.55)); min 2 trading days; no time limit; optional DLL $1,000 / $2,000 / $3,000 (stop for the day, not a fail);
  max 5 / 10 / 15 minis = 50 / 100 / 150 micros; flat by 15:10 CT (= 16:10 NY), no swing trading.
  XFA: balance from $0, MLL -$2,000 / -$3,000 / -$4,500 trailing EOD up to $0; after the first payout the MLL is $0.
  Payout Standard: 5 winning days >= $150 since the last payout (+ net > 0 since the last payout, first exempt), up to 50% of balance, cap $2,000 / $3,000 / $5,000;
  Consistency: 3 trading days, largest day <= 40% of net profit since the last payout, cap $3,000 / $4,000 / $6,000; min $125; 90% split.
  Price: Standard path $49 / $99 / $199 a month + $149 activation per XFA; No-activation path $95 / $149 / $229 a month.
  Scaling plan tiers not read (image) -> XFA contract cap ASSUMED 2 / 3 / 3 minis (20 / 30 / 30 MNQ) as in Topstep Futures Best 1-Step 2026-12-07.
CFD -> MNQ: $2 per point per contract; commission $1.50 round turn (assumed, as before); STRESS +1 tick (0.25 pt = $0.50) per side.
Uses the _FLAT runs (closed 15:55 NY, before Topstep's 15:10 CT). Open P&L: every M1 bar's adverse extreme (low for longs, high for shorts) from the
exported Exness USTEC bars (to 2026-12-14), conservative for the MLL. Sizing: contracts = floor(budget / (stop pts x $2)); 0 -> 1 contract if that
risks <= 1.5 x budget, else skip. Starts: every weekday 2020-01-02 -> horizon end; Combine horizon 120 trading days, XFA 250."""
import importlib.util, json, statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; Q = B / 'Nasdaq 5M QuantLab Video 2026-12-24'
G = {'__file__': str(Q / 'adaptive.py'), '__name__': 'x'}; exec((Q / 'adaptive.py').read_text(encoding='utf-8').split('out = {}')[0], G)
BD = G['BD']; ep = G['ep']; W = G['W']
NAMES = {'CUR': 'Installed (EMA120 trail +0.5R, no TP, holds overnight)', 'CUR_FLAT': 'Installed, flat 15:55 NY'}
for rr in ('0.5', '0.75', '1.0', '1.5'): NAMES[f'TP{rr}'] = f'TP {rr}R, no trail, holds overnight'; NAMES[f'TP{rr}_FLAT'] = f'TP {rr}R, no trail, flat 15:55 NY'


def ndir(k): return Q / 'native' / 'EMA120_S0.5' if k == 'CUR' else H / 'native' / k


def ledger(k):
    BD.H = ndir(k).parent.parent; name = ndir(k).name; return G['ledger'](name), BD.positions(name)


def stats():
    out = {}
    for k in NAMES:
        if not ndir(k).exists(): continue
        L, _ = ledger(k); f = np.ones(len(L)); r = {w: G['st'](L, f, *ab) for w, ab in W.items()}
        for w, ab in W.items():
            v = np.array([q[2] for q in L if ep(ab[0]) <= q[0] < ep(ab[1])])
            if len(v): r[w]['win'] = round(float((v > 0).mean() * 100), 1); r[w]['avg_win'] = round(float(v[v > 0].mean()), 2); r[w]['avg_loss'] = round(float(v[v <= 0].mean()), 2)
        r['hold_h'] = round(float(np.mean([(q[1] - q[0]) / 3600 for q in L])), 1); out[k] = r
        a = r['all']; print(f"{k:13s} n {a['trades']} ({a['per_month']}/mo) win {a['win']}% PF {a['PF']} R {a['R']} ({a['pct']}%) DD {a['dd']}R | dev {r['dev']['R']} val {r['val']['R']} oos {r['oos']['R']} 12m {r['last12m']['R']} ({r['last12m']['win']}%)", flush=True)
    return out


# ---------------- Topstep ----------------
CT = timezone(timedelta(hours=-6))
try:
    from zoneinfo import ZoneInfo; CT = ZoneInfo('America/Chicago')
except Exception: pass
BARS = np.load(B / 'Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy')
SIZES = {'50K': dict(target=3000, mll=2000, dll=1000, cap=50, xcap=20, std_cap=2000, con_cap=3000, fee=49, fee_na=95, budgets=(200, 300, 400, 500)),
         '100K': dict(target=6000, mll=3000, dll=2000, cap=100, xcap=30, std_cap=3000, con_cap=4000, fee=99, fee_na=149, budgets=(300, 450, 600, 750)),
         '150K': dict(target=9000, mll=4500, dll=3000, cap=150, xcap=30, std_cap=5000, con_cap=6000, fee=199, fee_na=229, budgets=(450, 675, 900, 1125))}


def tday(e):
    t = datetime.fromtimestamp(e, CT); d = t.date() if t.hour < 17 else t.date() + timedelta(days=1)
    while d.weekday() >= 5: d += timedelta(days=1)
    return d


def futures_trades(k):
    _, P = ledger(k); out = []
    for p in P:
        if p['sl'] <= 0: continue
        cl = max(e[0] for e in p['exits']); px = sum(e[1] * e[2] for e in p['exits']) / sum(e[2] for e in p['exits'])
        dist = abs(p['fill'] - p['sl']); gross = (px - p['fill']) * p['side'] * 2.0
        i0, i1 = np.searchsorted(BARS[:, 0], p['op'], 'right'), np.searchsorted(BARS[:, 0], cl, 'left'); marks = []
        for b in BARS[i0:i1]:
            adv = (b[3] if p['side'] > 0 else b[2]); marks.append((b[0] + 59, (adv - p['fill']) * p['side'] * 2.0))
        out.append(dict(op=p['op'], cl=cl, day=tday(p['op']), unit=dist * 2.0, gross=gross, marks=marks))
    return sorted(out, key=lambda r: r['op'])


def day_rows(T, budget, cap, dll, stress):
    openl = []; ev = defaultdict(list); skipped = defaultdict(int); ntr = defaultdict(int)
    for r in T:
        openl = [o for o in openl if o[0] > r['op']]
        n = int(budget // r['unit'])
        if n == 0: n = 1 if r['unit'] <= 1.5 * budget else 0
        n = min(n, cap - sum(o[1] for o in openl))
        if n <= 0: skipped[r['day']] += 1; continue
        openl.append((r['cl'], n)); cost = n * (1.50 + (1.0 if stress else 0.0)); prev = 0.0
        for t, f in r['marks']: ev[r['day']].append((t, n * f - prev)); prev = n * f
        ev[r['day']].append((r['cl'], n * r['gross'] - cost - prev)); ntr[r['day']] += 1
    rows = {}
    for d, e in ev.items():
        e.sort(); eq = mn = 0.0; cut = mncut = None
        for t, x in e:
            eq += x; mn = min(mn, eq)
            if cut is None and eq <= -dll: cut, mncut = eq, mn
        rows[d] = (eq, mn, cut if cut is not None else eq, ntr[d], skipped[d], mncut if cut is not None else mn)
    return rows


def tdays(a, b):
    d, out = a, []
    while d < b:
        if d.weekday() < 5: out.append(d)
        d += timedelta(days=1)
    return out


ALL = tdays(date(2020, 1, 2), date(2026, 12, 14))


def combine(rows, i0, p, use_dll, horizon=120):
    bal = 0.0; level = -p['mll']; high = 0.0; best = 0.0; traded = 0
    for k, d in enumerate(ALL[i0:i0 + horizon]):
        r = rows.get(d)
        if r is None: continue
        pnl, mn, cut, n, _, mnc = r
        if bal + (mnc if use_dll else mn) <= level + 1e-9: return 'fail', k + 1
        day = cut if use_dll else pnl; bal += day; traded += n > 0; best = max(best, day); high = max(high, bal); level = min(0.0, high - p['mll'])
        if traded >= 2 and bal >= max(p['target'], best / 0.55): return 'pass', k + 1
    return ('open' if i0 + horizon <= len(ALL) else 'censored'), horizon


def xfa(rows, i0, p, path, use_dll, horizon=250):
    bal = 0.0; level = -p['mll']; high = 0.0; paid = 0.0; npay = 0; first = None; first_amt = None; wins = 0; since = 0.0; daysn = 0; bestw = 0.0
    for k, d in enumerate(ALL[i0:i0 + horizon]):
        r = rows.get(d)
        if r is None: continue
        pnl, mn, cut, n, _, mnc = r
        if bal + (mnc if use_dll else mn) <= level + 1e-9: return dict(end='breach', day=k + 1, paid=paid, npay=npay, first=first, first_amt=first_amt)
        day = cut if use_dll else pnl; bal += day; since += day; daysn += n > 0; wins += day >= 150; bestw = max(bestw, day)
        if npay == 0: high = max(high, bal); level = min(0.0, high - p['mll'])
        if path == 'standard': ok = wins >= 5 and (npay == 0 or since > 0); capv = p['std_cap']
        else: ok = daysn >= 3 and since > 0 and bestw <= 0.40 * since; capv = p['con_cap']
        amt = min(0.5 * bal, capv)
        if ok and amt >= 125:
            bal -= amt; paid += 0.9 * amt; npay += 1; first = first or k + 1; first_amt = first_amt or round(0.9 * amt, 2); level = 0.0; wins = 0; since = 0.0; daysn = 0; bestw = 0.0
    return dict(end='alive' if i0 + horizon <= len(ALL) else 'censored', day=horizon, paid=paid, npay=npay, first=first, first_amt=first_amt)


SEG = {'all': (date(2020, 1, 2), date(2026, 12, 14)), '2020-2023': (date(2020, 1, 2), date(2024, 1, 1)), '2024-2026': (date(2024, 1, 1), date(2026, 12, 14))}


def summ_c(res):
    res = [r for r in res if r[0] != 'censored']; n = len(res)
    if not n: return None
    c = lambda o, h=999: round(100 * sum(1 for x in res if x[0] == o and x[1] <= h) / n, 1)  # noqa: E731
    pd = [x[1] for x in res if x[0] == 'pass']
    return dict(n=n, pass_20=c('pass', 20), pass_40=c('pass', 40), pass_60=c('pass', 60), pass_120=c('pass'), fail=c('fail'), still_open=c('open'), median_days=statistics.median(pd) if pd else None)


def summ_x(res):
    res = [r for r in res if r['end'] != 'censored']; n = len(res)
    if not n: return None
    paid = sorted(r['paid'] for r in res); fa = [r['first_amt'] for r in res if r['first_amt']]
    return dict(n=n, breach=round(100 * sum(r['end'] == 'breach' for r in res) / n, 1), payout_pct=round(100 * sum(r['npay'] > 0 for r in res) / n, 1),
                first_day_median=statistics.median([r['first'] for r in res if r['first']] or [0]), first_amt_median=round(statistics.median(fa)) if fa else None,
                paid_median=round(paid[n // 2]), paid_mean=round(sum(paid) / n), payouts_median=statistics.median(r['npay'] for r in res))


def topstep():
    out = {}
    for k in ('CUR_FLAT', 'TP0.5_FLAT', 'TP0.75_FLAT', 'TP1.0_FLAT', 'TP1.5_FLAT'):
        if not ndir(k).exists(): continue
        T = futures_trades(k)
        for size, p in SIZES.items():
            for budget in p['budgets']:
                for stress in (False, True):
                    rows = day_rows(T, budget, p['cap'], p['dll'], stress); xr = day_rows(T, budget, p['xcap'], p['dll'], stress)
                    for use_dll in (False, True):
                        key = f"{k}|{size}|${budget}|{'DLL' if use_dll else 'noDLL'}|{'stress' if stress else 'base'}"; rec = dict(trades=sum(r[3] for r in rows.values()), skipped=sum(r[4] for r in rows.values()))
                        for s, (a, b) in SEG.items():
                            idx = [i for i, d in enumerate(ALL) if a <= d < b]
                            rec[f'combine|{s}'] = summ_c([combine(rows, i, p, use_dll) for i in idx])
                            for path in ('standard', 'consistency'): rec[f'xfa {path}|{s}'] = summ_x([xfa(xr, i, p, path, use_dll) for i in idx])
                        out[key] = rec
                        if size == '50K' and not stress: print(key, rec['trades'], 'skip', rec['skipped'], 'C', rec['combine|all'], 'X', rec['xfa standard|all'], flush=True)
    return out


if __name__ == '__main__':
    S = stats(); (H / 'STATS.json').write_text(json.dumps(S, indent=1, default=str), encoding='utf-8'); print('saved')   # Topstep part moved to topstep_all.py
