"""Lanes 2017 -> 2026-12-19 for the 13 Live Profile EAs and graphs. Earlier part (run.py) built exactly like Live Profile 10K lanes.py (Best 1-Step 13 build.py lane():
R from the initial stop, 5-minute marks from the same feed's M1 closes, weekend / holiday flat cut, Exness commission added per lot), then joined to the Live Profile 10K
lanes (2020-01-01 ->). Returns at 1% risk per trade: R x 1% (simple) and compounding (each trade risks 1% of the balance when it closes; trades ordered by close time).
-> LANES17.json.gz, STATS17.json, graphs/EA_EQUITY.png, graphs/COMBINED.png"""
import gzip, importlib.util, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; UTC = timezone.utc; L10 = B / 'Live Profile 10K 2026-12-29'
def mod(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
BD = mod('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD.H = H
T0 = datetime(2017, 1, 1, tzinfo=UTC).timestamp(); T1 = datetime(2020, 1, 1, tzinfo=UTC).timestamp(); BD.T0, BD.T1 = T0, T1
CANON = {'XAUUSD.ex17': 'XAUUSD', 'USDJPY.ex17': 'USDJPY', 'US100.o17': 'USTEC', 'USTEC.exm1': 'USTEC', 'DE30.ex17': 'DE30'}
COM = {'USTEC': 0.625, 'XAUUSD': 5.5, 'USDJPY': 2.5, 'DE30': 0.625}
LIVE = [e['key'] for e in json.loads((B / '_00 Live profiles/Packages/Live13/Package.json').read_text(encoding='utf-8-sig'))['entries']]
LABEL = {e['key']: e['label'] for e in json.loads((B / '_00 Live profiles/Packages/Live13/Package.json').read_text(encoding='utf-8-sig'))['entries']}
EXNESS_FROM = {'XAUUSD': T0, 'USDJPY': T0, 'USTEC': datetime(2019, 7, 16, tzinfo=UTC).timestamp(), 'DE30': datetime(2019, 7, 16, tzinfo=UTC).timestamp()}


def bars():
    out = {}
    def ld(n): m = np.load(H / 'bars' / f'{n}_m1.npy'); return m[:, 0].astype(np.int64), m[:, 4]
    out['XAUUSD'] = ld('XAUUSD'); out['USDJPY'] = ld('USDJPY'); a, b = ld('USTEC'), ld('USTEC_exm1'); k = a[0] < b[0][0]
    out['USTEC'] = (np.concatenate([a[0][k], b[0]]), np.concatenate([a[1][k], b[1]]))
    out['DE30'] = ld('DE30') if (H / 'bars' / 'DE30_m1.npy').exists() else ld('DE30_exm1')
    return out


def main():
    W = BD.load('wf', B / 'Best 1-Step Search 2026-11-11/weekend_flat.py'); BR = bars(); pos0 = BD.positions; old = {}
    def positions(key):
        P = pos0(key)
        for p in P: p['sym'] = CANON[p['sym']]
        return P
    BD.positions = positions
    for d in sorted((H / 'native').iterdir()):
        if not (d / 'trades.json.gz').exists(): continue
        BD.NAME = {d.name: d.name}; cs, st, med = BD.lane(d.name, W, BR); seg = d.name.rsplit('-', 1)[1]; key = d.name.rsplit('-', 1)[0]
        for c in cs: c['unit_commission'] -= COM[c['symbol']]; c['feed'] = 'dukascopy' if seg == 'dukascopy' else 'exness'; c['ea'] = key
        old.setdefault(key, []).extend(cs); print(d.name, len(cs), round(sum(BD.R(c) for c in cs), 1), st, flush=True)
    new = json.load(gzip.open(L10 / 'lanes.json.gz', 'rt'))
    lanes = {}
    for k in LIVE:
        a = sorted(old.get(k, []), key=lambda c: c['op']); b = new[k]
        for c in b: c['feed'] = 'exness'
        lanes[k] = a + b
    with gzip.open(H / 'LANES17.json.gz', 'wt') as f: json.dump(lanes, f, separators=(',', ':'))
    S = {}
    for k, cs in lanes.items():
        cs = sorted(cs, key=lambda c: c['cl'] or c['op']); r = np.array([BD.R(c) for c in cs]); eq = np.cumsum(r); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq])[1:] - eq))
        comp = float(np.prod(1 + 0.01 * r) - 1); bal = np.cumprod(1 + 0.01 * r); cdd = float(np.max(1 - bal / np.maximum.accumulate(np.r_[1, bal])[1:]))
        t0 = cs[0]['op']; months = (datetime(2026, 12, 19, tzinfo=UTC).timestamp() - t0) / (86400 * 30.4375); ex = [c for c in cs if c['feed'] == 'exness']
        yrs = {}
        for c in cs: y = str(datetime.fromtimestamp(c['op'], UTC).year); yrs[y] = round(yrs.get(y, 0) + BD.R(c), 1)
        S[k] = dict(label=LABEL[k], symbol=cs[0]['symbol'], first=str(datetime.fromtimestamp(t0, UTC).date()), exness_from=str(datetime.fromtimestamp(min(c['op'] for c in ex), UTC).date()),
                    trades=len(r), per_month=round(len(r) / months, 1), per_day=round(len(r) / (months * 21.74), 2), R=round(float(r.sum()), 1), win=round(100 * float((r > 0).mean()), 1),
                    PF=round(float(r[r > 0].sum() / -r[r < 0].sum()), 2), maxDD_R=round(dd, 1), ret_simple_1pct=round(float(r.sum()), 1), ret_comp_1pct=round(100 * comp, 1),
                    maxDD_comp_pct=round(100 * cdd, 1), years=yrs, dukascopy_trades=len(r) - len(ex))
    (H / 'STATS17.json').write_text(json.dumps(S, indent=1))
    for k in sorted(S, key=lambda k: -S[k]['ret_comp_1pct']): s = S[k]; print(f"{s['label'][:30]:30s} {s['first']} n {s['trades']} {s['per_month']}/mo win {s['win']} PF {s['PF']} R {s['R']} comp {s['ret_comp_1pct']}% DD {s['maxDD_comp_pct']}% {s['years']}")


if __name__ == '__main__': main()
