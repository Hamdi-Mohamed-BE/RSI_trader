"""Owner 2026-12-07: "now do the same for the gold bots on Ava" + "compare it to iq capital rules too" + "both gold and nasdaq". Research only.
Replay of the native Ava ledgers (1 contract, $50k, Model 1): gold = this folder (GCEc1), Nasdaq = `Ava Nasdaq Topstep 2026-12-07/native` (ENQc1).
Micros: MGC = GC points x $10, commission $2.00 round turn (stress +1 tick/side = +$2.00); MNQ = NQ points x $2, $1.50 (stress +$1.00).
1R = |entry - initial SL| from the tester journal (order line at / before the fill). Intraday marks every 5 minutes = adverse M1 extreme of the CFD bars
(XAUUSD / USTEC; basis removed by differencing from the bar before entry; bars end 2026-11-27). Positions still open at the firm's flat time are closed
there at the CFD close (gold EAs hold overnight natively; the Nasdaq lanes are the session-flat versions).

TOPSTEP 50K = `Topstep Futures Best 1-Step 2026-12-07/sim.py` rules (help.topstep.com 2026-12-07): target $3k, MLL $2k EOD trailing, INTRADAY touch fails, locks at
start; best day < 55% of profit; >= 2 days; optional DLL $1k; flat 15:10 CT, no entries 15:08-17:00 CT; 5 minis; XFA 2 minis (assumed tier), MLL -> $0 after
the first payout, Standard (5 x $150 days) cap $2k / Consistency (3 days, <= 40%) cap $3k, 50% of balance, 90%.
IQ CAPITAL 50K (support.iqcapital.io, read 2026-12-07; articles 14964304, 14964929, 16087436, 16088276, 16087696, 16088278, 18320032, 15005697, 15001521,
14941827, 15002105; homepage: "End-of-day drawdown in all plans. No intraday traps."): $3k target, $2k EOD drawdown (breach checked on the END-OF-DAY balance
only), all positions closed 16:45 NY (= 15:45 CT; entries blocked 15:43-17:00 CT here), 5 minis / 50 micros, inactivity = no trade for 8 calendar days
(NOT a fail here: counted as 'needs a manual micro trade'), news allowed, own EAs with source allowed, no hedging.
  CORE:     no DLL, no consistency; max position loss 1% ($500) challenge / 0.5% ($250) funded: position closed (soft), 3rd time = account closed.
  CORE-DLL: DLL $1,000 (positions closed, locked for the day; accounts bought from 2026-11-09), no consistency in the challenge.
  Core / Core-DLL funded: 30% consistency (best day since the last reward <= 30% of profit since then), reward after 10 active days, max 50% of profit,
            caps $1,500 (1-2) / $2,000 (3-4) / $2,500 (5+), $25,000 per account, 90%.
  RAPID:    challenge 40% consistency, no DLL; funded 3D: reward every 3 trading days, 40% consistency, cap $2,000, 5 rewards then closed, 80%.
  FLEX:     challenge DLL $1,300, 50% consistency; funded DLL $1,300, reward after 5 days of >= $250 profit, 50% of profit, caps $1,000 / 1,250 / 1,500 /
            1,750 / 2,000, 5 rewards then closed, 90%.
  ASSUMED (not stated on the official pages): before the first reward the drawdown trails the EOD high and stops at the start balance (as Topstep); after it,
  fixed at the start balance (stated). Rapid reward amount = all profit above the keep level (no 50% rule found). Flex DLL modelled like Core-DLL.
Sizing: fixed 1 / 2 / 3 micros, or $ risk (floor(budget / stop $), 1 micro if <= 1.5x budget, else skip). Same-symbol opposite trades skipped (netting).
Payout policy: MAX (take the allowed amount) and KEEP (never below $2,000 of balance). Starts every weekday; challenge 120 trading days, funded 250.
uv run --with numpy --with tzdata python props.py -> PROPS.json"""
import gzip, json, re, statistics, sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from multiprocessing import Pool
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent; CT = ZoneInfo('America/Chicago'); NAS = B / 'Ava Nasdaq Topstep 2026-12-07'
MARK_END = '2026-11-27'
SYM = {'GCEc1': dict(mult=10.0, comm=2.00, stress=2.00, bars=B / 'Gold Breakout QL Optimization 2026-12-03/bars/XAUUSD_m1.npy', dir=H / 'native'),
       'ENQc1': dict(mult=2.0, comm=1.50, stress=1.00, bars=B / 'Index IBS Frequency Raw 2026-12-03/bars/USTEC_m1.npy', dir=NAS / 'native')}
