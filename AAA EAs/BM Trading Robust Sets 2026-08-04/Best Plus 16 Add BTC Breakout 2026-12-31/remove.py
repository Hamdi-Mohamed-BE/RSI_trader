"""Owner 2026-12-31: "what happens to the pass rate and everything if we remove the gold EMA3 and Donchian". Base = Best Plus 16 as built today (SWAP_LONG streams).
Variants: NO_EMA3, NO_DONCH, NO_BOTH. Same engines / settings as addc.py (2-Step $25k 0.25% both phases + 2026 path; 1-Step $25k one-click P1). -> REMOVE.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); import addc as A
O = A.O; DROP = {'NO_EMA3': {'ema3'}, 'NO_DONCH': {'donchian-scalper-xau'}, 'NO_BOTH': {'ema3', 'donchian-scalper-xau'}}


def main():
    P = H / 'REMOVE.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
    for w in ('IN', 'OOS'):
        d = json.loads((O / f'INPUTS-CMP_BP18_{w}_SWAP_LONG.json').read_text())
        for v, drop in DROP.items():
            cs = [c for c in d['candidates'] if c['ea'] not in drop]; f = O / f'INPUTS-CMP_BP18_{w}_{v}.json'
            if not f.exists(): f.write_text(json.dumps(dict(d, candidates=cs)), encoding='utf-8')
            OUT.setdefault('streams', {})[f'{v} {w}'] = dict(trades=len(cs), R=round(sum(R(c) for c in cs), 1))
    win = {'IN': (date(2022, 1, 3), date(2025, 12, 15)), 'OOS': (date(2020, 1, 2), date(2021, 6, 30))}
    for v in DROP:
        for w in ('IN', 'OOS'):
            fname = f'CMP_BP18_{w}_{v}'; k2 = f'2-Step | {v} | {w}'
            if k2 not in OUT:
                ss = A.F2.starts(*win[w])
                with ProcessPoolExecutor(11, initializer=A.init2, initargs=(fname,)) as ex:
                    res = A.F2.summ(list(ex.map(A.F2.one, [(s, (.0025, 0, 0, 1), (.0025, 0, 0, 0)) for s in ss], chunksize=24)))
                    if w == 'IN': p = ex.submit(A.B2.path2026, .0025).result(); res['path2026'] = {x: p[x] for x in ('events', 'challenges', 'paid', 'net')}
                OUT[k2] = res; P.write_text(json.dumps(OUT, indent=1, default=str)); print(k2, flush=True)
            k1 = f'1-Step | {v} | {w}'
            if k1 not in OUT:
                a, b, _ = A.CP.WIN[w]; ss = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
                with ProcessPoolExecutor(11, initializer=A.CP.init, initargs=(fname, w)) as ex:
                    res = list(ex.map(A.CP.one, [(A.CP.P1, d_) for d_ in ss], chunksize=16))
                OUT[k1] = A.CP.summ(res); P.write_text(json.dumps(OUT, indent=1, default=str)); print(k1, flush=True)
    print('DONE')


if __name__ == '__main__': main()
