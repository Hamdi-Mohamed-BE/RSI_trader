"""Owner 2026-12-26: "do it for all nasdaq EAs, find the best one for Topstep challenges". Each Nasdaq EA ALONE on its own Topstep account.
Engine = Topstep Futures Best 1-Step 2026-12-07/sim.py unchanged (rules re-read 2026-12-26 on help.topstep.com: unchanged numbers - Combine 50K/100K/150K target
$3k/$6k/$9k, EOD-trailing MLL $2k/$3k/$4.5k locking at the start, intraday touch fails, best day <= 55% of target (raises it), 2 days min, optional DLL, flat 15:10 CT,
no new entries 15:08-17:00 CT; XFA MLL -> $0 after the first payout, Standard 5 x $150 days / 50% / caps $2k-$5k, Consistency 3 days / 40% / caps $3k-$6k, 90% split).
Anything still open at 15:10 CT is closed at the last 5-minute mark (the engine's rule), entries in the blocked window are skipped.
Streams: frozen native-MT5 candidate files used by the FTMO sims (Exness USTEC CFD, 5-minute floating marks); RR variants of Nasdaq 5M from this study's
native runs (USTEC.exm1, marks = 5-minute closes from the exported Exness M1 bars). CFD lot -> MNQ x2 ($2/pt). Starts: every weekday from each EA's first trade
(2020-01 or 2021-10) to 2026-12-14; Combine horizon 120 trading days, XFA 250. Fees: Standard path $49/$99/$199 a month + $149 activation."""
import gzip, importlib.util, json, sys
from datetime import date
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('ts', B / 'Topstep Futures Best 1-Step 2026-12-07/sim.py'); TS = importlib.util.module_from_spec(s); s.loader.exec_module(TS)
TS.ALL = TS.tdays('2020-01-02', '2026-12-14')
SEGS = {'all': ('2020-01-02', '2026-12-14'), '2022-2023': ('2022-01-01', '2024-01-01'), '2024-2026': ('2024-01-01', '2026-12-14')}
SRC = {'Aggressive Top EAs 2026-12-24/INPUTS-AGG.json': None, 'Aggressive Top EAs 2026-12-24/INPUTS-CUR.json': ('us100-selective-orb-v3',),
       'Best 1-Step 13 Since 2019 2026-12-15/INPUTS-F13S.json': ('rel-strength',), 'Best 1-Step Add Candidates 2026-12-14/INPUTS-ADD3.json': ('turnaround-tuesday',),
       'Best 1-Step Add Candidates 2026-12-14/INPUTS-CN3.json': ('us100-month-end-flow',), 'Best 1-Step Add Candidates 2026-12-14/INPUTS-CN8.json': ('us100-orb-new-york-m30', 'dmc-fresh-reaction-us100'),
       'Best 1-Step Add Candidates 2026-12-14/INPUTS-X_NASDAQOVERNIGH.json': None, 'Best 1-Step Add Candidates 2026-12-14/INPUTS-X_NOISEAREA.json': None,
       'Best 1-Step Add Candidates 2026-12-14/INPUTS-X_SELLNASDAQ15MI.json': None, 'Best 1-Step Add Candidates 2026-12-14/INPUTS-X_US100H1ORB13UT.json': None,
       'Best 1-Step Add Larry Williams 2026-12-23/INPUTS-ADD_LW.json': ('larry-williams-breakout',), 'Best 1-Step Add NQ Box 2026-12-23/INPUTS-ADD_A.json': ('nq-box-plain',),
       'Best 1-Step Add NQ Box 2026-12-23/INPUTS-ADD_B.json': ('nq-box-trend',)}
BARS = np.load(B / 'Best 1-Step Since 2019 2026-12-15/bars/USTEC_m1.npy')


