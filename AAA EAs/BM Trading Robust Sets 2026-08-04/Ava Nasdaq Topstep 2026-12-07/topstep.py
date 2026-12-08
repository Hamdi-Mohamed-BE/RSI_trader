"""Topstep replay of the native Ava ENQc1 ledgers (study.py), per bot and combined. Research only.
Rules / engine = `Topstep Futures Best 1-Step 2026-12-07/sim.py` (help.topstep.com, read 2026-12-07; combine + XFA functions imported unchanged).
Ledger -> MNQ: P&L per MNQ = (exit - entry) x side x $2 (the native NQ fills incl. real spread); 1R stop distance = |entry - initial SL| from the
tester journal (deal / order line at the entry second); native runs trade a FIXED 1 ENQc1 contract on a $50k test account (owner); MNQ commission $1.50 round turn (stress +1 tick per side = +$1.00).
Intraday equity marks every 5 minutes = adverse M1 extreme of the USTEC CFD bars (same moves, CFD basis removed by differencing from the entry
minute; ends 2026-11-27, later trades use their close only). Only the session-flat versions (flat before 15:10 CT) are simulated.
Risk approaches compared: $ risk per trade (contracts = floor(budget / stop $), 1 contract if <= 1.5 x budget, else skip) and FIXED 1 / 2 / 3 MNQ;
DLL on / off; XFA payout Standard / Consistency path, max payout vs keep-cushion (never withdraw below the MLL size).
Combined lanes: one MNQ position per account at a time per direction (Topstep nets per contract): a trade opposite an open one is skipped.
Starts = every weekday; Combine horizon 120 trading days, XFA 250.  python topstep.py -> TOPSTEP.json"""
import gzip, importlib.util, json, re, statistics, sys
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; B = H.parent
spec = importlib.util.spec_from_file_location('ts', B / 'Topstep Futures Best 1-Step 2026-12-07/sim.py'); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
sys.path.insert(0, str(B.parent / 'Calyx Research Pipeline')); import data_split  # noqa: E402
START, END = '2021-03-01', '2026-12-05'
BOTS = {'Nasdaq 5M DI OFF (flat 14:55 CT)': 'NAS_OFF_FLAT', 'Nasdaq 5M DI ON (flat 14:55 CT)': 'NAS_ON_FLAT', 'Overnight Bias ORB': 'ONB',
        'Morning Momentum': 'MOM', 'US100 Selective ORB V3': 'SELV3'}
COMBOS = {'ALL 4 (Nasdaq DI OFF)': ['NAS_OFF_FLAT', 'ONB', 'MOM', 'SELV3'], 'ALL 4 (Nasdaq DI ON)': ['NAS_ON_FLAT', 'ONB', 'MOM', 'SELV3'],
          'ONB + MOM': ['ONB', 'MOM'], 'Nasdaq DI ON + ONB + MOM': ['NAS_ON_FLAT', 'ONB', 'MOM']}
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731


def stops(d, T):
    j = gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'); out = {}
    for m in re.finditer(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)[^\n]*?(?:market|exchange) (buy|sell) (\d+(?:\.\d+)?) ENQc1[^\n]*?sl: ([\d.]+)', j):
        out.setdefault(m.group(1).replace('.', '-').replace(' ', 'T'), float(m.group(4)))
    return out


def ledger(key):
    d = H / 'native' / f'nw-ENQc1-{key}-all'; T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    sl = stops(d, T); out = []; miss = 0
    assert all(abs(t['volume'] - 1.0) < 1e-9 for t in T), 'not 1 contract'
    for t in T:
        side = 1 if t['side'] == 'Long' else -1; s = sl.get(t['open_time'])
        if s is None or abs(t['open_price'] - s) <= 0: miss += 1; stop = None
        else: stop = abs(t['open_price'] - s)
        pts = (t['close_price'] - t['open_price']) * side
        out.append(dict(key=key, op=ep(t['open_time']), cl=ep(t['close_time']), side=side, entry=t['open_price'], exit=t['close_price'], stop=stop, pts=pts,
                        r=pts / stop if stop else None, nq_usd=t['net_profit'], mnq_usd=pts * 2.0 - 1.50, comment=t.get('exit_comment', '')))
    med = statistics.median([x['stop'] for x in out if x['stop']] or [1.0])
    for x in out:
        if x['stop'] is None: x['stop'] = med; x['r'] = x['pts'] / med; x['stop_assumed'] = True
    return out, miss


