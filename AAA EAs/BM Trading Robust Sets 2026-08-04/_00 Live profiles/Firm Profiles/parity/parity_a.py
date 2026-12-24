"""Profile A native parity (2026-12-24): the deployable no-guard EX5s of the two new EAs vs the simulation lanes.
ETH: Packages/ProfileA 'Calyx ProfileA - eth-30d-trend' on Exness ETHUSD H1, Model 1, 2020-01-01 -> 2026-12-15  vs lane ELF2 (Best 1-Step Add ETH Trend 2026-12-23/INPUTS-ELF2.json)
NQB2: 'Calyx ProfileA - nq-box-b2' on USTEC.dkm1 M1, Model 1, 2020-01-01 -> 2026-12-19  vs the B2 research run (NQ Box Optimization 2026-12-23/native-dkm1/nw-USTEC.dkm1-B2-all)
python parity_a.py run | report"""
import datetime as dt, gzip, importlib.util, json, os, sys
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; LIVE = H.parents[1]; B = LIVE.parent; NG = LIVE / 'Packages/ProfileA'
SC = importlib.util.spec_from_file_location('sc', LIVE / 'Best 1-Step/parity/step-checks/step_checks.py'); SCm = importlib.util.module_from_spec(SC); SC.loader.exec_module(SCm)
RUNS = {'pa-eth': ('ETHUSD', 'eth-30d-trend', 'H1', '2020.01.01', '2026.12.15'), 'pa-nqb2': ('USTEC.dkm1', 'nq-box-b2', 'M1', '2020.01.01', '2026.12.19')}


def run():
    b = SCm.harness(); b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(parents=True, exist_ok=True); assert not b.isolated_running(), 'Tester is occupied'
    SCm.H = H
    for name, (sym, slug, tf, a, e) in RUNS.items():
        if len(sys.argv) > 2 and name not in sys.argv[2].split(','): continue
        SCm.one(b, sym, name, NG / 'Experts' / f'Calyx ProfileA - {slug}.ex5', tf, a, e, 1, SCm.sets(NG / 'Sets' / f'{slug}.set'))


def ep(s): return int(dt.datetime.fromisoformat(s[:19]).replace(tzinfo=dt.timezone.utc).timestamp())


def trades(path): return sorted(json.loads(gzip.open(path, 'rt').read()), key=lambda t: t['open_time'])


def report():
    out = {}
    lane = [c for c in json.loads((B / 'Best 1-Step Add ETH Trend 2026-12-23/INPUTS-ELF2.json').read_text())['candidates'] if c['ea'] == 'eth-30d-trend']
    t = list((H / 'native').glob('nw-ETHUSD-pa-eth-p/trades.json.gz'))
    if t:
        T = trades(t[0]); mine = {(ep(x['open_time']) // 60, round(ep(x['close_time']) / 60)): x for x in T}
        lo = {(c['op'] // 60, round(c['cl'] / 60)): c for c in lane}
        same_open = len({k[0] for k in mine} & {k[0] for k in lo}); same_both = len(set(mine) & set(lo))
        close_diff = sorted(abs(ep(x['close_time']) - c['cl']) for x in T for c in lane if ep(x['open_time']) // 60 == c['op'] // 60)
        out['eth'] = dict(native=len(T), lane=len(lane), same_open_minute=same_open, same_open_and_close=same_both,
                          lane_stops=sum(c['assumed_stop_hit'] for c in lane), close_diff_s_max=close_diff[-1] if close_diff else None,
                          only_native=[x['open_time'] for x in T if ep(x['open_time']) // 60 not in {k[0] for k in lo}][:10],
                          only_lane=[dt.datetime.utcfromtimestamp(c['op']).isoformat() for c in lane if c['op'] // 60 not in {k[0] for k in mine}][:10])
    ref = B / 'NQ Box Optimization 2026-12-23/native-dkm1/nw-USTEC.dkm1-B2-all/trades.json.gz'; t = list((H / 'native').glob('nw-USTEC.dkm1-pa-nqb2-p/trades.json.gz'))
    if t:
        R = trades(ref); T = trades(t[0]); key = lambda x: (x['open_time'][:16], x['side'], x['close_time'][:16])  # noqa: E731
        out['nqb2'] = dict(native=len(T), reference=len(R), same_open_side_close=len({key(x) for x in T} & {key(x) for x in R}),
                           r_native=round(sum((x['close_price'] - x['open_price']) * (1 if x['side'].lower().startswith('buy') or x['side'] == 'Long' else -1) for x in T), 2),
                           r_reference=round(sum((x['close_price'] - x['open_price']) * (1 if x['side'].lower().startswith('buy') or x['side'] == 'Long' else -1) for x in R), 2),
                           only_native=[key(x) for x in T if key(x) not in {key(y) for y in R}][:10], only_reference=[key(x) for x in R if key(x) not in {key(y) for y in T}][:10])
    print(json.dumps(out, indent=1)); (H / 'PARITY_A.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__': {'run': run, 'report': report}[sys.argv[1]]()
