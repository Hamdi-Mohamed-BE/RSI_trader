"""Owner 2026-12-06: "A second-account option: wrap Range Breakout gold or Noise Band US100 with the guard and a one-trade-a-day rule. Run it as a separate
account next to Best 1-Step, without the Nasdaq EAs on that account. let's try this". Research sim BEFORE any build (in-sample replay, frozen ledgers).
A = Best 1-Step as built (INPUTS-NEWNF, all trades) at 0.5% on FTMO 1-Step. B = one EA, max 1 new trade per FTMO day, at 0.5 / 0.75 / 1 / 1.5 / 2%.
Engine = Single EA 2pct Scan attempt() (no guard model: closed + 5-min floating marks, FTMO 1-Step rules). Both accounts start the same weekday;
MC 2,000 paths draw the SAME 28-day blocks for A and B (keeps their correlation). Run: uv run --with numpy python twoacct.py"""
import importlib.util, json, random, statistics
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('scan', B / 'Single EA 2pct Scan 2026-12-05/scan.py'); S = importlib.util.module_from_spec(s); s.loader.exec_module(S)
RISKS_B = (0.005, 0.0075, 0.01, 0.015, 0.02); RA = 0.005
W = dict(all=('2021-10-07', '2026-10-06'), dev=('2021-10-07', '2023-10-06'), val=('2023-10-06', '2024-10-06'), oos=('2024-10-06', '2026-10-06'), last_year=('2025-10-06', '2026-10-06'))


def rows_all(cs, meta, mids):
    """day rows with NO one-trade-a-day filter (profile A)."""
    keep = S.day_rows.__globals__['np']
    orig = list(cs); seen = {}
    # reuse day_rows by giving every trade a unique 'day': simplest is to monkeypatch the filter off
    return S.day_rows(orig, meta, mids, ) if False else _rows(orig, meta, mids)


