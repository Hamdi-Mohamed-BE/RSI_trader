"""GBPJPY Monday raw (RULES.md). Run from AAA EAs/EA store: uv run --with numpy --with matplotlib python "<this>" run | report"""
import gzip, importlib.util, json, os, shutil, sys
from datetime import datetime
from pathlib import Path
import numpy as np
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; FXD = B / 'FX Time Of Day Reels Raw 2026-12-24'; EX5 = FXD / 'EA/FX Time Window Research EA.ex5'
SYM, START, END = 'GBPJPY.ftm2', '2020-01-01', '2026-12-29'; COM = 5.0
INP = dict(InpMode='0', InpClock='1', InpEntryMin='240', InpExitMin='960', InpDays='1', InpSide='1', InpLots='1.0')


def run():
    s = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(s); s.loader.exec_module(NI)
    NI.H = H; b = NI.harness(); assert not b.isolated_running(), 'tester busy'; dest = b.TESTER / 'MQL5/Experts/CalyxFXTime'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'fxtime.ex5')
    b.CONFIG.update(model=1, end_date=END.replace('-', '.'), periods={'all': START.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=7200, period='M1', expert_dir='CalyxFXTime', expert_file='fxtime.ex5', controls={}, common_inputs={}, variants={'MAIN': {'label': 'MAIN', 'inputs': INP}})
    b.run_case(SYM, 'MAIN', 'all'); print('RUN DONE')


def stats(x, a, z):
    x = [r for r in x if a <= r['op'][:10] < z]
    if not x: return dict(trades=0)
    rv = [r['r'] for r in x]; W = [v for v in rv if v > 0]; L = [v for v in rv if v <= 0]; eq = np.cumsum(rv); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]))
    mo = (datetime.fromisoformat(z) - datetime.fromisoformat(a)).days / 30.4375
    return dict(trades=len(x), per_month=round(len(x) / mo, 2), per_day=round(len(x) / mo / 21.74, 3), R=round(sum(rv), 2), PF=round(sum(W) / -sum(L), 2) if L else None,
                win=round(100 * len(W) / len(x), 1), avg_win_R=round(np.mean(W), 3) if W else 0, avg_loss_R=round(np.mean(L), 3) if L else 0, closed_dd_R=round(dd, 2),
                usd_1lot=round(sum(r['usd'] for r in x), 0), best_R=round(max(rv), 2), worst_R=round(min(rv), 2))


def report():
    T = json.loads(gzip.open(H / 'native' / f'nw-{SYM}-MAIN-all' / 'trades.json.gz').read()); rows = []
    for t in sorted(T, key=lambda t: t['open_time']):
        mv = (t['close_price'] - t['open_price']) / t['open_price'] * 100; usd = t['net_profit'] - COM * t['volume']
        r1 = abs(t['gross_profit']) / abs(mv) if mv and t['gross_profit'] else 1300.0   # USD value of a 1% move for this trade (about $1.3k per lot)
        r = mv - COM * t['volume'] / r1   # price R net of spread (bars) and commission
        rows.append(dict(op=t['open_time'], cl=t['close_time'], r=r, usd=usd))
    W = {'all': (START, END), 'last 12 months': ('2025-12-29', END), 'dev 2020-2023': ('2020-01-01', '2023-12-29'), 'val 2024': ('2023-12-29', '2024-12-29'), 'OOS 2025-2026': ('2024-12-29', END)}
    out = dict(windows={k: stats(rows, *v) for k, v in W.items()}, years={str(y): stats(rows, f'{y}-01-01', f'{y + 1}-01-01' if y < 2026 else END) for y in range(2020, 2027)})
    mo = {}
    for r in rows: mo[r['op'][:7]] = mo.get(r['op'][:7], 0) + r['r']
    out['green_months'] = f"{sum(v > 0 for v in mo.values())}/{len(mo)}"; (H / 'RESULTS.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
    t = [datetime.fromisoformat(r['cl'][:19]) for r in rows]; e = np.cumsum([r['r'] for r in rows]); a = out['windows']['all']
    fig, ax = plt.subplots(figsize=(12, 5.5), dpi=140); ax.plot(t, e, color='#2a6fdb', lw=2); ax.fill_between(t, e, np.maximum.accumulate(e), color='#c0392b', alpha=0.12, lw=0); ax.axhline(0, color='#888', lw=0.6)
    ax.set_ylabel('Cumulative R (1R = 1% move)'); ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
    ax.set_title(f"GBPJPY Monday raw: buy 04:00 New York, close 16:00 New York, FTMO prices, 2020 - 28 Dec 2026\n{a['R']:+.1f}R, PF {a['PF']}, win {a['win']}%, {a['trades']} trades ({a['per_month']}/month), max DD {a['closed_dd_R']}R, 1 lot = \\${a['usd_1lot']:,.0f} after \\$5 commission", fontsize=10.5)
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
    fig.tight_layout(); fig.savefig(H / 'BALANCE.png')


if __name__ == '__main__': {'run': run, 'report': report}[sys.argv[1]]()
