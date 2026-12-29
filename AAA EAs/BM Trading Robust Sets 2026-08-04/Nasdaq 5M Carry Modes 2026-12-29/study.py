"""Owner 2026-12-29: "for nasdaq 5m show side by side performance from 2020: skip mode, replace, or replace only when flipped". Installed Nasdaq 5M (Packages/Best1Step no-guard EX5 + its inputs:
EMA120 trail from +0.5R, ATR6 stop, no TP), only InpCarryMode changes: 0 = SKIP (no new trade while one is open, installed since 2026-12-26), 2 = REPLACE (close the open trade, take today's
signal), 3 = FLIP_ONLY (close + take today's signal only if it is the opposite direction; same direction keeps the open trade). DI ON (installed default) and DI OFF.
US100.h20 (Dukascopy to 2021-09-20 + FTMO after, FTMO swaps; stitch_us100.py), native Model 1, $100k, 0.5% of balance, 150 ms, 2020-01-01 -> 2026-12-19 excl.
Run from AAA EAs/EA store: uv run python "<this>" run | report -> RESULTS.json, CARRY.png"""
import importlib.util, json, os, shutil, sys
from datetime import datetime, timezone
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PK = B / '_00 Live profiles/Packages/Best1Step'
E = next(e for e in json.loads((PK / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if e['key'] == 'nasdaq-5m-candle-momentum')
V = {f'{m}_{d}': (c, di) for m, c in (('SKIP', '0'), ('REPLACE', '2'), ('FLIP', '3')) for d, di in (('DION', 'true'), ('DIOFF', 'false'))}
def run():
    s = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(s); s.loader.exec_module(NI)
    NI.H = H; b = NI.harness(); b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'tester busy'
    dest = b.TESTER / 'MQL5/Experts/CalyxNasCarry'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(PK / E['expert'], dest / 'nascarry.ex5')
    for k, (c, di) in V.items():
        if (H / 'native' / k / 'trades.json.gz').exists(): continue
        inp = {x: str(y) for x, y in E['inputs'].items()}; inp.update(InpCarryMode=c, InpRequireDIAgreement=di, InpPortfolioPercent='0.5', InpCalyxNoOpposite='false', InpCalyxNewsBlock='false')
        b.CONFIG.update(model=1, end_date='2026.12.19', periods={'p': '2020.01.01'}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty', timeout_seconds=7200,
                        period='M5', expert_dir='CalyxNasCarry', expert_file='nascarry.ex5', controls={}, common_inputs={}, variants={k: {'label': k, 'inputs': inp}})
        b.run_case('US100.h20', k, 'p'); shutil.move(str(H / 'native' / f'nw-US100.h20-{k}-p'), str(H / 'native' / k)); print('DONE', k, flush=True)
def report():
    import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
    W = [('dev 2020-2023', 2020, 2024), ('val 2024', 2024, 2025), ('2025-26', 2025, 2027)]; out = {}; fig, ax = plt.subplots(1, 2, figsize=(17, 6.5))
    for k in V:
        P = sorted([p for p in BD.positions(k) if p['sl'] > 0], key=lambda p: p['op'])
        R = np.array([(p['gross'] + p['com'] + p['swap']) / (abs(p['fill'] - p['sl']) * p['vol']) for p in P]); t = [datetime.fromtimestamp(p['op'], timezone.utc) for p in P]
        e = np.cumsum(R); dd = float((np.maximum.accumulate(np.r_[0, e])[1:] - e).max()); yr = np.array([x.year for x in t]); mon = (t[-1] - t[0]).days / 30.44
        b = 100000 * np.cumprod(1 + 0.005 * R); pk = np.maximum.accumulate(np.r_[100000, b])[1:]
        months = {}; [months.__setitem__(x.strftime('%Y-%m'), months.get(x.strftime('%Y-%m'), 0) + r) for x, r in zip(t, R)]
        o = dict(trades=len(R), per_month=round(len(R) / mon, 1), per_day=round(len(R) / (mon * 21.7), 2), R=round(float(R.sum()), 1), R_per_trade=round(float(R.mean()), 3), win=round(float((R > 0).mean() * 100), 1),
                 PF=round(float(R[R > 0].sum() / -R[R < 0].sum()), 2), dd_R=round(dd, 1), R_per_DD=round(float(R.sum()) / dd, 2), ret_pct_05=round((b[-1] / 1e5 - 1) * 100, 1), closed_dd_pct_05=round(float((1 - b / pk).max() * 100), 1),
                 green_months=f"{sum(v > 0 for v in months.values())}/{len(months)}", worst_month=round(min(months.values()), 1),
                 windows={n: round(float(R[(yr >= a) & (yr < z)].sum()), 1) for n, a, z in W}, years={int(y): [int((yr == y).sum()), round(float(R[yr == y].sum()), 1)] for y in range(2020, 2027)})
        out[k] = o; print(k, json.dumps(o), flush=True)
        a = ax[0 if 'DION' in k else 1]; a.plot(t, e, lw=1.7, color={'SKIP': '#2a6fdb', 'REPLACE': '#c0392b', 'FLIP': '#27ae60'}[k.split('_')[0]],
                                                  label=f"{k.split('_')[0]}: {o['R']:+.0f}R, {o['trades']} trades ({o['per_month']}/month), PF {o['PF']}, DD {o['dd_R']}R")
    for a, n in zip(ax, ('DI ON (installed default)', 'DI OFF')): a.set_title(f'Nasdaq 5M (installed EMA120 version), {n}: cumulative R 2020-2026, FTMO-level US100', fontsize=10); a.legend(fontsize=8.5, loc='upper left'); a.grid(alpha=0.25)
    fig.tight_layout(); fig.savefig(H / 'CARRY.png', dpi=105); (H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
if __name__ == '__main__': {'run': run, 'report': report}[sys.argv[1]]()
