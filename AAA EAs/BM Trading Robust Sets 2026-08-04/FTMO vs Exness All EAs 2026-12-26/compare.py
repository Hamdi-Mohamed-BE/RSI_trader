"""FTMO vs Exness per EA (run.py output). R per trade = (gross + commission + swap - FTMO commission per lot RT x lots) / (|fill - initial SL| x $ per point per lot x lots)
(Best 1-Step 13 Since 2019 build.py positions()/ppl()). FTMO commission added to BOTH feeds: XAUUSD $6, USDJPY $5 per lot round trip (measured on the owner's FTMO deals), US100 0,
BTCUSD 0 (not measured). Compare window: US100 EAs from 2021-10-01 (FTMO US100 M1 history is empty before 2021-09-15 although the run starts 2021-02-01), others from 2020-01-01.
Same trade = same side and entry within 30 min. -> COMPARE.json, graphs/<n>-<key>.png (cumulative R, both feeds) + graphs/ALL.png. python compare.py [key ...]"""
import importlib.util, json, statistics, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('b13', B / 'Best 1-Step 13 Since 2019 2026-12-15/build.py'); BD = importlib.util.module_from_spec(s); s.loader.exec_module(BD); BD.H = H
s = importlib.util.spec_from_file_location('run', H / (__import__('os').environ.get('RUNMOD') or 'run.py')); RN = importlib.util.module_from_spec(s); s.loader.exec_module(RN)
COM = {'XAUUSD': 6.0, 'USDJPY': 5.0, 'USTEC': 0.0, 'BTCUSD': 0.0, 'UK100': 0.0, 'DE30': 0.0, 'ETHUSD': 0.0}
NAMES = {'nasdaq-5m-candle-momentum': 'Nasdaq 5M Momentum', 'usdjpy-london-open-momentum': 'USDJPY London', 'us100-selective-orb-v3': 'US100 Selective ORB V3',
         'xau-rsi-vwap': 'XAU RSI VWAP', 'orb-volume-profile-volume-confirmed': 'ORB VP Volume Confirmed', 'overnight-bias-orb': 'Overnight Bias ORB',
         'gold-breakout-ql': 'Gold Channel Breakout (QL)', 'morning-momentum': 'Morning Momentum', 'usdjpy-gotobi': 'USDJPY Gotobi', 'nasdaq-efficiency-breakout': 'Nasdaq Efficiency Breakout',
         'donchian-scalper': 'Gold Donchian Scalper', 'range-breakout-gold': 'Gold Range Breakout', 'nq-box-b2': 'NQ Box B2', 'btc-gold-breakout': 'BTC Channel Breakout', 'noise-band-nasdaq': 'Noise Band Nasdaq',
         'nq-box-a1': 'NQ Box A1', 'usdjpy-breakout-nyc': 'USDJPY Breakout NYC', 'usdjpy-breakout-daily': 'USDJPY Breakout Daily', 'uk100-monday-dip': 'UK100 Monday Dip',
         'us100-orb-new-york-m30': 'US100 ORB NY M30', 'eth-30d-trend': 'ETH 30D Trend', 'relative-strength': 'Relative Strength', 'fomc-gold': 'FOMC Gold', 'dax-5am-box': 'DAX 5am Box', 'ema3': 'Gold EMA3'}
FTMO_C, EX_C = '#1f6feb', '#9aa4b2'


def rows(name, canon):
    P = BD.positions(name); v = [BD.ppl(p) for p in P]; ok = [x for x in v if x and x > 0]; med = statistics.median(ok) if ok else None; out = []
    for p, x in zip(P, v):
        if p['sl'] <= 0 or not med: continue
        x = x if x and x > 0 and abs(x / med - 1) < 0.5 else med
        out.append(dict(op=p['op'], cl=max(e[0] for e in p['exits']), side=p['side'], R=(p['gross'] + p['com'] + p['swap'] - COM[canon] * p['vol']) / (abs(p['fill'] - p['sl']) * x * p['vol'])))
    return sorted(out, key=lambda r: r['op'])


