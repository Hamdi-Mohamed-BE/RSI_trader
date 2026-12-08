"""Owner 2026-12-05: "do both" (add Relative Strength to Best 1-Step with all rules and guards + full optimisation pipeline). Profile AS BUILT = INPUTS-NEWNF
(Best 1-Step BEST1STEP-20261204B / Ready for FTMO, 12 EAs, weekend / holiday flat applied; copied from `Best 1-Step Add Noise Area 2026-12-05/`).
Lane RS = raw Relative Strength MAIN, native Model 4 ledger `Relative Strength Raw 2026-12-05/native/nw-USTEC-MAIN-all`; 1R = |entry - EA stop| from the
RS_ENTRY journal lines (a real server stop, so the guard sizes it exactly as the EA would). Marks every 5 min from USTEC M1 bid closes; holiday flat transform.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import gzip, importlib.util, json, re, statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; RSD = B / 'Relative Strength Raw 2026-12-05'
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
ENT = re.compile(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+RS_ENTRY (buy|sell) e=([\d.]+) sl=([\d.]+) tp=([\d.]+)')


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((H / 'INPUTS-NEWNF.json').read_text(encoding='utf-8'))
    t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']; meta = {k: v for k, v in base.items() if k != 'candidates'}
    m = np.load(B / 'Index IBS Frequency Raw 2026-12-03' / 'bars' / 'USTEC_m1.npy'); bt = m[:, 0].astype(np.int64)
    d = RSD / 'native' / 'nw-USTEC-MAIN-all'; T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['open_time'])
    E = list(dict((x[0], x) for x in ENT.findall(gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'))).values()); assert len(E) == len(T)
    cls = W.sym_class('USTEC'); out = []; st = Counter()
    for i, (t, (_ts, sd, e, sl, tp)) in enumerate(zip(T, E)):
        op, cl = ep(t['open_time']), ep(t['close_time'])
        if not (t0 <= op < t1): continue
        side = 1 if t['side'] == 'Long' else -1; assert (sd == 'buy') == (side > 0)
        fill = t['open_price']; mv = side * (t['close_price'] - fill); p = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 1e-9 else 1.0
        dist = abs(fill - float(sl)); vol = t['volume']
        marks = []
        for mm in range(op - op % 300 + 300, min(cl, int(t1)), 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, (float(m[q, 4]) - fill) * side * p])
        c = dict(id=f'rel-strength|{i}', ea='rel-strength', symbol='USTEC', position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'], open_price=fill,
                 unit_risk=dist * p, source_volume=1.0, entry_unit_cost=t['commission'] / vol, unit_gross=t['gross_profit'] / vol, unit_commission=t['commission'] / vol,
                 unit_swap=t['swap'] / vol, marks=marks, end_censored=False, sl=float(sl), tp=float(tp), source_forced_close_epoch=None, close_price=t['close_price'])
        if W.in_flat(op, cls): st['removed_flat'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, weekend_flat_cut=True); st['cut_flat'] += 1
        out.append(c)
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else t1 - 1, timezone.utc).strftime('%Y-%m-%d')  # noqa: E731
    prof = defaultdict(float); nas = defaultdict(float); dl = defaultdict(float)
    for c in base['candidates']:
        prof[day(c['cl'])] += R(c)
        if c['symbol'].upper().startswith('USTEC'): nas[day(c['cl'])] += R(c)
    for c in out: dl[day(c['cl'])] += R(c)
    ks = sorted(set(dl) | set(prof)); kn = sorted(set(dl) | set(nas))
    info = dict(transform=dict(st), trades=len(out), per_month=round(len(out) / 60, 2), per_weekday=round(len(out) / (60 * 21.74), 2), r=round(sum(R(c) for c in out), 1),
                win=round(sum(R(c) > 0 for c in out) / len(out), 4), stop_pct_of_price=round(statistics.median(c['unit_risk'] / c['open_price'] * 100 for c in out), 3),
                daily_corr_with_profile=round(statistics.correlation([dl.get(k, 0) for k in ks], [prof.get(k, 0) for k in ks]), 3),
                daily_corr_with_profile_ustec=round(statistics.correlation([dl.get(k, 0) for k in kn], [nas.get(k, 0) for k in kn]), 3))
    (H / 'INPUTS-RS.json').write_text(json.dumps(dict(meta, candidates=base['candidates'] + out), separators=(',', ':')), encoding='utf-8')
    (H / 'LANE.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


if __name__ == '__main__': build()
