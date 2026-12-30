"""Every EA in the current profiles ranked by R on FTMO prices, 2022-01-03 -> 2026-12-19 (0.5% = 1R, FTMO commission, Exness swap clone;
from COMPARE.json / COMPARE2.json per-year FTMO R and Gold NightFollow stage B native run). ETH from 2023-07 only. -> RANK.json, RANK.png"""
import json
from pathlib import Path
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams['text.parse_math'] = False
B = Path(__file__).resolve().parent.parent; F = B / 'FTMO vs Exness All EAs 2026-12-26'
rows = {}
for f in ('COMPARE.json', 'COMPARE2.json'):
    for k, v in json.loads((F / f).read_text()).items():
        y = v['years']['FTMO']; R = sum(x for yy, x in y.items() if yy >= '2022' and x is not None)
        rows[k] = dict(name=v['name'], symbol=v['symbol'], R=round(R, 1), per_month=v['all']['FTMO']['per_month'], PF_all=v['all']['FTMO']['PF'], start=max(v['start'], '2022-01-03'),
                       years={yy: x for yy, x in y.items() if yy >= '2022'})
nf = json.loads((B / 'Gold NightFollow Optimization 2026-12-28/stageB/NATIVE_PICK.json').read_text())
ny = {y: v['R'] for y, v in nf['years'].items() if y >= '2022'}; nt = sum(v['trades'] for y, v in nf['years'].items() if y >= '2022')
rows['gold-nightfollow-b'] = dict(name='Gold NightFollow B', symbol='XAUUSD', R=round(sum(ny.values()), 1), per_month=round(nt / 60, 1), PF_all=nf['all']['PF'], start='2022-01-03', years=ny)
P = {'S': ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'overnight-bias-orb', 'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout',
           'donchian-scalper', 'range-breakout-gold', 'xau-rsi-vwap', 'us100-selective-orb-v3', 'orb-volume-profile-volume-confirmed', 'nq-box-b2', 'btc-gold-breakout'],
     'C': ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'overnight-bias-orb', 'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout',
           'donchian-scalper', 'range-breakout-gold', 'orb-volume-profile-volume-confirmed', 'gold-nightfollow-b'],
     'P16': ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'overnight-bias-orb', 'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout',
             'donchian-scalper', 'ema3', 'orb-volume-profile-volume-confirmed', 'gold-nightfollow-b', 'nq-box-b2', 'btc-gold-breakout', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily'],
     'Agg': ['nasdaq-5m-candle-momentum', 'usdjpy-london-open-momentum', 'overnight-bias-orb', 'gold-breakout-ql', 'morning-momentum', 'usdjpy-gotobi', 'nasdaq-efficiency-breakout',
             'noise-band-nasdaq', 'nq-box-a1', 'nq-box-b2', 'usdjpy-breakout-nyc', 'usdjpy-breakout-daily'],
     'A': ['donchian-scalper', 'overnight-bias-orb', 'morning-momentum', 'uk100-monday-dip', 'us100-selective-orb-v3', 'usdjpy-gotobi', 'usdjpy-london-open-momentum',
           'us100-orb-new-york-m30', 'eth-30d-trend', 'nq-box-b2', 'noise-band-nasdaq'],
     'B': ['gold-breakout-ql', 'relative-strength', 'fomc-gold', 'dax-5am-box', 'nq-box-a1', 'usdjpy-breakout-daily', 'noise-band-nasdaq'],
     'Live': ['nasdaq-efficiency-breakout', 'usdjpy-breakout-nyc', 'nq-box-a1', 'nq-box-b2', 'overnight-bias-orb', 'usdjpy-london-open-momentum', 'usdjpy-gotobi', 'gold-breakout-ql',
              'relative-strength', 'donchian-scalper', 'ema3', 'dax-5am-box', 'nasdaq-5m-candle-momentum']}
for k, r in rows.items(): r['profiles'] = [p for p, v in P.items() if k in v]
assert all(k in rows for v in P.values() for k in v)
order = sorted(rows, key=lambda k: -rows[k]['R']); json.dump({k: rows[k] for k in order}, open('RANK.json', 'w'), indent=1)
col = {'USTEC': '#2a6fdb', 'US100': '#2a6fdb', 'XAUUSD': '#d4a017', 'USDJPY': '#c0392b', 'BTCUSD': '#7f8c8d', 'UK100': '#8e44ad', 'DE30': '#16a085', 'ETHUSD': '#34495e'}
fig, ax = plt.subplots(figsize=(17, 12)); y = range(len(order))
ax.barh(y, [rows[k]['R'] for k in order], color=[col.get(rows[k]['symbol'], '#555') for k in order])
for i, k in enumerate(order):
    r = rows[k]; ax.text(max(r['R'], 0) + 2, i, f"+{r['R']:.0f}R | {r['per_month']}/month | PF {r['PF_all']:.2f} | {' '.join(r['profiles'])}" + (' | from 2023-07' if k == 'eth-30d-trend' else ''), va='center', fontsize=8.5)
ax.set_yticks(list(y)); ax.set_yticklabels([f"{rows[k]['name']} ({rows[k]['symbol']})" for k in order], fontsize=9); ax.invert_yaxis(); ax.set_xlim(min(0, min(rows[k]['R'] for k in order)) - 5, 310)
ax.axvline(0, color='#333', lw=0.8); ax.set_xlabel('R gained 2022-01 -> 2026-12 on FTMO prices (1R = 0.5% risk per trade, each EA alone)')
ax.set_title('All EAs in the current profiles, ranked by R (FTMO prices, 2022 - 2026)\nProfiles: S = Steady 12, C = Current 12 / Best 1-Step, P16 = Best Plus 16, Agg = Aggressive, A / B = Profile A / B, Live = Live Profile', fontsize=11.5)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=c, label=s) for s, c in [('US100', '#2a6fdb'), ('Gold', '#d4a017'), ('USDJPY', '#c0392b'), ('BTC', '#7f8c8d'), ('UK100', '#8e44ad'), ('DAX', '#16a085'), ('ETH', '#34495e')]], loc='lower right')
fig.tight_layout(); fig.savefig('RANK.png', dpi=105)
for k in order: print(f"{rows[k]['name']:<32} {rows[k]['R']:>7} {rows[k]['per_month']:>5} {rows[k]['PF_all']:>5} {' '.join(rows[k]['profiles'])}")