GOLD = {'EMA3': 'EMA3', '3 Way Gold (breakout)': '3WG', 'XAU RSI VWAP': 'RSIVWAP', 'Asia Breakout': 'ASIA', 'Gold Breakout QL A': 'GBQL'}
NASB = {'Nasdaq 5M DI ON (flat)': 'NAS_ON_FLAT', 'Nasdaq 5M DI OFF (flat)': 'NAS_OFF_FLAT', 'Overnight Bias ORB': 'ONB', 'Morning Momentum': 'MOM'}
LANE = {**{v: 'GCEc1' for v in GOLD.values()}, **{v: 'ENQc1' for v in NASB.values()}, 'SELV3': 'ENQc1'}
COMBOS = {'Gold all 5': list(GOLD.values()), 'Gold EMA3 + Asia + GBQL (post hoc)': ['EMA3', 'ASIA', 'GBQL'],
          'ONB + MOM': ['ONB', 'MOM'], 'Nasdaq DI ON + ONB + MOM': ['NAS_ON_FLAT', 'ONB', 'MOM'],
          'ONB + MOM + GBQL': ['ONB', 'MOM', 'GBQL'], 'ONB + MOM + Gold all 5': ['ONB', 'MOM'] + list(GOLD.values())}
START = {'GCEc1': '2024-03-01', 'ENQc1': '2021-03-01'}
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731


def tday(e):
    t = datetime.fromtimestamp(e, CT); d = t.date() if t.hour < 17 else t.date() + timedelta(days=1)
    while d.weekday() >= 5: d += timedelta(days=1)
    return d


def tdays(a, b):
    d, e = date.fromisoformat(a), date.fromisoformat(b); out = []
    while d < e:
        if d.weekday() < 5: out.append(d)
        d += timedelta(days=1)
    return out


FIRM = {'topstep': dict(flat=(15, 10), block=(15, 8)), 'iq': dict(flat=(15, 45), block=(15, 43))}


def blocked(e, f):
    t = datetime.fromtimestamp(e, CT); m = t.hour * 60 + t.minute; b = f['block'][0] * 60 + f['block'][1]
    return b <= m < 17 * 60 or t.weekday() == 5 or (t.weekday() == 6 and m < 17 * 60) or (t.weekday() == 4 and m >= b)


def flat_epoch(d, f): return datetime(d.year, d.month, d.day, *f['flat'], tzinfo=CT).timestamp()


# ---------- ledgers ----------
def ledger(key):
    sym = LANE[key]; s = SYM[sym]; d = s['dir'] / f'nw-{sym}-{key}-all'
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    assert all(abs(t['volume'] - 1.0) < 1e-9 for t in T), (key, 'not 1 contract')
    j = gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace')
    pat = r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)[^\n]*?(?:market|exchange|buy stop|sell stop|buy limit|sell limit) (?:buy |sell )?\d+(?:\.\d+)? ' + sym + r'[^\n]*?sl: ([\d.]+)'
    sl = sorted((ep(m.group(1).replace('.', '-').replace(' ', 'T')), float(m.group(2))) for m in re.finditer(pat, j) if 'modify' not in m.group(0) and 'CTrade' not in m.group(0))
    st = np.array([x[0] for x in sl]) if sl else np.array([0]); out = []; miss = 0
    for t in T:
        side = 1 if t['side'] == 'Long' else -1; o = ep(t['open_time']); i = np.searchsorted(st, o, 'right') - 1; stop = None
        if sl and i >= 0 and o - sl[i][0] <= 86400 * 3 and abs(t['open_price'] - sl[i][1]) > 0: stop = abs(t['open_price'] - sl[i][1])
        if stop is None: miss += 1
        pts = (t['close_price'] - t['open_price']) * side
        out.append(dict(key=key, sym=sym, op=o, cl=ep(t['close_time']), side=side, entry=t['open_price'], exit=t['close_price'], stop=stop, pts=pts,
                        usd=pts * s['mult'] - s['comm'], native=t['net_profit']))
    med = statistics.median([x['stop'] for x in out if x['stop']] or [1.0])
    for x in out:
        if x['stop'] is None: x['stop'] = med; x['assumed'] = True
        x['r'] = x['pts'] / x['stop']
    return out, miss


