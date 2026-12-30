"""ICT Killzone Sweep raw (RULES.md). Run from AAA EAs/EA store: uv run --with numpy --with matplotlib python "<this>" run | report"""
import gzip, importlib.util, json, os, re, shutil, sys, time
from datetime import datetime
from pathlib import Path
import numpy as np
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; EX5 = H / 'EA/ICT Killzone Sweep Research EA.ex5'; END = '2026-12-29'
RUNS = {'US100.h20': ('2020-01-01', END), 'XAUUSD.ftm2': ('2020-01-01', END), 'XAUUSD.d21': ('2021-01-01', '2022-01-01')}
COM = {'US100.h20': 0.0, 'XAUUSD.ftm2': 6.0, 'XAUUSD.d21': 6.0}


def run():
    s = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(s); s.loader.exec_module(NI)
    NI.H = H; b = NI.harness()
    while b.isolated_running(): time.sleep(60)
    dest = b.TESTER / 'MQL5/Experts/CalyxICTK'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'ictk.ex5')
    for sym, (a_, z_) in RUNS.items():
        b.CONFIG.update(model=1, end_date=z_.replace('-', '.'), periods={'all': a_.replace('-', '.')}, deposit=10000000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=7200, period='M1', expert_dir='CalyxICTK', expert_file='ictk.ex5', controls={}, common_inputs={}, variants={'MAIN': {'label': 'MAIN', 'inputs': {}}})
        b.run_case(sym, 'MAIN', 'all')
    print('RUN DONE')


def load(sym):
    d = H / 'native' / f'nw-{sym}-MAIN-all'; T = json.loads(gzip.open(d / 'trades.json.gz').read())
    j = gzip.open(d / 'journal.txt.gz').read().decode('utf-8', 'replace'); risk = {}
    for m in re.finditer(r'ICTK_ENTRY time=(\S+ \S+) kz=(\w+) side=(\w+) price=\S+ stop=\S+ lots=\S+ risk=([\d.]+)', j): risk[m[1].replace('.', '-')[:16]] = (m[2], float(m[4]))
    rows = []
    for t in T:
        k = t['open_time'].replace('.', '-').replace('T', ' ')[:16]; kz, rk = risk.get(k, ('?', 1000.0)); usd = t['net_profit'] - COM[sym] * t['volume']
        rows.append(dict(op=t['open_time'].replace('.', '-'), cl=t['close_time'].replace('.', '-'), r=usd / rk, usd=usd, kz=kz, side=t.get('type', '')))
    return rows


def stats(x, a, z):
    x = [r for r in x if a <= r['op'][:10] < z]
    if not x: return dict(trades=0)
    rv = [r['r'] for r in x]; W = [v for v in rv if v > 0]; L = [v for v in rv if v <= 0]; eq = np.cumsum(rv); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]))
    mo = (datetime.fromisoformat(z) - datetime.fromisoformat(a)).days / 30.4375
    return dict(trades=len(x), per_month=round(len(x) / mo, 2), per_day=round(len(x) / mo / 21.74, 3), R=round(sum(rv), 1), pct_at_1pct=round(sum(rv), 1), PF=round(sum(W) / -sum(L), 2) if L else None,
                win=round(100 * len(W) / len(x), 1), avg_win_R=round(np.mean(W), 2) if W else 0, avg_loss_R=round(np.mean(L), 2) if L else 0, closed_dd_R=round(dd, 1))


def report():
    S = {'US100': load('US100.h20'), 'XAUUSD': [r for r in load('XAUUSD.ftm2') if not r['op'].startswith('2021')] + load('XAUUSD.d21')}
    out = {}
    for k, rows in S.items():
        rows.sort(key=lambda r: r['op']); o = dict(all=stats(rows, '2020-01-01', END), last_12m=stats(rows, '2025-12-29', END))
        o['years'] = {str(y): stats(rows, f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END) for y in range(2020, 2027)}
        o['london'] = stats([r for r in rows if r['kz'] == 'LON'], '2020-01-01', END); o['newyork'] = stats([r for r in rows if r['kz'] == 'NY'], '2020-01-01', END); out[k] = o
    (H / 'RESULTS.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: dict(all=v['all'], london=v['london'], newyork=v['newyork'], years={y: s.get('R') for y, s in v['years'].items()}) for k, v in out.items()}, indent=1))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
    fig, ax = plt.subplots(figsize=(12, 5.5), dpi=140)
    for (k, rows), c in zip(S.items(), ('#2a6fdb', '#d4a017')):
        a = out[k]['all']; ax.plot([datetime.fromisoformat(r['cl'][:19]) for r in rows], np.cumsum([r['r'] for r in rows]), color=c, lw=2, label=f"{k}: {a['R']:+.1f}R, PF {a['PF']}, win {a['win']}%, {a['trades']} trades ({a['per_month']}/month)")
    ax.axhline(0, color='#888', lw=0.6); ax.set_ylabel('Cumulative R (1R = $1,000 = 1%)'); ax.legend(frameon=False, loc='upper left'); ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
    ax.set_title('ICT Killzone Sweep raw: Asian range swept in London / NY killzone, close back inside -> reverse, stop at sweep extreme, 2R, out 15:55 NY\nFTMO prices (US100 Dukascopy before 2021-09, gold 2021 Dukascopy), MT5 Model 1, 2020 - latest')
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
    fig.tight_layout(); fig.savefig(H / 'BALANCE.png')


if __name__ == '__main__': {'run': run, 'report': report}[sys.argv[1]]()
