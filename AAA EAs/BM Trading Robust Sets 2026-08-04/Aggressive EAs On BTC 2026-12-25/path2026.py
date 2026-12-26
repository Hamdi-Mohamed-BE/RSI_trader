"""2026-12-25 owner: "show me 2026 run on 25k acc and 100k acc" for the BTC add-on streams. Same single 2026 path as
Guard Fit Instead Of Block 2026-12-24/month2026_25k.py (FTMO 1-Step, challenge 2026-01-01, funded 3 days after the pass, payout every
30 days, restart after a loss), guard = NEW_US2 (as installed). Streams CUR / CUR_GB / CUR_NB / CUR_GBNB. Fee $463 per challenge at
both sizes (same assumption as the earlier runs). In-sample replay. -> PATH2026.json"""
import json, importlib.util
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; G = H.parent / 'Guard Fit Instead Of Block 2026-12-24'
spec = importlib.util.spec_from_file_location('f3', G / 'full3y.py'); F3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F3); FP = F3.FP
src = F3.src
for a, b in [("net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); bal += net;",
              "net = p['lots'] * (x['unit_gross'] + x['unit_commission'] + x['unit_swap']); TR.append((t, net, p['risk'], x.get('symbol', p.get('sym')))); bal += net;")]:
    assert src.count(a) == 1, a[:70]; src = src.replace(a, b)
exec(compile(src, 'phase', 'exec'), FP.__dict__)
FP.SPEC['BTCUSD'] = (0.01, 0.01)
FEE = 463; END = FP.pts(date(2026, 12, 15)); out = {}
for k in ('CUR', 'CUR_GB', 'CUR_NB', 'CUR_GBNB'):
    FP.SRC = H / f'INPUTS-{k}.json'; FP.EV = None; FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F3.VARS['NEW_US2']
    for size in (25000, 100000):
        M = {}; t = FP.pts(date(2026, 1, 1)); ev = []; fees = 0; trades = 0; R = 0.0; btc = [0, 0.0]
        def row(x): return M.setdefault(FP.pday(x).strftime('%Y-%m'), dict(trades=0, net=0.0, R=0.0, payout=0.0))
        def book():
            global trades, R
            for tt, net, rk, sym in FP.TR:
                r = row(tt); r['trades'] += 1; r['net'] += net; rr = net / rk if rk else 0; r['R'] += rr
                if sym == 'BTCUSD': btc[0] += 1; btc[1] += rr
        while t < END:
            fees += FEE; FP.TR = []
            ch = FP.phase(size, True, t, False, END); book()
            if ch['status'] != 'passed':
                ev.append(f"challenge {FP.pday(t)} -> {ch['status']}")
                if ch['status'] != 'breach': break
                t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
            ev.append(f"challenge {FP.pday(t)} passed {FP.pday(ch['t'])}"); tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []; FP.TR = []
            fu = FP.phase(size, True, tf, True, END); book()
            for tt, p in FP.PAYS: row(tt)['payout'] += p
            ev.append(f"funded {FP.pday(tf)} -> " + (f"LOST {FP.pday(fu['t'])}" if fu['status'] == 'breach' else 'alive at data end') + f", {len(FP.PAYS)} payouts ${sum(p for _, p in FP.PAYS):,.0f}")
            if fu['status'] != 'breach': break
            t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
        pays = sum(r['payout'] for r in M.values()); n = sum(r['trades'] for r in M.values()); RR = sum(r['R'] for r in M.values())
        out[f'{k}_{size}'] = dict(events=ev, challenges=fees // FEE, fees=fees, payouts=round(pays), net=round(pays - fees), trades=n, R=round(RR, 1),
                                  btc_trades=btc[0], btc_R=round(btc[1], 1),
                                  months={m: {a: round(b, 1) if isinstance(b, float) else b for a, b in r.items()} for m, r in sorted(M.items())})
        print(k, size, ev, 'payouts', round(pays), 'net', round(pays - fees), 'trades', n, 'R', round(RR, 1), 'btc', btc, flush=True)
(H / 'PATH2026.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
