"""Owner 2026-12-08: "add the best version to profile and run ftmo sim". Profile AS BUILT = INPUTS-NEWNF (Best 1-Step BEST1STEP-20261204B / Ready for FTMO, 12 EAs,
weekend / holiday flat applied; copied from `Best 1-Step Add Relative Strength 2026-12-05/`). Lane GT = Gotobi MAIN (best USDJPY version), native Model 4 ledger on
Dukascopy real ticks `USDJPY Gotobi PLB Raw 2026-12-08/native/nw-USDJPY.duka-G_MAIN-all` (EA v1.20). 1R = the EA's 12-pip server stop (sl = fill + 0.120).
Commission added: $2.5 / lot / side (= the profile's USDJPY convention, ~0.7 pip RT; the Dukascopy symbol has none). Symbol mapped to USDJPY (FTMO / Exness trade it).
Marks every 5 min from the Dukascopy M1 bid closes. Weekend / holiday flat transform as the other lanes. Run from AAA EAs/EA store: uv run --with numpy python "<this>" """
import gzip, importlib.util, json, statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; GD = B / 'USDJPY Gotobi PLB Raw 2026-12-08'
ep = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp())  # noqa: E731
R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
COMM = -2.5   # $ per lot per side


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def build():
    W = load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); base = json.loads((H / 'INPUTS-NEWNF.json').read_text(encoding='utf-8'))
    t0, t1 = base['year_begin_epoch'], base['year_end_exclusive_epoch']; meta = {k: v for k, v in base.items() if k != 'candidates'}
    m = np.load(GD / 'data/USDJPY_m1.npy'); bt = m[:, 0].astype(np.int64)
    T = sorted(json.loads(gzip.open(GD / 'native/nw-USDJPY.duka-G_MAIN-all/trades.json.gz').read()), key=lambda t: t['open_time'])
    cls = W.sym_class('USDJPY'); out = []; st = Counter()
    for i, t in enumerate(T):
        op, cl = ep(t['open_time']), ep(t['close_time'])
        if not (t0 <= op < t1): continue
        side = 1 if t['side'] == 'Long' else -1; assert side < 0
        fill = t['open_price']; mv = side * (t['close_price'] - fill); p = t['gross_profit'] / (mv * t['volume']) if abs(mv) > 1e-9 else 1e5 / fill
        sl = round(fill + 0.120, 3); vol = t['volume']; marks = []
        for mm in range(op - op % 300 + 300, min(cl, int(t1)), 300):
            q = np.searchsorted(bt, mm, 'right') - 1
            if q >= 0: marks.append([mm, (float(m[q, 4]) - fill) * side * p])
        c = dict(id=f'usdjpy-gotobi|{i}', ea='usdjpy-gotobi', symbol='USDJPY', position_id=i, op=op, cl=cl if cl < t1 else None, side=t['side'], open_price=fill,
                 unit_risk=0.120 * p, source_volume=1.0, entry_unit_cost=COMM, unit_gross=t['gross_profit'] / vol, unit_commission=2 * COMM,
                 unit_swap=t['swap'] / vol, marks=marks, end_censored=False, sl=sl, tp=0.0, source_forced_close_epoch=None, close_price=t['close_price'])
        if W.in_flat(op, cls): st['removed_flat'] += 1; continue
        f = W.first_flat(op, cl, cls)
        if f is not None:
            mk = [x for x in marks if x[0] < f]; c.update(cl=f, unit_gross=mk[-1][1] if mk else 0.0, marks=mk, weekend_flat_cut=True); st['cut_flat'] += 1
        out.append(c)
    day = lambda ts: datetime.fromtimestamp(ts if ts is not None else t1 - 1, timezone.utc).strftime('%Y-%m-%d')  # noqa: E731
    prof = defaultdict(float); jpy = defaultdict(float); dl = defaultdict(float)
    for c in base['candidates']:
        prof[day(c['cl'])] += R(c)
        if c['symbol'].upper().startswith('USDJPY'): jpy[day(c['cl'])] += R(c)
    for c in out: dl[day(c['cl'])] += R(c)
    ks = sorted(set(dl) | set(prof)); kj = sorted(set(dl) | set(jpy))
    info = dict(transform=dict(st), trades=len(out), per_month=round(len(out) / 60, 2), per_weekday=round(len(out) / (60 * 21.74), 3), r=round(sum(R(c) for c in out), 1),
                r_before_commission=round(sum((c['unit_gross'] + c['unit_swap']) / c['unit_risk'] for c in out), 1),
                win=round(sum(R(c) > 0 for c in out) / len(out), 4), worst_trade_r=round(min(R(c) for c in out), 2),
                daily_corr_with_profile=round(statistics.correlation([dl.get(k, 0) for k in ks], [prof.get(k, 0) for k in ks]), 3),
                daily_corr_with_profile_usdjpy=round(statistics.correlation([dl.get(k, 0) for k in kj], [jpy.get(k, 0) for k in kj]), 3))
    D = dict(meta, candidates=base['candidates'] + out)
    (H / 'INPUTS-GT.json').write_text(json.dumps(D, separators=(',', ':')), encoding='utf-8')
    (B / 'Multi Firm Funded 2026-11-17/INPUTS_B1S12_GT.json').write_text(json.dumps(D, separators=(',', ':')), encoding='utf-8')
    (H / 'LANE.json').write_text(json.dumps(info, indent=1), encoding='utf-8'); print(json.dumps(info, indent=1))


if __name__ == '__main__': build()