_M = None


def marks(op, cl, side):
    global _M
    if _M is None:
        a = np.load(B / 'Index IBS Frequency Raw 2026-12-03/bars/USTEC_m1.npy', mmap_mode='r'); _M = (np.asarray(a[:, 0]).astype(np.int64), np.asarray(a[:, 2]), np.asarray(a[:, 3]), np.asarray(a[:, 4]))
    t, hi, lo, c = _M; i0 = np.searchsorted(t, op - op % 60, 'left'); i1 = np.searchsorted(t, cl, 'left')
    if i0 >= len(t) or t[i0] > op + 300 or i1 <= i0: return []
    base = c[max(i0 - 1, 0)]; out = []
    for k in range(i0, i1, 5):
        e = min(k + 5, i1); adv = (lo[k:e].min() - base) if side > 0 else (base - hi[k:e].max()); out.append((int(t[e - 1]) + 60, float(adv) * 2.0))
    return out


def lane(L):
    T = []
    for x in L:
        if S.blocked(x['op']): continue
        mk = [(a, f) for a, f in marks(x['op'], x['cl'], x['side']) if a < x['cl']]
        T.append(dict(ea=x['key'], sym='USTEC', op=x['op'], cl=x['cl'], day=S.tday(x['op']), unit=x['stop'] * 2.0, gross=(x['exit'] - x['entry']) * x['side'] * 2.0, marks=mk, side=x['side']))
    return T


