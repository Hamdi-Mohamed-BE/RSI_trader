"""Owner 2026-12-27: "run the FTMO results changes and what it changes on the profiles current and steady 12". Per-EA FTMO adjustment from the native FTMO-vs-Exness runs (compare.py):
adj = (sum R on FTMO prices - sum R on Exness prices) / trades on Exness, same compare window (US100 EAs from 2021-10; Gold Channel Breakout from 2022-01 because FTMO gold data before
~Sep 2021 is suspect). Applied to every trade of that lane of the installed streams (Best 1-Step Add Range Breakout 2026-12-26 CUR_SW_EMA3 / STD_SW_EMA3) as a cost, plus 0.008R live
FTMO slippage (FTMO Live Costs 2026-12-26). MEAS = measured both ways; CONS = only FTMO losses counted (gains set to 0).
Outputs: ADJ.json; INPUTS-FT_*.json (gitignored); history sim (every weekday start 2020-01-01 -> 2025-12-15, guarded FTMO 1-Step $100k 0.5%, same engine / summ / 2026 path as
Best 1-Step Add Range Breakout study.py) -> SIM-FT_*.json. Run from AAA EAs/EA store: uv run --with numpy --with matplotlib python "<this>" build|sim [workers]"""
import copy, importlib.util, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; SRCD = B / 'Best 1-Step Add Range Breakout 2026-12-26'; BPS = B / 'Best Profile Search 2026-12-25'
LANE = {'nasdaq-5m-candle-momentum': 'nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum': 'usdjpy-london-open-momentum', 'us100-selective-orb-v3': 'us100-selective-orb-v3',
        'xau-rsi-vwap': 'xau-rsi-vwap', 'orb-volume-profile-volume-confirmed': 'orb-volume-profile-volume-confirmed', 'overnight-bias-orb': 'overnight-bias-orb',
        'gold-breakout-ql-a': 'gold-breakout-ql', 'twin-mom': 'morning-momentum', 'usdjpy-gotobi': 'usdjpy-gotobi', 'viewer-ndq-nx': 'nasdaq-efficiency-breakout',
        'donchian-scalper-xau': 'donchian-scalper', 'range-breakout-gold': 'range-breakout-gold', 'nq-box-b2': 'nq-box-b2', 'btc-gold-breakout-ql': 'btc-gold-breakout'}
SLIP = 0.008; STREAMS = {'CUR': 'CUR_SW_EMA3', 'STD': 'STD_SW_EMA3'}


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def ep(s): return datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()


def adj():
    C = load('cmp', H / 'compare.py'); out = {}
    for e in C.RN.entries():
        k = e['key']; a = ep('2022-01-01' if k == 'gold-breakout-ql' else C.cstart(e)); b = ep(C.RN.END)
        R = {f: [t['R'] for t in C.rows(f'{k}-{f}', e['canonical']) if a <= t['op'] < b] for f in ('EXNESS', 'FTMO')}
        out[k] = dict(window_start=datetime.fromtimestamp(a, timezone.utc).date().isoformat(), ex_trades=len(R['EXNESS']), ex_R=round(sum(R['EXNESS']), 2), ftmo_trades=len(R['FTMO']),
                      ftmo_R=round(sum(R['FTMO']), 2), adj_per_trade=round((sum(R['FTMO']) - sum(R['EXNESS'])) / len(R['EXNESS']), 4))
        print(k, out[k], flush=True)
    (H / 'ADJ.json').write_text(json.dumps(out, indent=1)); return out


def build():
    A = adj()
    for p, s in STREAMS.items():
        d = json.loads((SRCD / f'INPUTS-{s}.json').read_text())
        for mode in ('MEAS', 'CONS'):
            x = copy.deepcopy(d)
            for c in x['candidates']:
                a = A[LANE[c['ea']]]['adj_per_trade']; a = min(a, 0.0) if mode == 'CONS' else a
                c['unit_commission'] += (a - SLIP) * c['unit_risk']
            x['_note'] = f'{s} with FTMO per-EA adjustment ({mode}) + {SLIP}R slippage (ftmo_sim.py)'
            (H / f'INPUTS-FT_{p}_{mode}.json').write_text(json.dumps(x, separators=(',', ':')), encoding='utf-8'); print('built', p, mode, flush=True)


F = None


def init(stream):
    global F
    SIM = load('bps_sim', BPS / 'sim.py'); SIM.S = H; F = SIM.setup(stream, 0, 0)


def one(a):
    d, guard = a; FP = F.FP; DAY = 86400
    if FP.EV is None: FP.load()
    FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; FP.PAYS = []
    t0 = FP.pts(d); ch = FP.phase(100000, guard, t0, False, t0 + 365 * DAY); out = dict(start=d.isoformat(), ch=ch['status'])
    if ch['status'] != 'passed': return out
    pd_ = FP.pday(ch['t']); out['pass_days'] = (pd_ - d).days + 1; tf = FP.pts(pd_ + timedelta(days=3)); tend = min(tf + 3 * 365 * DAY, FP.pts(FP.END))
    FP.PAYS = []; fu = FP.phase(100000, guard, tf, True, tend); alive_end = fu['t'] if fu['status'] == 'breach' else tend
    out.update(full3y=tf + 3 * 365 * DAY <= FP.pts(FP.END), fu_end=fu['status'], alive_days=round((alive_end - tf) / DAY, 1), pays=[(round((t - tf) / DAY, 1), p) for t, p in FP.PAYS])
    return out


def sim(W):
    AD = load('addon', B / 'Best 1-Step Nasdaq Skip 2026-12-26/addon.py'); SM = load('bps_sim0', BPS / 'sim.py')
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    for p in STREAMS:
        for mode in ('MEAS', 'CONS'):
            k = f'FT_{p}_{mode}'; f = H / f'SIM-{k}.json'
            if f.exists(): continue
            with ProcessPoolExecutor(W, initializer=init, initargs=(k,)) as ex: res = list(ex.map(one, [(d, True) for d in starts], chunksize=20))
            AD.H = H; out = dict(guard=SM.summ(res), path2026=AD.path2026(k)); f.write_text(json.dumps(out, indent=1), encoding='utf-8')
            print(k, json.dumps(out['guard']['all starts']), json.dumps({a: (b['challenges'], b['paid'], b['net']) for a, b in out['path2026'].items() if 'guard' in a and 'no' not in a}), flush=True)


if __name__ == '__main__':
    {'build': lambda: build(), 'sim': lambda: sim(int(sys.argv[2]) if len(sys.argv) > 2 else 8)}[sys.argv[1]]()
