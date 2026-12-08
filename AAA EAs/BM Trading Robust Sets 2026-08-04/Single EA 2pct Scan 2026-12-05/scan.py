"""Owner 2026-12-05: "if we risk 2% and one trade a day find the best EA with best and fastest pass rate (good pass rate for last year at least and okay
pass rate over all)". Research only, replay of existing ledgers (no new backtests), in-sample: the EA is CHOSEN on the same history it is scored on.
Pool: Full EA stream (Prop Portfolio Selection INPUTS-FULL, 29 lanes, NO weekend flat) + newer lanes: current Best 1-Step lanes (Nasdaq 5M REPLACE ATR6
replaces the Full EA Nasdaq; ONB, Morning Momentum, Gold Breakout QL A, UK100 Monday; weekend flat applied), Relative Strength, Noise Area (assumed band stop),
Noise Band USTEC, Turnaround Tuesday (USTEC/US30/DE30), Range Breakout gold (CRB), IBS trail lanes, Gold Breakout QL C raw. Window 2021-10-07 -> 2026-10-06.
Rule: max ONE new trade per EA per FTMO day (Prague midnight); later entries that day are skipped. Risk 2% of the start balance per 1R (fixed, no compounding),
floating marks every 5 min, costs as recorded.
FTMO 1-Step: +10%, daily loss 3% of the day-start balance (equity incl. floating), max loss 10% trailing the EOD balance (locked at the start), best day <= 50%
of the profit when passing. FTMO 2-Step: +10% then +5% (fresh balance), >= 4 trading days per phase, daily 5%, static 10%.
Starts: every weekday; attempt runs until pass / breach / data end (a start is counted in a <= N d metric only if N days of data follow it).
MC: 2,000 paths of 28-day blocks of the EA's own day rows, 365 days. Run: uv run --with numpy python scan.py"""
import json, random, statistics
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; MF = B / 'Multi Firm Funded 2026-11-17'
RISK = 0.02
# later sources win per lane; the Best 1-Step + RS file is LAST so its full-risk Nasdaq 5M lane (N75 files scale Nasdaq P&L x0.75) and current lanes are used
SRC = [B / 'Prop Portfolio Selection 2026-11-03/INPUTS-FULL.json', B / 'Best 1-Step Add Noise Area 2026-12-05/INPUTS-NA.json', MF / 'INPUTS_N75_NBTT.json',
       MF / 'INPUTS_CRB.json', MF / 'INPUTS_N75_GBA_IBS.json', MF / 'INPUTS_GBQLRAW.json', B / 'Best 1-Step Add Relative Strength 2026-12-05/INPUTS-RS.json']
WIN = dict(dev=('2021-10-07', '2023-10-06'), val=('2023-10-06', '2024-10-06'), oos=('2024-10-06', '2026-10-06'), last_year=('2025-10-06', '2026-10-06'), all=('2021-10-07', '2026-10-06'))


def last_sunday(y, m):
    d = (date(y, m + 1, 1) if m < 12 else date(y + 1, 1, 1)) - timedelta(days=1)
    while d.weekday() != 6: d -= timedelta(days=1)
    return datetime.combine(d, time(1), timezone.utc).timestamp()


def prague_midnight(d):
    s = datetime.combine(d, time(0), timezone.utc).timestamp()
    return s - (7200 if last_sunday(d.year, 3) <= s - 7200 < last_sunday(d.year, 10) else 3600)


def lanes():
    out = {}; meta = None
    for p in SRC:
        D = json.loads(p.read_text(encoding='utf-8')); meta = meta or {k: v for k, v in D.items() if k != 'candidates'}
        for c in D['candidates']:
            k = f"{c['ea']}|{c['symbol']}"
            out.setdefault(p.name + '::' + k, []).append(c)
    # one source per lane: later sources win (newer builds), except the Full EA source keeps lanes nobody else has
    final = {}
    for key, cs in out.items():
        src, k = key.split('::'); final[k] = (src, cs)
    return meta, final