def _rows(cs, meta, mids):
    t1 = meta['year_end_exclusive_epoch']; nd = len(mids) - 1; T, dE, dC, cnt = [], [], [], []
    for c in cs:
        cl = c['cl'] if c['cl'] is not None else t1 - 1; ur = c['unit_risk']; ec = c['entry_unit_cost']; R = (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / ur; prev = ec / ur
        T.append(c['op']); dE.append(prev); dC.append(0.0); cnt.append(0)
        for mk in c['marks']:
            if mk[0] >= cl: break
            v = (mk[1] + ec) / ur; T.append(mk[0]); dE.append(v - prev); dC.append(0.0); cnt.append(0); prev = v
        T.append(cl); dE.append(R - prev); dC.append(R); cnt.append(1)
    o = np.argsort(np.array(T), kind='stable'); T = np.array(T)[o]; E = np.cumsum(np.array(dE)[o]); C = np.cumsum(np.array(dC)[o]); cnt = np.array(cnt)[o]
    di = np.searchsorted(mids, T, 'right') - 1; rows = []; e_prev = c_prev = 0.0; j = 0
    for d in range(nd):
        k = j
        while k < len(T) and di[k] == d: k += 1
        if k > j: mn = min(e_prev, float(E[j:k].min())); e1, c1 = float(E[k - 1]), float(C[k - 1]); ntr = int(cnt[j:k].sum())
        else: mn, e1, c1, ntr = e_prev, e_prev, c_prev, 0
        rows.append((c1 - c_prev, e_prev - c_prev, mn - c_prev, e1 - c1, ntr)); e_prev, c_prev, j = e1, c1, k
    return rows


def main():
    meta, L = S.lanes(); d0 = date.fromisoformat(meta['window'][0]); nd = (date.fromisoformat(meta['window'][1]) - d0).days
    mids = np.array([S.prague_midnight(d0 + timedelta(days=i)) for i in range(nd + 1)]); dates = [(d0 + timedelta(days=i)).isoformat() for i in range(nd)]
    prof = json.loads((B / 'Best 1-Step Add Relative Strength 2026-12-05/INPUTS-NEWNF.json').read_text(encoding='utf-8'))
    RA_rows = _rows(prof['candidates'], meta, mids)
    cand = {'Range Breakout gold': L['calyx-range-breakout|XAUUSD'][1], 'Noise Band US100': L['noise-band-ustec|USTEC'][1]}
    RB = {k: S.day_rows(v, meta, mids)[0] for k, v in cand.items()}
    starts = [i for i in range(nd) if (d0 + timedelta(days=i)).weekday() < 5]
    rnd = random.Random(20261206); nb = nd // 28; blocks = [[rnd.randrange(nb) for _ in range(14)] for _ in range(2000)]
    path = lambda rows, bl: [r for q in bl for r in rows[q * 28:(q + 1) * 28]][:365]  # noqa: E731
    A_h = {s0: S.attempt(RA_rows, s0, '1S', RA) for s0 in starts}; A_mc = [S.attempt(path(RA_rows, bl), 0, '1S', RA) for bl in blocks]
    corr = {}
    out = dict(A_alone=summ([(A_h[s0], None) for s0 in starts], starts, nd, dates, single=True), A_alone_mc=summ([(a, None) for a in A_mc], None, 365, None, single=True))
    for name, rows in RB.items():
        da = [r[0] for r in RA_rows]; db = [r[0] for r in rows]; corr[name] = round(float(np.corrcoef(da, db)[0, 1]), 3)
        for f in RISKS_B:
            B_h = {s0: S.attempt(rows, s0, '1S', f) for s0 in starts}; B_mc = [S.attempt(path(rows, bl), 0, '1S', f) for bl in blocks]
            k = f'{name} @ {f * 100:g}%'
            out[k] = dict(B_alone_mc=summ([(b, None) for b in B_mc], None, 365, None, single=True),
                          pair_mc=summ(list(zip(A_mc, B_mc)), None, 365, None), pair_hist=summ([(A_h[s0], B_h[s0]) for s0 in starts], starts, nd, dates))
            m = out[k]['pair_mc']; print(k, 'MC >=1 pass <=30/60/90', m['any_30'], m['any_60'], m['any_90'], 'both breach 60', m['both_fail_60'], '| B alone 60', out[k]['B_alone_mc']['pass_60'], flush=True)
    out['daily_corr_with_A'] = corr
    (H / 'TWOACCT.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print('A alone MC', out['A_alone_mc']); print('corr', corr)


def summ(pairs, starts, nd, dates, single=False):
    """pairs of (A result, B result); result = ('pass'|'breach'|'open', days)."""
    ok = lambda r, N: r is not None and r[0] == 'pass' and r[1] <= N  # noqa: E731
    bad = lambda r, N: r is not None and r[0] == 'breach' and r[1] <= N  # noqa: E731
    res = {}
    wins = W if starts is not None else {'mc': None}
    for w, rng in wins.items():
        idx = range(len(pairs)) if rng is None else [i for i, s0 in enumerate(starts) if rng[0] <= dates[s0] < rng[1]]
        o = {}
        for N in (30, 60, 90, 180):
            el = [pairs[i] for i in idx if starts is None or nd - starts[i] >= N]
            if not el: continue
            if single:
                o[f'pass_{N}'] = round(100 * sum(ok(a, N) for a, _ in el) / len(el), 1); o[f'fail_{N}'] = round(100 * sum(bad(a, N) for a, _ in el) / len(el), 1)
            else:
                o[f'any_{N}'] = round(100 * sum(ok(a, N) or ok(b, N) for a, b in el) / len(el), 1); o[f'both_{N}'] = round(100 * sum(ok(a, N) and ok(b, N) for a, b in el) / len(el), 1)
                o[f'both_fail_{N}'] = round(100 * sum(bad(a, N) and bad(b, N) for a, b in el) / len(el), 1)
                o[f'A_{N}'] = round(100 * sum(ok(a, N) for a, _ in el) / len(el), 1); o[f'B_{N}'] = round(100 * sum(ok(b, N) for _, b in el) / len(el), 1)
        res[w] = o
    return res if starts is not None else res['mc']


if __name__ == '__main__':
    main()
