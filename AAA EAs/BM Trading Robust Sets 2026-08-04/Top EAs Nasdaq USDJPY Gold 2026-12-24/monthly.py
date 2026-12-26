"""2026-12-26 owner: "what 1 EA was positive on 80%+ of the months of its run". Lanes = top.py all100 pool (POOL.json, 2020-01-01 -> 2026-12-15, weekend / holiday flat, costs in, R) +
Nasdaq 5M EMA120 SKIP lane (Best 1-Step Nasdaq Skip 2026-12-26) + BTC Gold Breakout weekdays. Month = calendar month of the close; % positive of months WITH trades and of all 84 months. -> MONTHLY.json"""
import json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
sys.argv = ['top.py', 'all100']; src = (H / 'top.py').read_text(encoding='utf-8').split('out = {}')[0]; G = {'__file__': str(H / 'top.py'), '__name__': 'x'}; exec(src, G)
L, BD, NAMES = G['L'], G['BD'], G['NAMES']
sk = json.loads((B / 'Best 1-Step Nasdaq Skip 2026-12-26/INPUTS-SK_ADD.json').read_text(encoding='utf-8'))
L['nasdaq-5m-skip'] = [(c, BD.R(c)) for c in sk['candidates'] if c['ea'] == 'nasdaq-5m-candle-momentum']; NAMES['nasdaq-5m-skip'] = 'Nasdaq 5M (EMA120 + skip, installed)'
L['btc-gold-breakout-ql'] = [(c, BD.R(c)) for c in sk['candidates'] if c['ea'] == 'btc-gold-breakout-ql']; NAMES['btc-gold-breakout-ql'] = 'BTC Channel Breakout (weekdays)'
ALL = [(y, m) for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 12)]
out = {}
for k, v in L.items():
    mo = defaultdict(float); n = defaultdict(int)
    for c, r in v:
        d = datetime.fromtimestamp(c['cl'] or c['op'], timezone.utc); mo[(d.year, d.month)] += r; n[(d.year, d.month)] += 1
    act = [x for x in ALL if n[x]]; pos = [x for x in act if mo[x] > 0]
    if len(act) < 12: continue
    rs = [r for _, r in v]
    out[k] = dict(name=NAMES.get(k, k), symbol='/'.join(sorted({c['symbol'] for c, _ in v})), trades=len(v), per_month=round(len(v) / 84, 1), R=round(sum(rs), 1),
                  win=round(100 * sum(r > 0 for r in rs) / len(rs), 1), PF=round(sum(r for r in rs if r > 0) / -sum(r for r in rs if r < 0), 2),
                  months_traded=len(act), positive_months=len(pos), pos_pct_traded=round(100 * len(pos) / len(act), 1), pos_pct_all=round(100 * len(pos) / len(ALL), 1),
                  worst_month=round(min(mo[x] for x in act), 1), longest_losing_months=max((sum(1 for _ in g) for neg, g in __import__('itertools').groupby(act, key=lambda x: mo[x] <= 0) if neg), default=0))
rank = sorted(out, key=lambda k: (-out[k]['pos_pct_traded'], -out[k]['R']))
(H / 'MONTHLY.json').write_text(json.dumps({k: out[k] for k in rank}, indent=1), encoding='utf-8')
for k in rank[:20]: o = out[k]; print(f"{o['pos_pct_traded']:5.1f}% ({o['positive_months']}/{o['months_traded']}) all {o['pos_pct_all']:5.1f}% | {o['name']} [{o['symbol']}] n={o['trades']} {o['per_month']}/mo R={o['R']} PF={o['PF']} win={o['win']} worst={o['worst_month']} streak={o['longest_losing_months']}")
