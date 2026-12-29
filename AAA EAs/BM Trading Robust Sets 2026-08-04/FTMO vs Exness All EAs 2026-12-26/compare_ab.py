"""Owner 2026-12-27 checks A + B (FTMO prices only). R per trade as compare.py (initial-SL R, measured FTMO commission added: gold $6 / USDJPY $5 per lot RT, US100 / BTC 0).
A: 2026-09-22 -> 12-19 (BTC 10-30 ->): Model 1 (1-minute bars, .ftm2) vs Model 4 (FTMO real ticks, .ftk), both with FTMO swaps. Matched = same side, entry within 10 min.
B: full history Model 1 on .ftm2, old swaps (native/<key>-FTMO, Exness clone swaps) vs FTMO real swaps (native-swap/<key>), from 2022-01-03 (FTMO-only window).
-> AB.json, graphs/A_TICKS.png, graphs/B_SWAPS.png"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import compare as CP
KEYS = [e['key'] for e in CP.RN.entries()]; CAN = {e['key']: e['canonical'] for e in CP.RN.entries()}
OUT = json.loads((H / 'AB.json').read_text()) if (H / 'AB.json').exists() else {}


def tot(r): return CP.stats(r, 0, 4e9)


def part_a():
    res = {}; a0 = CP.ep('2026-09-22')
    for k in KEYS:
        if not (H / 'native-tick' / f'{k}-M4' / 'trades.json.gz').exists(): continue
        m1 = CP.rows(f'../native-tick/{k}-M1', CAN[k]); m4 = CP.rows(f'../native-tick/{k}-M4', CAN[k]); used = set(); pairs = []
        for t in m1:
            for j, u in enumerate(m4):
                if j not in used and u['side'] == t['side'] and abs(u['op'] - t['op']) <= 600: used.add(j); pairs.append((t['R'], u['R'])); break
        d = [b - a for a, b in pairs]
        res[k] = dict(name=CP.NAMES[k], M1_bars=tot(m1), M4_real_ticks=tot(m4), matched=len(pairs), only_bars=len(m1) - len(pairs), only_ticks=len(m4) - len(used),
                      matched_R_diff_per_trade=round(float(np.mean(d)), 3) if d else None, matched_R_bars=round(sum(a for a, _ in pairs), 1), matched_R_ticks=round(sum(b for _, b in pairs), 1))
        print('A', k, res[k]['M1_bars'].get('R'), res[k]['M4_real_ticks'].get('R'), res[k]['matched'], res[k]['only_bars'], res[k]['only_ticks'], res[k]['matched_R_diff_per_trade'], flush=True)
    OUT['A'] = res; return res


def part_b():
    res = {}; a = CP.ep('2022-01-03')
    for k in KEYS:
        if not (H / 'native-swap' / k / 'trades.json.gz').exists(): continue
        old = CP.rows(f'{k}-FTMO', CAN[k]); new = CP.rows(f'../native-swap/{k}', CAN[k])
        res[k] = dict(name=CP.NAMES[k], old_swaps=CP.stats(old, a, 4e9), ftmo_swaps=CP.stats(new, a, 4e9))
        print('B', k, res[k]['old_swaps'].get('R'), res[k]['ftmo_swaps'].get('R'), flush=True)
    OUT['B'] = res; return res


def bars(res, k1, k2, l1, l2, title, fn):
    ks = list(res); fig, ax = plt.subplots(figsize=(12, 6), dpi=130); x = np.arange(len(ks)); w = 0.4
    v1 = [res[k][k1].get('R', 0) for k in ks]; v2 = [res[k][k2].get('R', 0) for k in ks]
    ax.bar(x - w / 2, v1, w, color='#9aa4b2', label=f'{l1}: total {sum(v1):+.1f}R'); ax.bar(x + w / 2, v2, w, color='#1f6feb', label=f'{l2}: total {sum(v2):+.1f}R')
    ax.set_xticks(x); ax.set_xticklabels([res[k]['name'] for k in ks], rotation=35, ha='right', fontsize=8.5); ax.axhline(0, color='#444', lw=0.8); ax.set_ylabel('R')
    ax.set_title(title, fontsize=11); ax.legend(frameon=False); [ax.spines[s].set_visible(False) for s in ('top', 'right')]; fig.tight_layout(); fig.savefig(H / 'graphs' / fn); plt.close(fig)


if __name__ == '__main__':
    w = sys.argv[1:] or ['A', 'B']
    if 'A' in w: bars(part_a(), 'M1_bars', 'M4_real_ticks', '1-minute bars', 'FTMO real ticks', 'Check A: same EAs, 22 Sep - 19 Dec 2026, FTMO prices: bars vs real ticks (R per EA)', 'A_TICKS.png')
    if 'B' in w: bars(part_b(), 'old_swaps', 'ftmo_swaps', 'old swaps (Exness copy)', 'FTMO real swaps', 'Check B: FTMO prices 2022 - Dec 2026, old swaps vs FTMO real swaps (R per EA)', 'B_SWAPS.png')
    (H / 'AB.json').write_text(json.dumps(OUT, indent=1))
