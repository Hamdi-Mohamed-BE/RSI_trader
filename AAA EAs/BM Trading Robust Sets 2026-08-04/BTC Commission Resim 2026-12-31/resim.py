"""Owner 2026-12-31: re-run the FTMO sims with the REAL FTMO BTCUSD commission (measured on the 2-Step account: 0.032% of notional per side; streams had the
Exness $4.375 / lot round trip) and decide whether to keep the BTC chart. Variants per stream: ORIG (as before), BTCC (BTC commission = -0.00032 x (open + close)
per lot), NOBTC (BTC chart removed). Streams = Best Plus 16 Out Of Sample 2026-12-30 CMP_{STD,BP18}_{IN,OOS} (FTMO prices; OOS = 2017-21 data).
Engines unchanged: 2-Step $25k firm engine (ftmo2step.py, close at target, funded firm limits, 80%, fee refunded), 1-Step $25k compare.py (installed guard NEW_US2,
trailing floor; Steady 0.5% / Best Plus 16 0.25% challenge + 0.20% funded). IN starts 2022-01-03 -> 2025-12-15, OOS 2020-01-02 -> 2021-06-30, + 2026 2-Step path. -> RESULTS.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; O = H.parent / 'Best Plus 16 Out Of Sample 2026-12-30'
sys.path.insert(0, str(O)); sys.path.insert(0, str(H.parent / 'Three Profiles 2026-12-24/firm_guards'))
import ftmo2step as F2, best2s as B2, compare as CP
BTC = 'BTCUSD'; COM = 0.00032


def build():
    info = {}
    for nm in ('STD', 'BP18'):
        for w in ('IN', 'OOS'):
            d = json.loads((O / f'INPUTS-CMP_{nm}_{w}.json').read_text()); bt = [c for c in d['candidates'] if c['symbol'] == BTC]
            R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
            new = [dict(c, unit_commission=-COM * (c['open_price'] + c['close_price'])) if c['symbol'] == BTC else c for c in d['candidates']]
            info[f'{nm} {w}'] = dict(btc_trades=len(bt), btc_R_orig=round(sum(R(c) for c in bt), 1), btc_R_real=round(sum(R(c) for c in new if c['symbol'] == BTC), 1),
                                     total_R_orig=round(sum(R(c) for c in d['candidates']), 1), total_R_real=round(sum(R(c) for c in new), 1))
            for tag, cs in (('BTCC', new), ('NOBTC', [c for c in d['candidates'] if c['symbol'] != BTC])):
                f = O / f'INPUTS-CMP_{nm}_{w}_{tag}.json'
                if not f.exists(): f.write_text(json.dumps(dict(d, candidates=cs)), encoding='utf-8')
    return info


def init2(fname):
    from firm_engine import load
    f = O / f'INPUTS-{fname}.json'; E = load(f); F2.G.update(E=E, D0=date.fromisoformat(json.loads(f.read_text())['window'][0]), first=np.searchsorted(E['day'], np.arange(E['nd'] + 1)))


def main():
    P = H / 'RESULTS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}; OUT['btc_R'] = build(); P.write_text(json.dumps(OUT, indent=1, default=str))
    win = {'IN': (date(2022, 1, 3), date(2025, 12, 15)), 'OOS': (date(2020, 1, 2), date(2021, 6, 30))}
    for nm, lab in (('STD', 'Steady 12'), ('BP18', 'Best Plus 16')):
        for w in ('IN', 'OOS'):
            for tag in ('ORIG', 'BTCC', 'NOBTC'):
                fname = f'CMP_{nm}_{w}' + ('' if tag == 'ORIG' else f'_{tag}'); k2 = f'2-Step | {lab} | {w} | {tag}'
                if k2 not in OUT:
                    ss = F2.starts(*win[w]); res = {}
                    with ProcessPoolExecutor(11, initializer=init2, initargs=(fname,)) as ex:
                        for r in (.0025, .005):
                            res[f'{r*100:.2f}%'] = F2.summ(list(ex.map(F2.one, [(s, (r, 0, 0, 1), (r, 0, 0, 0)) for s in ss], chunksize=24)))
                            if w == 'IN':
                                p = ex.submit(B2.path2026, r).result(); res[f'{r*100:.2f}%']['path2026'] = {x: p[x] for x in ('events', 'challenges', 'paid', 'net')}
                    OUT[k2] = res; P.write_text(json.dumps(OUT, indent=1, default=str)); print(k2, json.dumps(res), flush=True)
                k1 = f'1-Step | {lab} | {w} | {tag}'
                if k1 not in OUT:
                    a, b, _ = CP.WIN[w]; ss = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
                    with ProcessPoolExecutor(11, initializer=CP.init, initargs=(fname, w)) as ex:
                        res = list(ex.map(CP.one, [(CP.STDC if nm == 'STD' else CP.P1, d) for d in ss], chunksize=16))
                    OUT[k1] = CP.summ(res); P.write_text(json.dumps(OUT, indent=1, default=str)); print(k1, json.dumps(OUT[k1]), flush=True)
    print('DONE')


if __name__ == '__main__': main()
