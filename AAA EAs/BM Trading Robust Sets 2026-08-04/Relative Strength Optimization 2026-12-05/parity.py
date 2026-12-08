"""Engine vs native Model 4 ledgers (MAIN, Z15, NOBETA; USTEC): same entry day + direction >= 95%, total R within 15% (or 10 R); also Z vs RS_TABLE.
-> PARITY.json. Commission 0.625 price units per lot (native: $1.72 on 2.75 lots, $1 per point per lot) + calibrated fill cost (reported)."""
import gzip, json, re, sys, time
from datetime import datetime, timezone
import numpy as np
sys.path.insert(0, '.'); import engine as E  # noqa: E402
RAW = E.H.parent / 'Relative Strength Raw 2026-12-05' / 'native'
FILL = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
CF = {'MAIN': {}, 'Z15': dict(z=1.5), 'NOBETA': dict(beta='one')}
t0 = time.time(); D = E.Data(0.625 + FILL); print('prep', round(time.time() - t0, 1), 's', flush=True)
res = dict(fill_cost=FILL)
for name, cfg in CF.items():
    tr = E.run(D, cfg); d = RAW / f'nw-USTEC-{name}-all'
    T = sorted(json.loads(gzip.open(d / 'trades.json.gz').read()), key=lambda t: t['close_time']); bal = 1e4; nat = {}
    for t in T: nat[t['open_time'][:10]] = (1 if t['side'] == 'Long' else -1, t['net_profit'] / (0.01 * bal)); bal += t['net_profit']
    eng = {D.DATE[int(r[0])]: (int(r[2]), float(r[3]), float(r[7])) for r in tr}
    same = sum(1 for k, v in nat.items() if k in eng and eng[k][0] == v[0]); both = [k for k in nat if k in eng and eng[k][0] == nat[k][0]]
    corr = float(np.corrcoef([nat[k][1] for k in both], [eng[k][1] for k in both])[0, 1])
    nr, er = sum(v[1] for v in nat.values()), sum(v[1] for v in eng.values())
    # z comparison against RS_TABLE (dedup)
    zt = {}
    for line in gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'ignore').splitlines():
        m = re.search(r'RS_TABLE (\d{8}) .* z=(-?[\d.]+)', line)
        if m: zt[f'{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:]}'] = float(m.group(2))
    ok = same / len(nat) >= 0.95 and abs(er - nr) <= max(10, 0.15 * abs(nr))
    res[name] = dict(native_trades=len(nat), engine_trades=len(eng), same_day_dir_pct=round(100 * same / len(nat), 1), native_R=round(nr, 1), engine_R=round(er, 1),
                     per_trade_corr=round(corr, 3), only_native=sorted(k for k in nat if k not in eng)[:15], only_engine=sorted(k for k in eng if k not in nat)[:15], PASS=ok)
    if name == 'MAIN':
        # engine z for every day vs table: run with z threshold 0 => every day trades, take z
        allz = E.run(D, dict(z=0.0)); ez = {D.DATE[int(r[0])]: float(r[7]) for r in allz}
        com = [k for k in zt if k in ez]; dz = np.array([ez[k] - zt[k] for k in com])
        res['z_check'] = dict(table_days=len(zt), common=len(com), mean_abs_diff=round(float(np.abs(dz).mean()), 4), max_abs_diff=round(float(np.abs(dz).max()), 3),
                              within_0_05_pct=round(100 * float((np.abs(dz) <= 0.05).mean()), 1), table_only=sorted(k for k in zt if k not in ez)[:10])
        res['native_fill_cost_hint'] = round(float(np.mean([nat[k][1] - eng[k][1] for k in both])), 4)
    print(name, {k: v for k, v in res[name].items() if k not in ('only_native', 'only_engine')}, flush=True)
print('z', res.get('z_check')); json.dump(res, open('PARITY.json', 'w'), indent=1)
