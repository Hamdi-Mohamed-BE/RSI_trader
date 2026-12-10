"""Year by year + average monthly / yearly income, LONG vs BOTH (native 'all' runs, $100k start, 1% risk compounding). -> YEARLY.json"""
import gzip, json, collections
from pathlib import Path
H = Path(__file__).resolve().parent; out = {}
for v in ('LONG', 'BOTH', 'TOG'):
    T = sorted(json.loads(gzip.open(H / f'native/nw-XAUUSD-{v}-all/trades.json.gz').read()), key=lambda t: t['close_time'])
    bal = 100000.0; y = collections.OrderedDict()
    for t in T:
        k = t['close_time'][:4]; a = y.setdefault(k, dict(start=bal, trades=0, net=0.0, wins=0, gw=0.0, gl=0.0, longs=0, shorts=0, short_net=0.0))
        p = t['net_profit']; bal += p; a['trades'] += 1; a['net'] += p; a['wins'] += p > 0; a['gw'] += max(p, 0); a['gl'] -= min(p, 0)
        if t['side'].lower().startswith('s'): a['shorts'] += 1; a['short_net'] += p
        else: a['longs'] += 1
    rows = {}
    for k, a in y.items():
        m = 11.3 if k == '2026' else 12   # data ends 2026-12-09
        rows[k] = dict(trades=a['trades'], per_month=round(a['trades'] / m, 1), per_day=round(a['trades'] / (m * 30.4375), 2), net=round(a['net']),
                       ret_pct=round(100 * a['net'] / a['start'], 1), pf=round(a['gw'] / a['gl'], 2) if a['gl'] else None, win=round(100 * a['wins'] / a['trades'], 1),
                       shorts=a['shorts'], short_net=round(a['short_net']), monthly=round(a['net'] / m))
    months = 12 * 7 + 11.3; tot = bal - 100000
    out[v] = dict(years=rows, final_balance=round(bal), total=round(tot), avg_month=round(tot / months), avg_year=round(tot / months * 12),
                  avg_year_pct=round(sum(r['ret_pct'] for r in rows.values()) / len(rows), 1))
(H / 'YEARLY.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for v, d in out.items():
    print(v, {k: d[k] for k in d if k != 'years'})
    for k, r in d['years'].items(): print(' ', k, r)