def day_rows(T, budget, cap, dll, stress, fixed=None):
    """sim.day_rows + fixed contracts + no opposite MNQ positions (Topstep nets per contract)."""
    openl = []; ev = defaultdict(list); skipped = defaultdict(int); ntr = defaultdict(int); per = defaultdict(lambda: [0, 0.0]); opp = 0
    for r in T:
        openl = [o for o in openl if o[0] > r['op']]
        if any(o[2] != r['side'] for o in openl): skipped[r['day']] += 1; opp += 1; continue
        if fixed: n = fixed
        else:
            n = int(budget // r['unit'])
            if n == 0: n = 1 if r['unit'] <= 1.5 * budget else 0
        if n == 0 or sum(o[1] for o in openl) + n * 0.1 > cap + 1e-9: skipped[r['day']] += 1; continue
        openl.append((r['cl'], n * 0.1, r['side'])); cost = n * (1.50 + (1.00 if stress else 0.0)); prev = 0.0
        for t, f in r['marks']: ev[r['day']].append((t, n * f - prev)); prev = n * f
        final = n * r['gross'] - cost; ev[r['day']].append((r['cl'], final - prev)); ntr[r['day']] += 1; per[r['ea']][0] += 1; per[r['ea']][1] += final
    rows = {}
    for d, e in ev.items():
        e.sort(); eq = mn = 0.0; cut = mncut = None
        for t, x in e:
            eq += x; mn = min(mn, eq)
            if cut is None and eq <= -dll: cut = eq; mncut = mn
        rows[d] = (eq, mn, cut if cut is not None else eq, ntr[d], skipped[d], mncut if cut is not None else mn)
    return rows, {k: dict(trades=v[0], net=round(v[1])) for k, v in per.items()}, opp


def raw_stats(L, a, b):
    x = [r for r in L if ep(a + 'T00:00:00') <= r['op'] < ep(b + 'T00:00:00')]
    if not x: return dict(trades=0)
    months = (date.fromisoformat(b) - date.fromisoformat(a)).days / 30.4375; U = [r['mnq_usd'] for r in x]; R = [r['r'] for r in x]
    w = sum(v for v in U if v > 0); l = -sum(v for v in U if v < 0); eq = pk = dd = 0.0
    for v in sorted(x, key=lambda r: r['cl']): eq += v['mnq_usd']; pk = max(pk, eq); dd = max(dd, pk - eq)
    return dict(trades=len(x), per_month=round(len(x) / months, 1), per_day=round(len(x) / months / 21, 2), mnq_net_usd=round(sum(U)), mnq_usd_per_month=round(sum(U) / months),
                pf=round(w / l, 2) if l else None, win=round(100 * sum(v > 0 for v in U) / len(U), 1), mnq_closed_dd_usd=round(dd), r=round(sum(R), 1), avg_r=round(sum(R) / len(R), 3),
                median_stop_pts=round(statistics.median(r['stop'] for r in x), 1), median_stop_mnq_usd=round(2 * statistics.median(r['stop'] for r in x)),
                nq_native_net_usd=round(sum(r['nq_usd'] for r in x)), worst_trade_mnq=round(min(U)), best_trade_mnq=round(max(U)))


def main():
    sp = data_split.research_split(START, END)
    W = {'all': (START, END), 'dev': (sp['development']['start'], sp['development']['end_exclusive']), 'val': (sp['validation']['start'], sp['validation']['end_exclusive']),
         'oos': (sp['oos']['start'], sp['oos']['end_exclusive']), 'last12m': ('2025-12-05', END)}
    W.update({str(y): (f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END) for y in range(2021, 2027)})
    keys = ['NAS_OFF', 'NAS_ON', 'NAS_OFF_FLAT', 'NAS_ON_FLAT', 'ONB', 'MOM', 'SELV3']; L = {}; raw = {}
    for k in keys:
        L[k], miss = ledger(k); raw[k] = dict(stop_from_journal_missing=miss, **{w: raw_stats(L[k], a, b) for w, (a, b) in W.items()})
        print('RAW', k, raw[k]['all'], 'missing stops', miss, flush=True)
    S.ALL = S.tdays(START, '2026-11-27'); seg = {'all': (START, '2026-11-27'), 'dev': W['dev'], 'val': W['val'], 'oos': (W['oos'][0], '2026-11-27')}
    lanes = {k: lane(L[k]) for k in ['NAS_OFF_FLAT', 'NAS_ON_FLAT', 'ONB', 'MOM', 'SELV3']}
    groups = {name: lanes[k] for name, k in BOTS.items()}; groups.update({n: sorted(sum((lanes[k] for k in ks), []), key=lambda r: r['op']) for n, ks in COMBOS.items()})
    out = dict(raw=raw, split=sp, results={})
    for gname, T in groups.items():
        for size, p in [('50K', S.SIZES['50K'])]:   # owner 2026-12-07: "use 50k account"
            opts = [(f'{n} MNQ', 0, n) for n in (1, 2, 3, 5, 10)] + [(f'${b} risk', b, None) for b in (150, 200, 300, 400)]
            for label, budget, fixed in opts:
                for stress in (False, True):
                    rows, per, opp = day_rows(T, budget, p['cap'], p['dll'], stress, fixed); xrows, _, _ = day_rows(T, budget, p['xcap'], p['dll'], stress, fixed)
                    used = sum(r[3] for r in rows.values())
                    if not used: continue
                    for use_dll in (False, True):
                        rec = dict(trades=used, skipped=sum(r[4] for r in rows.values()), opposite_skips=opp, per_month=round(used / (len(S.ALL) / 21.0), 1), per_day=round(used / len(S.ALL), 2),
                                   per_ea=per, combine={}, xfa={})
                        for s, (a, b) in seg.items():
                            idx = S.seg_idx(a, b)
                            rec['combine'][s] = S.summ_c([S.combine(rows, i, p, use_dll) for i in idx])
                            for path in ('standard', 'consistency'):
                                rec['xfa'][f'{path}|{s}'] = S.summ_x([S.xfa(xrows, i, p, path, use_dll) for i in idx])
                                rec['xfa'][f'{path}-keep|{s}'] = S.summ_x([S.xfa(xrows, i, p, path, use_dll, keep=p['mll']) for i in idx])
                        out['results'][f"{gname}|{size}|{label}|{'DLL' if use_dll else 'noDLL'}|{'stress' if stress else 'base'}"] = rec
            print('DONE', gname, flush=True)
    (H / 'TOPSTEP.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8'); print('WROTE', flush=True)


if __name__ == '__main__':
    main()