_BARS = {}


def bars(sym):
    if sym not in _BARS:
        a = np.load(SYM[sym]['bars'], mmap_mode='r'); _BARS[sym] = (np.asarray(a[:, 0]).astype(np.int64), np.asarray(a[:, 2]), np.asarray(a[:, 3]), np.asarray(a[:, 4]))
    return _BARS[sym]


def lane(L, f):
    """Firm-specific lane: entries in the blocked window dropped; positions open at the flat time closed at the CFD close (difference from entry)."""
    out = []; forced = drop = 0
    for x in L:
        if blocked(x['op'], f): drop += 1; continue
        m = SYM[x['sym']]['mult']; t, hi, lo, c = bars(x['sym']); d = tday(x['op']); fl = flat_epoch(d, f)
        i0 = np.searchsorted(t, x['op'] - x['op'] % 60, 'left'); end = min(x['cl'], fl); i1 = np.searchsorted(t, end, 'left')
        ok = i0 < len(t) and t[i0] <= x['op'] + 300 and i1 > i0
        marks = []
        if ok:
            base = c[max(i0 - 1, 0)]
            for k in range(i0, i1, 5):
                e = min(k + 5, i1); adv = (lo[k:e].min() - base) if x['side'] > 0 else (base - hi[k:e].max()); marks.append((int(t[e - 1]) + 60, float(adv) * m))
        if x['cl'] <= fl: cl, gross = x['cl'], x['pts'] * m
        else:
            if not ok: drop += 1; continue
            cl = fl; gross = float((c[i1 - 1] - c[max(i0 - 1, 0)]) * x['side']) * m; forced += 1
        out.append(dict(ea=x['key'], sym=x['sym'], op=x['op'], cl=cl, day=d, unit=x['stop'] * m, gross=gross, side=x['side'], comm=SYM[x['sym']]['comm'],
                        st=SYM[x['sym']]['stress'], marks=[(a, v) for a, v in marks if a < cl]))
    return out, forced, drop