def streams():
    out = {}
    for f, keep in SRC.items():
        d = json.loads((B / f).read_text(encoding='utf-8'))
        for c in d['candidates']:
            if c['symbol'] != 'USTEC' or (keep and c['ea'] not in keep): continue
            if c['ea'] in out and out[c['ea']][1] != f: continue
            out.setdefault(c['ea'], ([], f))[0].append(c)
    out = {k: v[0] for k, v in out.items()}
    # Nasdaq 5M RR variants from this study's native runs
    G = {'__file__': str(H / 'analyze.py'), '__name__': 'x'}; exec((H / 'analyze.py').read_text(encoding='utf-8').split('# ---------------- Topstep')[0], G)
    for k in ('CUR_FLAT', 'TP0.5_FLAT', 'TP0.75_FLAT', 'TP1.0_FLAT', 'TP1.5_FLAT', 'CUR', 'TP0.5', 'TP1.0'):
        if not G['ndir'](k).exists(): continue
        _, P = G['ledger'](k); L = []
        for i, p in enumerate(P):
            if p['sl'] <= 0: continue
            cl = max(e[0] for e in p['exits']); px = sum(e[1] * e[2] for e in p['exits']) / sum(e[2] for e in p['exits']); end = any('end of test' in e[4] for e in p['exits'])
            a, z = np.searchsorted(BARS[:, 0], p['op'], 'right'), np.searchsorted(BARS[:, 0], cl, 'left')
            mk = [[float(b[0] + 60), float((b[4] - p['fill']) * p['side'])] for j, b in enumerate(BARS[a:z]) if (int(b[0]) // 60 + 1) % 5 == 0]
            L.append(dict(id=f'{k}-{i}', ea=f'n5-{k}', symbol='USTEC', op=p['op'], cl=cl, open_price=p['fill'], unit_risk=abs(p['fill'] - p['sl']),
                          unit_gross=(px - p['fill']) * p['side'], marks=mk, end_censored=end))
        out[f'n5-{k}'] = L
    return out


def run(ea, C, budgets=(200, 300, 400, 500), sizes=('50K',)):
    p = H / f'_tmp-{ea}.json'; p.write_text(json.dumps(dict(candidates=C))); TS.SRC = p; T, info = TS.trades(); p.unlink()
    first = min(r['day'] for r in T); res = {}
    for size in sizes:
        P = TS.SIZES[size]
        for budget in budgets:
            for stress in (False, True):
                rows, _ = TS.day_rows(T, budget, P['cap'], P['dll'], stress); xr, _ = TS.day_rows(T, budget, P['xcap'], P['dll'], stress)
                for dll in (False, True):
                    key = f"{size}|${budget}|{'DLL' if dll else 'noDLL'}|{'stress' if stress else 'base'}"
                    rec = dict(trades=sum(r[3] for r in rows.values()), skipped=sum(r[4] for r in rows.values()), forced_flat=sum(v['forced'] for v in info.values()))
                    for sg, (a, b) in SEGS.items():
                        a = max(date.fromisoformat(a), first); idx = [i for i, d in enumerate(TS.ALL) if a <= d < date.fromisoformat(b)]
                        rec[f'combine|{sg}'] = TS.summ_c([TS.combine(rows, i, P, dll) for i in idx])
                        for path in ('standard', 'consistency'):
                            rec[f'xfa {path}|{sg}'] = TS.summ_x([TS.xfa(xr, i, P, path, dll) for i in idx])
                            rec[f'xfa {path}-keep|{sg}'] = TS.summ_x([TS.xfa(xr, i, P, path, dll, keep=P['mll']) for i in idx])   # never pay below one MLL of cushion
                    res[key] = rec
    return dict(first_day=str(first), n_trades=len(T), per_month=round(len(T) / max(1, (TS.ALL[-1] - first).days / 30.44), 1), info=info, results=res)


def _job(a): return a[0], run(*a)


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    S = streams(); only = sys.argv[1:]; OUT = {}
    with ProcessPoolExecutor(8) as ex: done = dict(ex.map(_job, [(ea, C) for ea, C in S.items() if not only or ea in only]))
    for ea in done:
        OUT[ea] = done[ea]; r = OUT[ea]['results']
        best = max(r, key=lambda k: (r[k]['combine|all'] or {}).get('pass_120', 0) - (r[k]['combine|all'] or {}).get('fail_120', 0) if 'base' in k else -999)
        print(f"{ea:32s} n {OUT[ea]['n_trades']} ({OUT[ea]['per_month']}/mo) from {OUT[ea]['first_day']} best {best} C {r[best]['combine|all']} X {r[best]['xfa standard-keep|all']}", flush=True)
    (H / 'TOPSTEP_ALL.json').write_text(json.dumps(OUT, indent=1, default=str), encoding='utf-8'); print('saved')
