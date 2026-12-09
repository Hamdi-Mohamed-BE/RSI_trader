"""Owner 2026-12-09: "push and re run backtest show me equity curve" after the Best 1-Step FTMO change (Gold Breakout QL minimum-lot allowance 1.5x -> 2x).
Native: Best 1-Step package EX5 'Calyx Best1Step - gold-breakout-ql' with its package inputs, InpVirtualStop=true (= the FTMO guarded entry path: level held in the
EA, market entry), Exness XAUUSD M30, Model 1, $10k, 150 ms, 2021-12-09 -> 2026-12-09 (end exclusive). Sizing in the tester does not matter: every trade is
re-sized in the replay from its own journal stop.
Replay ($10k FTMO 1-Step account, Gold Breakout alone): budget = 0.5% of min($10k, balance); lots round DOWN (0.01); below 0.01: trade 0.01 if it risks <= X x the
budget, else SKIP. X = 1.5 (old Ready for FTMO) / 2 (new) / always (no-guard rule). FTMO gold commission $3 / lot / side added. Closed-balance curve; only this EA,
so the portfolio caps / daily limits are not modelled (one 0.8% trade cannot reach them alone).
Run from AAA EAs/EA store: uv run python "<this>" native | replay"""
import gzip, importlib.util, json, math, os, re, shutil, sys, time
from datetime import datetime, timezone
from pathlib import Path
os.environ['EA_STORE_DISABLE_MT5'] = '1'
H = Path(__file__).resolve().parent; B = H.parent; PKG = B / '_00 Live profiles/Packages/Best1Step'
START, END = '2021.12.09', '2026.12.09'; DEP = 10000.0; RISK = 0.005; COMM = 3.0


def harness():
    s = importlib.util.spec_from_file_location('nw', B / 'No Wick Candle Raw 2026-09-25/run_nw.py'); b = importlib.util.module_from_spec(s); s.loader.exec_module(b)
    b.ROOT = H; b.OUT = H / 'native'; b.STATUS = b.OUT / 'status.json'; b.OUT.mkdir(exist_ok=True); return b


def entry():
    return [x for x in json.loads((PKG / 'Package.json').read_text(encoding='utf-8-sig'))['entries'] if x['key'] == 'gold-breakout-ql'][0]


def native():
    b = harness(); assert not b.isolated_running(), 'tester busy'; e = entry()
    dest = b.TESTER / 'MQL5/Experts/CalyxGBQL2x'; dest.mkdir(parents=True, exist_ok=True); shutil.copy2(PKG / e['expert'], dest / 'gbql.ex5')
    vs = sys.argv[2] if len(sys.argv) > 2 else 'true'; key = 'GBQL' if vs == 'true' else 'GBQLSTOP'; model = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    key += '' if model == 1 else f'M{model}'
    inp = dict(e['inputs'], InpVirtualStop=vs)
    b.CONFIG.update(model=model, end_date=END, periods={'5y': START}, deposit=int(DEP), currency='USD', execution_delay_ms=150, profile='Calyx Research Empty',
                    timeout_seconds=14400, period='M30', expert_dir='CalyxGBQL2x', expert_file='gbql.ex5', controls={}, common_inputs={},
                    variants={key: {'label': key, 'inputs': inp}})
    b.run_case('XAUUSD', key, '5y'); print('NATIVE DONE', flush=True)