def day_rows(T, budget, cap, dll, stress, fixed=None, mpl=None):
    """per day: (pnl, min eq, pnl with DLL cut, trades, skipped, min eq until cut, position-loss strikes)."""
    openl = []; ev = defaultdict(list); sk = defaultdict(int); ntr = defaultdict(int); strikes = defaultdict(int); per = defaultdict(lambda: [0, 0.0])
    for r in T:
        openl = [o for o in openl if o[0] > r['op']]
        if any(o[2] != r['side'] and o[3] == r['sym'] for o in openl): sk[r['day']] += 1; continue
        if fixed: n = fixed
        else:
            n = int(budget // r['unit'])
            if n == 0: n = 1 if r['unit'] <= 1.5 * budget else 0
        if n == 0 or sum(o[1] for o in openl) + n * 0.1 > cap + 1e-9: sk[r['day']] += 1; continue
        cost = n * (r['comm'] + (r['st'] if stress else 0.0)); prev = 0.0; cl = r['cl']; final = n * r['gross'] - cost
        for t, v in r['marks']:
            if mpl and n * v <= -mpl: final = n * v - cost; cl = t; strikes[r['day']] += 1; break
            ev[r['day']].append((t, n * v - prev)); prev = n * v
        else:
            if mpl and final + cost <= -mpl: strikes[r['day']] += 1
        openl.append((cl, n * 0.1, r['side'], r['sym'])); ev[r['day']].append((cl, final - prev)); ntr[r['day']] += 1; per[r['ea']][0] += 1; per[r['ea']][1] += final
    rows = {}
    for d in set(ev) | set(sk):
        e = sorted(ev.get(d, [])); eq = mn = 0.0; cut = mncut = None
        for t, x in e:
            eq += x; mn = min(mn, eq)
            if dll and cut is None and eq <= -dll: cut = eq; mncut = mn
        rows[d] = (eq, mn, cut if cut is not None else eq, ntr[d], sk[d], mncut if cut is not None else mn, strikes[d])
    return rows, {k: dict(trades=v[0], net=round(v[1])) for k, v in per.items()}


# ---------- engines ----------
def challenge(rows, ALL, i0, target, mll, use_dll, cons, min_days, intraday, inactive=None, max_strikes=None, horizon=120):
    bal = 0.0; level = -mll; high = 0.0; best = 0.0; traded = 0; strikes = 0; last = ALL[i0]; gap = False
    for k, d in enumerate(ALL[i0:i0 + horizon]):
        r = rows.get(d)
        if r is not None:
            pnl, mn, cut, n, _, mnc, stk = r
            day = cut if use_dll else pnl
            if intraday and bal + (mnc if use_dll else mn) <= level + 1e-9: return 'fail', k + 1, gap
            if not intraday and bal + day <= level + 1e-9: return 'fail', k + 1, gap
            strikes += stk
            if max_strikes and strikes >= max_strikes: return 'fail', k + 1, gap
            bal += day; traded += n > 0; best = max(best, day); high = max(high, bal); level = min(0.0, high - mll)
            if n > 0: last = d
            if traded >= min_days and bal >= target and (cons is None or best <= cons * bal): return 'pass', k + 1, gap
        if inactive and (d - last).days > inactive: gap = True; last = d   # one manual micro trade needed (not a fail)
    return ('open' if i0 + horizon <= len(ALL) else 'censored'), horizon, gap


IQCAP = {'core': [1500, 1500, 2000, 2000, 2500], 'flex': [1000, 1250, 1500, 1750, 2000]}


def funded(rows, ALL, i0, plan, use_dll, keep, horizon=250):
    """plan: topstep_std | topstep_con | iq_core | iq_rapid | iq_flex."""
    iq = plan.startswith('iq'); mll = 2000.0; bal = 0.0; level = -mll; high = 0.0; paid = 0.0; gpaid = 0.0; npay = 0; first = None
    wins = 0; since = 0.0; daysn = 0; bestw = 0.0; elapsed = 0; strikes = 0; last = ALL[i0]; gap = False
    for k, d in enumerate(ALL[i0:i0 + horizon]):
        r = rows.get(d); elapsed += 1
        if r is not None:
            pnl, mn, cut, n, _, mnc, stk = r
            day = cut if use_dll else pnl
            if (not iq) and bal + (mnc if use_dll else mn) <= level + 1e-9: return dict(end='breach', day=k + 1, paid=paid, npay=npay, first=first, gap=gap)
            if iq and bal + day <= level + 1e-9: return dict(end='breach', day=k + 1, paid=paid, npay=npay, first=first, gap=gap)
            strikes += stk
            if plan == 'iq_core_mpl' and strikes >= 3: return dict(end='breach', day=k + 1, paid=paid, npay=npay, first=first, gap=gap)
            bal += day; since += day; daysn += n > 0; bestw = max(bestw, day)
            if n > 0: last = d
            if day >= (250 if plan == 'iq_flex' else 150): wins += 1
            if npay == 0: high = max(high, bal); level = min(0.0, high - mll)
        if iq and (d - last).days > 8: gap = True; last = d   # manual micro trade needed (not a breach)
        if plan == 'topstep_std': ok = wins >= 5 and (npay == 0 or since > 0); amt = min(0.5 * bal, 2000, bal - keep); split = 0.9; mina = 125
        elif plan == 'topstep_con': ok = daysn >= 3 and since > 0 and bestw <= 0.40 * since; amt = min(0.5 * bal, 3000, bal - keep); split = 0.9; mina = 125
        elif plan.startswith('iq_core'):
            ok = daysn >= 10 and since > 0 and bestw <= 0.30 * since; amt = min(0.5 * bal, IQCAP['core'][min(npay, 4)], 25000 - gpaid, bal - keep); split = 0.9; mina = 100
        elif plan == 'iq_rapid': ok = elapsed >= 3 and since > 0 and bestw <= 0.40 * since; amt = min(bal - keep, 2000); split = 0.8; mina = 100
        else: ok = wins >= 5; amt = min(0.5 * bal, IQCAP['flex'][min(npay, 4)], bal - keep); split = 0.9; mina = 100
        if ok and amt >= mina:
            bal -= amt; paid += split * amt; gpaid += amt; npay += 1; first = first or k + 1; level = 0.0
            wins = 0; since = 0.0; daysn = 0; bestw = 0.0; elapsed = 0
            if plan in ('iq_rapid', 'iq_flex') and npay >= 5: return dict(end='closed_5_payouts', day=k + 1, paid=paid, npay=npay, first=first, gap=gap)
            if plan.startswith('iq_core') and gpaid >= 25000 - 1e-6: return dict(end='closed_25k', day=k + 1, paid=paid, npay=npay, first=first, gap=gap)
    return dict(end='alive' if i0 + horizon <= len(ALL) else 'censored', day=horizon, paid=paid, npay=npay, first=first, gap=gap)


def summ_c(res):
    res = [r for r in res if r[0] != 'censored']; n = len(res)
    if not n: return None
    c = lambda o, h=999: round(100 * sum(1 for x in res if x[0] == o and x[1] <= h) / n, 1)  # noqa: E731
    pd = [x[1] for x in res if x[0] == 'pass']
    return dict(n=n, pass_20=c('pass', 20), pass_40=c('pass', 40), pass_60=c('pass', 60), pass_120=c('pass'), fail=c('fail'), open=c('open'), needs_manual_trade_pct=round(100 * sum(x[2] for x in res) / n, 1),
                median_days_pass=statistics.median(pd) if pd else None)


def summ_f(res):
    res = [r for r in res if r['end'] != 'censored']; n = len(res)
    if not n: return None
    paid = sorted(r['paid'] for r in res)
    return dict(n=n, breach=round(100 * sum(r['end'] == 'breach' for r in res) / n, 1), needs_manual_trade_pct=round(100 * sum(r['gap'] for r in res) / n, 1),
                closed_max=round(100 * sum(r['end'].startswith('closed') for r in res) / n, 1), any_payout=round(100 * sum(r['npay'] > 0 for r in res) / n, 1),
                median_paid=round(paid[n // 2]), mean_paid=round(sum(paid) / n), p10=round(paid[n // 10]), p90=round(paid[(9 * n) // 10]),
                median_first_day=statistics.median([r['first'] for r in res if r['first']] or [0]))


# challenge plans: name -> (firm, kwargs, funded plan, funded dll, funded mpl)
PLANS = {'Topstep 50K': ('topstep', dict(target=3000, mll=2000, use_dll=False, cons=0.55, min_days=2, intraday=True), [('topstep_std', False), ('topstep_con', False)], None, None, 5, 2),
         'Topstep 50K + DLL': ('topstep', dict(target=3000, mll=2000, use_dll=True, cons=0.55, min_days=2, intraday=True), [('topstep_std', True), ('topstep_con', True)], 1000, None, 5, 2),
         'IQ Core': ('iq', dict(target=3000, mll=2000, use_dll=False, cons=None, min_days=1, intraday=False, inactive=8, max_strikes=3), [('iq_core_mpl', False)], None, (500, 250), 5, 5),
         'IQ Core-DLL': ('iq', dict(target=3000, mll=2000, use_dll=True, cons=None, min_days=1, intraday=False, inactive=8), [('iq_core', True)], 1000, None, 5, 5),
         'IQ Rapid': ('iq', dict(target=3000, mll=2000, use_dll=False, cons=0.40, min_days=1, intraday=False, inactive=8), [('iq_rapid', False)], None, None, 5, 5),
         'IQ Flex': ('iq', dict(target=3000, mll=2000, use_dll=True, cons=0.50, min_days=1, intraday=False, inactive=8), [('iq_flex', True)], 1300, None, 5, 5)}
OPTS = [('1 micro', 0, 1), ('2 micros', 0, 2), ('3 micros', 0, 3), ('$200 risk', 200, None), ('$300 risk', 300, None), ('$400 risk', 400, None)]


def run_group(args):
    gname, keys = args; L = {k: ledger(k)[0] for k in keys}
    start = max(START[LANE[k]] for k in keys); ALL = tdays(start, MARK_END)
    segs = {'all': (start, MARK_END), 'since 2024-03': ('2024-03-01', MARK_END), '2025+ starts': ('2025-01-01', MARK_END)}
    idx = {s: [i for i, d in enumerate(ALL) if date.fromisoformat(a) <= d < date.fromisoformat(b)] for s, (a, b) in segs.items()}
    if start == '2024-03-01': idx.pop('since 2024-03')
    out = {}; info = {}
    for firm, f in FIRM.items():
        T = []; fc = dr = 0
        for k in keys:
            ln, a, b = lane(L[k], f); T += ln; fc += a; dr += b
        T.sort(key=lambda r: r['op']); info[firm] = dict(trades=len(T), forced_flat=fc, dropped=dr)
        for pname, (pf, ck, fplans, fdll, mpl, cap, xcap) in PLANS.items():
            if pf != firm: continue
            for label, budget, fixed in OPTS:
                for stress in (False, True):
                    rows, per = day_rows(T, budget, cap, ck.get('use_dll') and (1000 if pname != 'IQ Flex' else 1300), stress, fixed, mpl[0] if mpl else None)
                    used = sum(r[3] for r in rows.values())
                    if not used: continue
                    xrows, _ = day_rows(T, budget, xcap, fdll, stress, fixed, mpl[1] if mpl else None)
                    rec = dict(trades=used, per_month=round(used / (len(ALL) / 21.0), 1), per_day=round(used / len(ALL), 2), per_ea=per, challenge={}, funded={})
                    for s, ix in idx.items():
                        rec['challenge'][s] = summ_c([challenge(rows, ALL, i, **ck) for i in ix])
                        for fp, fu in fplans:
                            for kname, keep in (('max', 0.0), ('keep', 2000.0)):
                                rec['funded'][f'{fp}-{kname}|{s}'] = summ_f([funded(xrows, ALL, i, fp, fu, keep) for i in ix])
                    out[f"{pname}|{label}|{'stress' if stress else 'base'}"] = rec
    print('DONE', gname, flush=True)
    return gname, dict(keys=keys, start=start, lanes=info, results=out)


def raw_stats(L, a, b):
    x = [r for r in L if ep(a + 'T00:00:00') <= r['op'] < ep(b + 'T00:00:00')]
    if not x: return dict(trades=0)
    months = (date.fromisoformat(b) - date.fromisoformat(a)).days / 30.4375; U = [r['usd'] for r in x]; R = [r['r'] for r in x]
    w = sum(v for v in U if v > 0); lo = -sum(v for v in U if v < 0); eq = pk = dd = 0.0
    for v in sorted(x, key=lambda r: r['cl']): eq += v['usd']; pk = max(pk, eq); dd = max(dd, pk - eq)
    m = SYM[x[0]['sym']]['mult']
    return dict(trades=len(x), per_month=round(len(x) / months, 1), per_day=round(len(x) / months / 21, 2), micro_net=round(sum(U)), micro_per_month=round(sum(U) / months),
                pf=round(w / lo, 2) if lo else None, win=round(100 * sum(v > 0 for v in U) / len(U), 1), micro_closed_dd=round(dd), r=round(sum(R), 1), avg_r=round(sum(R) / len(R), 3),
                median_stop_pts=round(statistics.median(r['stop'] for r in x), 1), median_stop_micro=round(m * statistics.median(r['stop'] for r in x)),
                native_full_net=round(sum(r['native'] for r in x)), worst_trade=round(min(U)), best_trade=round(max(U)),
                median_hold_h=round(statistics.median((r['cl'] - r['op']) / 3600 for r in x), 1), overnight_pct=round(100 * sum(tday(r['op']) != tday(r['cl']) for r in x) / len(x), 1))


def main():
    END = '2026-12-05'; raw = {}
    for k in GOLD.values():
        L, miss = ledger(k); a = START['GCEc1']
        W = {'all': (a, END), 'last12m': ('2025-12-05', END), '2024': (a, '2025-01-01'), '2025': ('2025-01-01', '2026-01-01'), '2026': ('2026-01-01', END)}
        raw[k] = dict(stop_missing=miss, **{w: raw_stats(L, x, y) for w, (x, y) in W.items()}); print('RAW', k, raw[k]['all'], 'missing', miss, flush=True)
    groups = [(n, [k]) for n, k in {**GOLD, **NASB}.items()] + list(COMBOS.items())
    with Pool(6) as p: res = dict(p.map(run_group, groups))
    (H / 'PROPS.json').write_text(json.dumps(dict(raw=raw, groups=res), indent=1, default=str), encoding='utf-8'); print('WROTE', flush=True)


if __name__ == '__main__':
    main()
