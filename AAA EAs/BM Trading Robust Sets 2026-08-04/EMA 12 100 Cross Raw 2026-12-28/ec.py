"""EMA 12/100 cross raw (RULES.md). From AAA EAs/EA store: uv run --with numpy --with matplotlib python "<this>" run | report"""
import gzip, importlib.util, json, os, shutil, sys
from datetime import datetime
from pathlib import Path
import numpy as np
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; EX5 = H / 'EA/EMA Cross Research EA.ex5'; END = '2026-12-29'; TF = os.environ.get('TF', 'H1'); NAT = 'native' if TF == 'H1' else f'native-{TF}'; SUF = '' if TF == 'H1' else f'_{TF}'
RUNS = [('BTCUSD.ftm2', '2020-01-01', END), ('XAUUSD.ftm2', '2020-01-01', END), ('XAUUSD.d21', '2021-01-01', '2022-01-01'), ('US100.h20', '2020-01-01', END)]
COM = {'BTC': 4.375, 'XAU': 6.0, 'US1': 0.0}


def run():
    s = importlib.util.spec_from_file_location('ni', B / 'Nasdaq EAs On Other Indices 2026-12-23/run.py'); NI = importlib.util.module_from_spec(s); s.loader.exec_module(NI)
    NI.H = H; b = NI.harness(); b.OUT = H / NAT; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); assert not b.isolated_running(), 'tester busy'; dest = b.TESTER / 'MQL5/Experts/CalyxEMA12x100'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(EX5, dest / 'ema12x100.ex5')
    for sym, a, z in RUNS:
        b.CONFIG.update(model=1, end_date=z.replace('-', '.'), periods={'all': a.replace('-', '.')}, deposit=100000, currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                        timeout_seconds=7200, period=TF, expert_dir='CalyxEMA12x100', expert_file='ema12x100.ex5', controls={}, common_inputs={}, variants={'MAIN': {'label': 'MAIN', 'inputs': dict(InpFast='12', InpSlow='100', InpNotional='100000')}})
        b.run_case(sym, 'MAIN', 'all')
    print('RUN DONE')


def trades(name):
    T = json.loads(gzip.open(H / NAT / f'nw-{name}-MAIN-all' / 'trades.json.gz').read()); out = []
    for t in T:
        r1 = 0.01 * abs(t['gross_profit'] / ((t['close_price'] - t['open_price']) / t['open_price'])) if t['close_price'] != t['open_price'] and t['gross_profit'] else 1000.0   # USD of a 1% move
        usd = t['net_profit'] - COM[name[:3]] * t['volume']; out.append(dict(op=t['open_time'], cl=t['close_time'], side=t['side'], r=usd / r1, usd=usd, swap=t['swap']))
    return out


def stats(x):
    if not x: return dict(trades=0)
    rv = np.array([t['r'] for t in x]); eq = np.cumsum(rv); dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq])); mo = 83.9
    W = rv[rv > 0]; L = rv[rv <= 0]
    return dict(trades=len(rv), per_month=round(len(rv) / mo, 2), per_day=round(len(rv) / mo / 21.74, 3), R=round(float(rv.sum()), 1), PF=round(float(W.sum() / -L.sum()), 2) if len(L) else None,
                win=round(100 * len(W) / len(rv), 1), avg_win_R=round(float(W.mean()), 2) if len(W) else 0, avg_loss_R=round(float(L.mean()), 2) if len(L) else 0, closed_dd_R=round(dd, 1),
                usd=round(sum(t['usd'] for t in x)), swap_usd=round(sum(t['swap'] for t in x)), best_R=round(float(rv.max()), 2), worst_R=round(float(rv.min()), 2))


def report():
    A = {'BTCUSD': trades('BTCUSD.ftm2'), 'XAUUSD': [t for t in trades('XAUUSD.ftm2') if not t['op'].startswith('2021')] + trades('XAUUSD.d21'), 'US100': trades('US100.h20')}
    out = {}
    for k, x in A.items():
        x.sort(key=lambda t: t['op']); yrs = {str(y): stats([t for t in x if t['op'].startswith(str(y))]) for y in range(2020, 2027)}
        out[k] = dict(all=stats(x), last12m=dict(stats([t for t in x if t['op'] >= '2025-12-29']), per_month_12m=round(len([t for t in x if t['op'] >= '2025-12-29']) / 12, 1)), longs=stats([t for t in x if t['side'] == 'Long']), shorts=stats([t for t in x if t['side'] == 'Short']),
                      years={y: dict(trades=v['trades'], R=v.get('R')) for y, v in yrs.items()})
    (H / f'RESULTS{SUF}.json').write_text(json.dumps(out, indent=1)); print(json.dumps({k: dict(all=v['all'], last12m=v['last12m'], years=v['years'], longs=v['longs']['R'], shorts=v['shorts']['R']) for k, v in out.items()}, indent=1))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
    fig, ax = plt.subplots(figsize=(12.5, 6), dpi=140); cols = {'BTCUSD': '#e8890c', 'XAUUSD': '#c9a227', 'US100': '#2a6fdb'}
    for k, x in A.items():
        t = [datetime.fromisoformat(z['cl'][:19]) for z in x]; e = np.cumsum([z['r'] for z in x]); a = out[k]['all']
        ax.plot(t, e, color=cols[k], lw=2, label=f"{k}: {a['R']:+.1f}R, PF {a['PF']}, {a['trades']} trades ({a['per_month']}/month), win {a['win']}%, max DD {a['closed_dd_R']}R")
    ax.axhline(0, color='#999', lw=0.6); ax.set_ylabel('Cumulative R (1R = 1% move on $100k notional)'); ax.xaxis.set_major_locator(md.YearLocator()); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
    for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
    ax.legend(loc='upper left', frameon=False, fontsize=9.5); ax.set_title(f'EMA 12 / 100 cross, {TF}, always in the market (stop and reverse), FTMO prices, 2020 - latest', fontsize=11)
    fig.tight_layout(); fig.savefig(H / f'BALANCE{SUF}.png')


if __name__ == '__main__': {'run': run, 'report': report}[sys.argv[1]]()