ORDER = re.compile(r'(\d{4}\.\d\d\.\d\d \d\d:\d\d:\d\d)\s+(?:CTrade::OrderSend: )?(?:market )?(buy|sell)(?: stop| limit)? ([\d.]+) (\S+)(?: at [\d.]+)? sl: ([\d.]+)')
ts = lambda s: int(datetime.strptime(s, '%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())  # noqa: E731


def trades(key='GBQLM4'):
    f = H / f'native/nw-XAUUSD-{key}-5y'; T = json.loads(gzip.open(f / 'trades.json.gz').read())
    jl = gzip.open(f / 'journal.txt.gz').read().decode('utf-8', 'replace').splitlines()
    orders = [(ts(m[1]), float(m[3]), float(m[5])) for m in map(ORDER.search, jl) if m and m[2] == 'buy']
    out = []
    for t in sorted(T, key=lambda t: t['open_time']):
        o = int(datetime.fromisoformat(t['open_time'][:19]).replace(tzinfo=timezone.utc).timestamp())
        c = [x for x in orders if x[0] <= o + 1]; sl = c[-1][2]
        ppl = t['gross_profit'] / t['volume']; move = t['close_price'] - t['open_price']
        mpp = ppl / move if abs(move) > 0.05 else 100.0          # $ per 1.00 price move per lot (gold: 100)
        out.append(dict(o=t['open_time'][:16], c=t['close_time'][:16], rpl=(t['open_price'] - sl) * mpp, ppl=ppl, spl=t['swap'] / t['volume']))
    return out


def replay(T, X):
    bal = DEP; curve = [(T[0]['o'][:10], bal)]; taken = skipped = minlot = 0; R = []
    for t in T:
        budget = RISK * min(DEP, bal); vol = math.floor(budget / t['rpl'] / 0.01 + 1e-9) * 0.01
        if vol < 0.01 - 1e-9:
            if X is None or t['rpl'] * 0.01 <= X * budget + 1e-9: vol = 0.01; minlot += 1
            else: skipped += 1; continue
        net = vol * (t['ppl'] + t['spl'] - 2 * COMM); bal += net; taken += 1; R.append(net / budget); curve.append((t['c'], round(bal, 2)))
    peak = DEP; dd = 0.0
    for _, v in curve: peak = max(peak, v); dd = max(dd, peak - v)
    wins = [r for r in R if r > 0]; gp = sum(wins); gl = -sum(r for r in R if r < 0)
    return dict(taken=taken, skipped=skipped, min_lot=minlot, final=round(bal, 2), ret_pct=round((bal / DEP - 1) * 100, 2), closed_dd_usd=round(dd, 2),
                win=round(100 * len(wins) / max(1, len(R)), 1), pf=round(gp / gl, 2) if gl else None, curve=curve)


def main():
    T = trades(); months = (datetime(2026, 12, 9) - datetime(2021, 12, 9)).days / 30.44; days = (datetime(2026, 12, 9) - datetime(2021, 12, 9)).days * 5 / 7
    last = [t for t in T if t['o'] >= '2025-12-09']; out = {}
    TS = trades('GBQLSTOPM4'); lastS = [t for t in TS if t['o'] >= '2025-12-09']
    for name, X in (('1.5x (old)', 1.5), ('2x (new)', 2.0), ('always min lot', None), ('no-guard real buy stop', 'S')):
        tt, ll = (TS, lastS) if X == 'S' else (T, last); X = None if X == 'S' else X
        a = replay(tt, X); l = replay(ll, X) if ll else None
        out[name] = dict(all={k: v for k, v in a.items() if k != 'curve'}, last_12m={k: v for k, v in l.items() if k != 'curve'} if l else None, curve=a['curve'])
        print(name, out[name]['all'], 'trades/month', round(a['taken'] / months, 2), 'trades/day', round(a['taken'] / days, 3), '| last 12 m', out[name]['last_12m'], flush=True)
    rpl = sorted(t['rpl'] for t in T); print('signals', len(T), 'risk at 0.01 lot: median $%.0f, max $%.0f' % (rpl[len(rpl) // 2] * 0.01, rpl[-1] * 0.01))
    (H / 'RESULTS.json').write_text(json.dumps(dict(signals=len(T), months=round(months, 1), results=out), indent=1), encoding='utf-8')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.dates as md
    fig, ax = plt.subplots(figsize=(11, 5.2)); col = {'1.5x (old)': '#9aa0a6', '2x (new)': '#2a78d6', 'always min lot': '#e8a33d', 'no-guard real buy stop': '#3a9a5b'}
    for name, r in out.items():
        x = [datetime.fromisoformat(d.replace('.', '-')[:16] if len(d) > 10 else d) for d, _ in r['curve']]; y = [v for _, v in r['curve']]
        ax.step(x, y, where='post', lw=2 if 'new' in name else 1.4, color=col[name], label=f"{name}: {r['all']['taken']} trades, skipped {r['all']['skipped']}, ${r['all']['final']:,.0f}")
    ax.axhline(DEP, color='#ccc', lw=0.8); ax.set_title('Gold Breakout QL alone on a $10k FTMO account, 0.5% risk - minimum-lot rule (closed balance, Dec 2021 - Dec 2026, Model 4)', fontsize=10.5)
    ax.set_ylabel('balance ($)'); ax.grid(alpha=0.25); ax.legend(loc='upper left', frameon=False, fontsize=9); ax.xaxis.set_major_formatter(md.DateFormatter('%Y'))
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    fig.tight_layout(); fig.savefig(H / 'EQUITY.png', dpi=130); print('CHART', H / 'EQUITY.png')


if __name__ == '__main__':
    {'native': native, 'replay': main}[sys.argv[1]]()
