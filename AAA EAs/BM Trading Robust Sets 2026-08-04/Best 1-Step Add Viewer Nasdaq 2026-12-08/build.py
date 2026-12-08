"""Owner 2026-12-08: "is it worth adding the ustec best version to the profile? run the sim if we add it". Profile AS BUILT = INPUTS-B13 (Best 1-Step BEST1STEP-20261208,
13 EAs incl. Gotobi, weekend / holiday flat applied; = INPUTS-GT of `Best 1-Step Add Gotobi 2026-12-08/`, whose guarded results are copied as the B13 base).
Lanes from `Viewer Nasdaq Day Trade Raw 2026-12-08/native/` (native Model 4 Exness USTEC, EA v1.00): NX = EXIT (no trailing stop, best R), NM = MAIN (trail 3.5 ATR).
1R = the EA's initial stop (|e - sl| from the VND_ENTRY journal lines x $/point/lot from the trade). Commission / swap from the trade (per lot); entry cost = the
trade's commission (as the profile's other USTEC lanes). Marks every 5 min from the read-only USTEC M1 export (`Index IBS Frequency Raw 2026-12-03/bars/`, close).
Weekend / holiday flat transform as the other lanes (it also cuts the 2-3 holiday half-day trades the raw test held overnight).
Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import gzip, importlib.util, json, re, statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; VD = B / 'Viewer Nasdaq Day Trade Raw 2026-12-08'
ep = lambda s: int(datetime.fromisoformat(s[:19]).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
USTEC_EAS = ('nasdaq-5m-candle-momentum', 'overnight-bias-orb', 'twin-mom', 'us100-selective-orb-v3', 'orb-volume-profile-volume-confirmed')


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def lane(tag, variant, base, W, m, bt):
    t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']; d = VD / 'native' / f'nw-USTEC-{variant}-all'
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    J = [(float(a), float(b)) for a, b in re.findall(r'VND_ENTRY \w+ e=([\d.]+) sl=([\d.]+)', gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))]
    J = J[:len(J) // 2] if len(J) == 2 * len(T) else J; assert len(J) == len(T), (variant, len(J), len(T))
    cls = W.sym_class('USTEC'); out = []; st = Counter(); ea = f'viewer-ndq-{tag.lower()}'
    for i, (t, (e, sl)) in enumerate(zip(T, J)):
        op, cl = ep(t['open_time']), ep(t['close_time'])
        if not (t0 <= op < t1): continue
        side = 1 if t['side'] == 'Long' else -1; fill = t['open_price']; vol = t['volume']; mv = side * (t['close_price'] - fill)
        p = t['gross_profit'] / (mv * vol) if abs(mv) > 1e-6 else None
        if p is None or p <= 0: p = 1.0   # USTEC: $1 per point per lot (Exness contract)
        dist = abs(e - sl); marks = []
        for mm in range(op - op % 300 + 300, min(cl, int(t1)), 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, (float(m[q, 4]) - fill) * side * p])
        uc = t['commission'] / vol
        c = dict(id=f'{ea}|{i}', ea=ea, symbol='USTEC', position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'], open_price=fill, unit_risk=dist * p, source_volume=1.0,
                 entry_unit_cost=uc, unit_gross=t['gross_profit'] / vol, unit_commission=uc, unit_swap=t['swap'] / vol, marks=marks, end_censored=False,
                 sl=round(fill - side * dist, 2), tp=0.0, source_forced_close_epoch=None, close_price=t['close_price'])
        if W.in_flat(op, cls): st['removed_flat'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, weekend_flat_cut=True); st['cut_flat'] += 1
        out.append(c)
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else t1 - 1, timezone.utc).strftime('%Y-%m-%d')  # noqa: E731
    prof = defaultdict(float); ust = defaultdict(float); dl = defaultdict(float); per = defaultdict(lambda: defaultdict(float))
    for c in base['candidates']:
        prof[day(c['cl'])] += R(c)
        if c['ea'] in USTEC_EAS: ust[day(c['cl'])] += R(c); per[c['ea']][day(c['cl'])] += R(c)
    for c in out: dl[day(c['cl'])] += R(c)
    corr = lambda a, b: round(statistics.correlation([a.get(k, 0) for k in sorted(set(a) | set(b))], [b.get(k, 0) for k in sorted(set(a) | set(b))]), 3)  # noqa: E731
    info = dict(transform=dict(st), trades=len(out), per_month=round(len(out) / 60, 2), per_weekday=round(len(out) / (60 * 21.74), 3), r=round(sum(R(c) for c in out), 1),
                win=round(sum(R(c) > 0 for c in out) / len(out), 4), worst_trade_r=round(min(R(c) for c in out), 2),
                daily_corr_with_profile=corr(dl, prof), daily_corr_with_profile_ustec_eas=corr(dl, ust), daily_corr_per_ustec_ea={k: corr(dl, v) for k, v in per.items()})
    D = dict({k: v for k, v in base.items() if k != 'candidates'}, candidates=base['candidates'] + out)
    (H / f'INPUTS-{tag}.json').write_text(json.dumps(D, separators=(',', ':')), encoding='utf-8')
    (B / f'Multi Firm Funded 2026-11-17/INPUTS_B1S13_{tag}.json').write_text(json.dumps(D, separators=(',', ':')), encoding='utf-8')
    return info


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((H / 'INPUTS-B13.json').read_text(encoding='utf-8'))
    m = np.load(B / 'Index IBS Frequency Raw 2026-12-03/bars/USTEC_m1.npy'); bt = m[:, 0].astype(np.int64)
    info = {tag: lane(tag, v, base, W, m, bt) for tag, v in (('NX', 'EXIT'), ('NM', 'MAIN'))}
    (B / 'Multi Firm Funded 2026-11-17/INPUTS_B1S13.json').write_text((H / 'INPUTS-B13.json').read_text(encoding='utf-8'), encoding='utf-8')
    (H / 'LANE.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


if __name__ == '__main__': build()
