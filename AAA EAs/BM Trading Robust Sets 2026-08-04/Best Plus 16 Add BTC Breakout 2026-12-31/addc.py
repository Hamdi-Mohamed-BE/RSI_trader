"""Owner 2026-12-31: "find the best way to add [the BTC prior-day breakout] into the current Best Plus 16 profile I'm using". Base = Best Plus 16 18-chart stream with the real
FTMO BTC commission (Best Plus 16 Out Of Sample 2026-12-30 INPUTS-CMP_BP18_{IN,OOS}_BTCC = BTC Commission Resim). New lane from the BTC Prior Day Breakout Optimization
engine (parity exact with ideas.py / native MT5 within 0.5%), FTMO BTC M1 prices, spread + 0.032%/side, 5-minute floating marks (IN). Variants:
 CUR (as installed) | ADD_BOTH (+ raw both sides) | ADD_LONG (+ raw long only) | ADD_BEST (+ pass-A #1, failed validation, label) | SWAP_BOTH / SWAP_LONG (instead of the BTC Gold Breakout chart).
Engines unchanged (as resim.py): 2-Step $25k firm engine 0.25% both phases (close at target, funded firm limits, 80%, fee refunded) + 2026 path; 1-Step $25k compare.py P1 (installed guard).
Not modelled: pending-order reservation of the new lane's stop orders in the guard caps, news / gap blocks. IN starts 2022-01-03 -> 2025-12-15, OOS starts 2020-01-02 -> 2021-06-30. -> RESULTS.json"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; O = B / 'Best Plus 16 Out Of Sample 2026-12-30'
sys.path.insert(0, str(O)); sys.path.insert(0, str(B / 'Three Profiles 2026-12-24/firm_guards'))
import ftmo2step as F2, best2s as B2, compare as CP
COM = 0.00032
CFG = {'BOTH': [0, 24, 20, 23, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 'LONG': [0, 24, 20, 23, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0],
       'BEST': [8, 12, 20, 23, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0]}
VAR = {'ADD_BOTH': ('BOTH', False), 'ADD_LONG': ('LONG', False), 'ADD_BEST': ('BEST', False), 'SWAP_BOTH': ('BOTH', True), 'SWAP_LONG': ('LONG', True)}


def lane(key, w0, w1, marks):
    sys.path.insert(0, str(B / 'BTC Prior Day Breakout Optimization 2026-12-31')); import engine as E
    et, rv, cv, sv, xt, dist, fv, xv = E.run_ledger(CFG[key]); out = []
    for q in range(len(et)):
        if not (w0 <= et[q] < w1): continue
        side = int(sv[q]); f, x, R = float(fv[q]), float(xv[q]), float(dist[q]); mk = []
        if marks:
            for t in range(int(et[q]) - int(et[q]) % 300 + 300, int(xt[q]), 300):
                k = int(np.searchsorted(E.T, t, side='right')) - 1; px = E.C[k] + (E.S[k] if side < 0 else 0); mk.append([t, (px - f) * side])
        out.append(dict(id=f'btc-pdhl-{key.lower()}|{q}', ea=f'btc-pdhl-{key.lower()}', symbol='BTCUSD', position_id=900000 + q, op=int(et[q]), cl=max(int(xt[q]), int(et[q]) + 1),   # 2026-12-31 fix: same-second stop-outs (cl == op) were processed close-before-open -> position stuck open forever
                        
                        side='Long' if side > 0 else 'Short', open_price=f, close_price=x, sl=f - side * R, tp=0.0, unit_risk=R, source_volume=1.0, entry_unit_cost=0.0,
                        unit_gross=(x - f) * side, unit_commission=-COM * (f + x), unit_swap=0.0, marks=mk, end_censored=False, source_forced_close_epoch=None, partial_exits=0))
    return out


def build():
    info = {}
    for w in ('IN', 'OOS'):
        d = json.loads((O / f'INPUTS-CMP_BP18_{w}_BTCC.json').read_text()); w0, w1 = d['year_begin_epoch'], d['year_end_exclusive_epoch']
        R = lambda c: (c['unit_gross'] + c['unit_commission'] + c['unit_swap']) / c['unit_risk']  # noqa: E731
        info[f'CUR {w}'] = dict(trades=len(d['candidates']), R=round(sum(R(c) for c in d['candidates']), 1))
        lanes = {k: lane(k, w0, w1, w == 'IN') for k in CFG}
        for v, (k, swap) in VAR.items():
            base = [c for c in d['candidates'] if not (swap and c['ea'] == 'btc-gold-breakout-ql')]; cs = sorted(base + lanes[k], key=lambda c: c['op'])
            (O / f'INPUTS-CMP_BP18_{w}_{v}.json').write_text(json.dumps(dict(d, candidates=cs)), encoding='utf-8')
            info[f'{v} {w}'] = dict(trades=len(cs), R=round(sum(R(c) for c in cs), 1), lane_trades=len(lanes[k]), lane_R=round(sum(R(c) for c in lanes[k]), 1))
        print(w, json.dumps({k: v for k, v in info.items() if k.endswith(w)}), flush=True)
    return info


def init2(fname):
    from firm_engine import load
    f = O / f'INPUTS-{fname}.json'; E = load(f); F2.G.update(E=E, D0=date.fromisoformat(json.loads(f.read_text())['window'][0]), first=np.searchsorted(E['day'], np.arange(E['nd'] + 1)))


def main():
    P = H / 'RESULTS.json'; OUT = json.loads(P.read_text()) if P.exists() else {}
    if 'streams' not in OUT: OUT['streams'] = build(); P.write_text(json.dumps(OUT, indent=1, default=str))
    win = {'IN': (date(2022, 1, 3), date(2025, 12, 15)), 'OOS': (date(2020, 1, 2), date(2021, 6, 30))}
    for v in ['CUR'] + list(VAR):
        for w in ('IN', 'OOS'):
            fname = f'CMP_BP18_{w}_' + ('BTCC' if v == 'CUR' else v); k2 = f'2-Step | {v} | {w}'
            if k2 not in OUT:
                ss = F2.starts(*win[w])
                with ProcessPoolExecutor(11, initializer=init2, initargs=(fname,)) as ex:
                    res = F2.summ(list(ex.map(F2.one, [(s, (.0025, 0, 0, 1), (.0025, 0, 0, 0)) for s in ss], chunksize=24)))
                    if w == 'IN': p = ex.submit(B2.path2026, .0025).result(); res['path2026'] = {x: p[x] for x in ('events', 'challenges', 'paid', 'net')}
                OUT[k2] = res; P.write_text(json.dumps(OUT, indent=1, default=str)); print(k2, json.dumps(res, default=str)[:600], flush=True)
            k1 = f'1-Step | {v} | {w}'
            if k1 not in OUT:
                a, b, _ = CP.WIN[w]; ss = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
                with ProcessPoolExecutor(11, initializer=CP.init, initargs=(fname, w)) as ex:
                    res = list(ex.map(CP.one, [(CP.P1, d) for d in ss], chunksize=16))
                OUT[k1] = CP.summ(res); P.write_text(json.dumps(OUT, indent=1, default=str)); print(k1, json.dumps(OUT[k1], default=str)[:600], flush=True)
    print('DONE')


if __name__ == '__main__': main()
