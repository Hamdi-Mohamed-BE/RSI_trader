"""2026-12-26 owner: "after nasdaq 5m changes what if we just add NQ box and BTC QL? show me guarded and no guarded performance".
Streams (Best Profile Search 2026-12-25 pool; Nasdaq lane = NSKIP from this folder, weekend flat applied):
  SK_CUR = installed 12 EAs with Nasdaq 5M SKIP (the new deployed profile)
  SK_ADD = SK_CUR + NQ Box B2 + Gold Breakout QL on BTCUSD weekdays only (the Steady 12 lanes, INPUTS-P3_WD)
Engine = Best Profile Search sim.py (installed guard NEW_US2 + Gold Breakout pending pair reservations incl. the BTC pair); no guard = same replay with guard off.
FTMO 1-Step $100k 0.5%, every weekday start 2020-01-01 -> 2025-12-15, payout every 30 d, 3-year funded totals; plus the 2026 single path ($100k / $25k). In-sample.
Run from AAA EAs/EA store: uv run --with numpy python "<this>" [workers]  -> ADDON.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent; BPS = B / 'Best Profile Search 2026-12-25'; NAS = 'nasdaq-5m-candle-momentum'


def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


def streams():
    cur = json.loads((BPS / 'INPUTS-CUR.json').read_text()); wd = json.loads((BPS / 'INPUTS-P3_WD.json').read_text()); sk = json.loads((H / 'INPUTS-NSKIP.json').read_text())
    nas = [c for c in sk['candidates'] if c['ea'] == NAS]; base = [c for c in cur['candidates'] if c['ea'] != NAS]
    add = [c for c in wd['candidates'] if c['ea'] in ('nq-box-b2', 'btc-gold-breakout-ql')]
    print('Nasdaq skip lane', len(nas), '| NQ B2', sum(c['ea'] == 'nq-box-b2' for c in add), '| BTC GB weekdays', sum(c['ea'] == 'btc-gold-breakout-ql' for c in add))
    for k, x in (('SK_CUR', base + nas), ('SK_ADD', base + nas + add)):
        (H / f'INPUTS-{k}.json').write_text(json.dumps(dict(cur, candidates=sorted(x, key=lambda c: (c['op'], c['ea'])), _note=k)), encoding='utf-8')


SIM = None


def init(stream):
    global SIM, F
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


def path2026(stream):
    init(stream); FP = F.FP; FP.load(); DAY = 86400; END = FP.pts(date(2026, 12, 15)); res = {}
    for C, fee in ((100000, 463), (25000, 230)):
        for guard in (True, False):
            FP.FIT, FP.SPACING, FP.BESTCAP, FP.US2 = F.VARS['NEW_US2']; t = FP.pts(date(2026, 1, 1)); ev = []; fees = 0; paid = 0.0
            while t < END:
                fees += fee; ch = FP.phase(C, guard, t, False, END)
                if ch['status'] != 'passed':
                    ev.append(f"challenge {FP.pday(t)} -> {ch['status']}" + (f" {FP.pday(ch['t'])}" if ch['status'] == 'breach' else ''))
                    if ch['status'] != 'breach': break
                    t = FP.pts(FP.pday(ch['t']) + timedelta(days=1)); continue
                ev.append(f"challenge {FP.pday(t)} -> PASSED {FP.pday(ch['t'])}"); tf = FP.pts(FP.pday(ch['t']) + timedelta(days=3)); FP.PAYS = []
                fu = FP.phase(C, guard, tf, True, END)
                for tt, p in FP.PAYS: ev.append(f"  payout {FP.pday(tt)} ${p:,.0f}"); paid += p
                ev.append(f"  funded {FP.pday(tf)} -> " + (f"LOST {FP.pday(fu['t'])}" if fu['status'] == 'breach' else 'alive at data end'))
                if fu['status'] != 'breach': break
                t = FP.pts(FP.pday(fu['t']) + timedelta(days=1))
            res[f"{C // 1000}k {'guard' if guard else 'no guard'}"] = dict(events=ev, challenges=fees // fee, paid=round(paid), net=round(paid - fees))
    return res


if __name__ == '__main__':
    streams(); W = int(sys.argv[1]) if len(sys.argv) > 1 else 10; SM = load('bps_sim0', BPS / 'sim.py'); OUT = {}
    starts = [d for d in (date(2020, 1, 1) + timedelta(days=i) for i in range((date(2025, 12, 15) - date(2020, 1, 1)).days)) if d.weekday() < 5]
    for k in ('SK_CUR', 'SK_ADD'):
        for guard in (True, False):
            with ProcessPoolExecutor(W, initializer=init, initargs=(k,)) as ex: res = list(ex.map(one, [(d, guard) for d in starts], chunksize=20))
            name = f'{k} {"guard" if guard else "no guard"}'; OUT[name] = SM.summ(res); print(name, json.dumps(OUT[name]['all starts']), flush=True)
        OUT[f'{k} path2026'] = path2026(k); print(k, 'path2026', json.dumps({a: (b['challenges'], b['paid'], b['net']) for a, b in OUT[f'{k} path2026'].items()}), flush=True)
    (H / 'ADDON.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8'); print('saved')