def day_rows(cs, meta, mids):
    t1 = meta['year_end_exclusive_epoch']; nd = len(mids) - 1
    cs = sorted(cs, key=lambda c: c['op']); kept = []; used = set()
    for c in cs:
        d = int(np.searchsorted(mids, c['op'], 'right') - 1)
        if d in used: continue
        used.add(d); kept.append(c)
    T, dE, dC, cnt = [], [], [], []
    for c in kept:
        cl = c['cl'] if c['cl'] is not None else t1 - 1; ur = c['unit_risk']; ec = c['entry_unit_cost']; R = (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / ur; prev = ec / ur
        T.append(c['op']); dE.append(prev); dC.append(0.0); cnt.append(0)
        for mk in c['marks']:
            if mk[0] >= cl: break
            v = (mk[1] + ec) / ur; T.append(mk[0]); dE.append(v - prev); dC.append(0.0); cnt.append(0); prev = v
        T.append(cl); dE.append(R - prev); dC.append(R); cnt.append(1)
    o = np.argsort(np.array(T), kind='stable'); T = np.array(T)[o]; E = np.cumsum(np.array(dE)[o]); C = np.cumsum(np.array(dC)[o]); cnt = np.array(cnt)[o]
    di = np.searchsorted(mids, T, 'right') - 1
    rows = []; e_prev = c_prev = 0.0; j = 0
    for d in range(nd):
        k = j
        while k < len(T) and di[k] == d: k += 1
        if k > j: mn = min(e_prev, float(E[j:k].min())); e1, c1 = float(E[k - 1]), float(C[k - 1]); ntr = int(cnt[j:k].sum())
        else: mn, e1, c1, ntr = e_prev, e_prev, c_prev, 0
        rows.append((c1 - c_prev, e_prev - c_prev, mn - c_prev, e1 - c1, ntr)); e_prev, c_prev, j = e1, c1, k
    return rows, kept


def attempt(rows, s, firm, f=RISK, horizon=365):
    """returns ('pass'|'breach'|'open', days)"""
    phases = [(.10, 0)] if firm == '1S' else [(.10, 4), (.05, 4)]
    daily = .03 if firm == '1S' else .05; ph = 0; b = hwm = 1.0; dp = []; ntd = 0
    for i in range(s, min(len(rows), s + horizon)):
        dc, fl0, mn, fl1, ntr = rows[i]
        floor = min(hwm - .10, 1.0) if firm == '1S' else 0.90
        if b + f * mn <= floor + 1e-12 or b - (b + f * mn) >= daily - 1e-12: return 'breach', i - s + 1
        b += f * dc; hwm = max(hwm, b); dp.append(f * dc); ntd += 1 if ntr else 0
        tgt, mind = phases[ph]; prof = b - 1
        ok_best = firm != '1S' or (prof > 0 and max(dp) <= .5 * prof + 1e-12)
        if prof >= tgt - 1e-12 and ntd >= mind and ok_best:
            ph += 1
            if ph == len(phases): return 'pass', i - s + 1
            b = hwm = 1.0; dp = []; ntd = 0
    return 'open', None


def summarise(res, n_left):
    out = {}
    for N in (30, 60, 90, 180):
        el = [r for r, nl in zip(res, n_left) if nl >= N]
        if not el: out[f'pass_{N}'] = None; continue
        out[f'pass_{N}'] = round(100 * sum(1 for r in el if r[0] == 'pass' and r[1] <= N) / len(el), 1)
        out[f'breach_{N}'] = round(100 * sum(1 for r in el if r[0] == 'breach' and r[1] <= N) / len(el), 1)
    p = [r[1] for r in res if r[0] == 'pass']; out['n'] = len(res); out['median_days_pass'] = statistics.median(p) if p else None
    out['pass_ever'] = round(100 * len(p) / len(res), 1); out['breach_ever'] = round(100 * sum(r[0] == 'breach' for r in res) / len(res), 1)
    return out


def main():
    meta, L = lanes(); d0 = date.fromisoformat(meta['window'][0]); nd = (date.fromisoformat(meta['window'][1]) - d0).days
    mids = np.array([prague_midnight(d0 + timedelta(days=i)) for i in range(nd + 1)]); dates = [(d0 + timedelta(days=i)).isoformat() for i in range(nd)]
    rnd = random.Random(20261205); res = {}
    for k, (src, cs) in sorted(L.items()):
        rows, kept = day_rows(cs, meta, mids); tot = sum(r[0] for r in rows)
        info = dict(source=src, trades=len(kept), skipped_same_day=len(cs) - len(kept), per_month=round(len(kept) / 60, 1), per_day=round(len(kept) / (60 * 21.74), 2),
                    R=round(tot, 1), worst_day_R=round(min(r[2] for r in rows), 2))
        for firm in ('1S', '2S'):
            starts = [i for i in range(nd) if (d0 + timedelta(days=i)).weekday() < 5]
            A = {s: attempt(rows, s, firm) for s in starts}
            for w, (a, b) in WIN.items():
                ss = [s for s in starts if a <= dates[s] < b]
                info[f'{firm}|{w}'] = summarise([A[s] for s in ss], [nd - s for s in ss])
            nb = nd // 28; mc = []
            for _ in range(2000):
                p = []
                while len(p) < 365: q = rnd.randrange(nb); p.extend(rows[q * 28:(q + 1) * 28])
                mc.append(attempt(p, 0, firm))
            info[f'{firm}|mc'] = summarise(mc, [365] * len(mc))
        res[k] = info; print(k, info['trades'], info['R'], '1S mc', info['1S|mc']['pass_60'], 'last', info['1S|last_year']['pass_60'], flush=True)
    (H / 'SCAN.json').write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