def stats(r, a, b):
    x = [t['R'] for t in r if a <= t['op'] < b]; mo = (b - a) / (86400 * 30.44)
    if not x: return dict(trades=0)
    v = np.array(x); c = np.cumsum(v); dd = float(np.max(np.maximum.accumulate(np.concatenate([[0], c]))[1:] - c)) if len(c) else 0
    return dict(trades=len(x), per_month=round(len(x) / mo, 1), per_day=round(len(x) / mo / 21.74, 2), R=round(float(v.sum()), 1), PF=round(float(v[v > 0].sum() / -v[v < 0].sum()), 2) if (v < 0).any() else None,
                win=round(100 * float((v > 0).mean()), 1), avgR=round(float(v.mean()), 3), ddR=round(dd, 1))


def cstart(e): return getattr(RN, 'CSTART', {}).get(e['canonical']) or ('2021-10-01' if e['canonical'] == 'USTEC' else RN.start(e))


def ep(d): return datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()


def main(only):
    OUTF = H / ('COMPARE2.json' if __import__('os').environ.get('RUNMOD') else 'COMPARE.json'); out = json.loads(OUTF.read_text()) if OUTF.exists() else {}; (H / 'graphs').mkdir(exist_ok=True)
    for i, e in enumerate(RN.entries(), 1):
        k = e['key']
        if (only and k not in only) or not all((H / 'native' / f'{k}-{f}' / 'trades.json.gz').exists() for f in ('EXNESS', 'FTMO')): continue
        a, b = ep(cstart(e)), ep(RN.END); R = {f: [t for t in rows(f'{k}-{f}', e['canonical']) if a <= t['op'] < b] for f in ('EXNESS', 'FTMO')}
        fm = {}
        for t in R['FTMO']: fm.setdefault((t['side'], int(t['op'] // 1800)), t)
        same = [(t, fm.get((t['side'], int(t['op'] // 1800))) or fm.get((t['side'], int(t['op'] // 1800) + 1)) or fm.get((t['side'], int(t['op'] // 1800) - 1))) for t in R['EXNESS']]
        same = [(x, y) for x, y in same if y]
        res = dict(name=NAMES.get(k, k), symbol=e['canonical'], start=cstart(e), all={f: stats(R[f], a, b) for f in R},
                   years={f: {str(y): stats(R[f], max(a, ep(f'{y}-01-01')), min(b, ep(f'{y + 1}-01-01'))).get('R') for y in range(2020, 2027) if ep(f'{y + 1}-01-01') > a} for f in R},
                   last12m={f: stats(R[f], ep('2025-12-19'), b) for f in R},
                   same_trades=len(same), same_R_exness=round(sum(x['R'] for x, _ in same), 1), same_R_ftmo=round(sum(y['R'] for _, y in same), 1),
                   same_avg_diff_R=round(float(np.mean([y['R'] - x['R'] for x, y in same])), 4) if same else None)
        res['diff_R'] = round(res['all']['FTMO'].get('R', 0) - res['all']['EXNESS'].get('R', 0), 1); out[k] = res
        fig, ax = plt.subplots(figsize=(9, 4.2))
        for f, col, lw in (('EXNESS', EX_C, 1.6), ('FTMO', FTMO_C, 2.0)):
            x = [datetime.fromtimestamp(t['cl'], timezone.utc) for t in R[f]]; y = np.cumsum([t['R'] for t in R[f]])
            st = res['all'][f]; ax.plot(x, y, color=col, lw=lw, label=f"{'FTMO prices' if f == 'FTMO' else 'Exness prices'}: {st.get('R')}R, PF {st.get('PF')}, {st.get('trades')} trades, win {st.get('win')}%")
        ax.axhline(0, color='#cccccc', lw=0.8); ax.set_title(f"{i}. {res['name']} ({e['canonical']}) - FTMO vs Exness, {cstart(e)[:7]} to 2026-12", fontsize=11, loc='left')
        ax.set_ylabel('cumulative R'); ax.legend(loc='upper left', fontsize=8.5, frameon=False); ax.grid(alpha=0.25); [ax.spines[s].set_visible(False) for s in ('top', 'right')]
        fig.tight_layout(); fig.savefig(H / 'graphs' / f'{i + (14 if __import__("os").environ.get("RUNMOD") else 0):02d}-{k}.png', dpi=130); plt.close(fig)
        print(i, res['name'], 'EX', res['all']['EXNESS'], '| FTMO', res['all']['FTMO'], '| same', res['same_trades'], res['same_avg_diff_R'], flush=True)
    OUTF.write_text(json.dumps(out, indent=1))


if __name__ == '__main__': main(sys.argv[1:])
