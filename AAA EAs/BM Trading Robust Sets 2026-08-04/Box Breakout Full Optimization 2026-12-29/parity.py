"""Parity gate (PLAN.md): engine vs native FTMO-price MT5 runs. -> PARITY.json"""
import gzip, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import engine as E
H = Path(__file__).resolve().parent; NAT = H.parent / 'FTMO vs Exness All EAs 2026-12-26/native'; UTC = timezone.utc


def native(key, a, z):
    t = json.load(gzip.open(NAT / key / 'trades.json.gz')); bal = 100000.0; out = []
    for x in t:
        ot = datetime.fromisoformat(x['open_time']).replace(tzinfo=UTC).timestamp(); r = x['net_profit'] / (0.005 * bal); bal += x['net_profit']
        if a <= ot < z: out.append((int(ot // 60 * 60), 1 if x['side'] == 'Long' else -1, r))
    return out


def eng(g, c, a, z):
    R, Ei, S, X = E.run_many(*E.args(g), c[None, :]); out = []
    for i in range(R.shape[1]):
        for q in range(2):
            if not np.isnan(R[0, i, q]):
                ot = int(g['t0'][i] + Ei[0, i, q] * 60)
                if a <= ot < z: out.append((ot, int(S[0, i, q]), float(R[0, i, q])))
    return out


def compare(nat, en, tol=180):
    ne = {}; [ne.setdefault(o // 86400, []).append((o, s, r)) for o, s, r in en]; same = 0; dt = []
    for o, s, r in nat:
        for o2, s2, r2 in ne.get(o // 86400, []):
            if s2 == s: same += 1; dt.append(abs(o2 - o)); break
    return dict(native=dict(trades=len(nat), R=round(sum(r for *_, r in nat), 1)), engine=dict(trades=len(en), R=round(sum(r for *_, r in en), 1)),
                same_day_side=same, same_pct=round(100 * same / max(1, len(nat)), 1), entry_time_diff_median_s=float(np.median(dt)) if dt else None,
                R_diff_pct=round(100 * (sum(r for *_, r in en) / sum(r for *_, r in nat) - 1), 1))


if __name__ == '__main__':
    out = {}
    ts = lambda s: datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp()  # noqa: E731
    g = E.load('GOLD'); c = E.GOLD_RAW.copy(); c[19] = 0.0; a, z = ts('2022-01-01'), ts('2026-12-19')
    out['GOLD raw vs range-breakout-gold-FTMO 2022 ->'] = compare(native('range-breakout-gold-FTMO', a, z), eng(g, c, a, z))
    g = E.load('NQ'); a = ts('2021-09-16')
    out['NQ B2 vs nq-box-b2-FTMO 2021-09-16 ->'] = compare(native('nq-box-b2-FTMO', a, z), eng(g, E.NQ_B2, a, z))
    for k, v in out.items(): v['gate'] = 'PASS' if v['same_pct'] >= 95 and abs(v['R_diff_pct']) <= 5 else 'FAIL'
    (H / 'PARITY.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
