"""2026-12-24 owner: "show me full 2020 till now values" (after real2026.py). Same $100k real account, NO guard, no prop rules, 2020-01-01 -> 2026-12-15, current vs Aggressive.
Two sizings: COMPOUND = 0.5% of the current balance (no-guard builds; lot sizes grow without limit, margin / liquidity not modelled -> late-year values unrealistic);
FIXED = 0.5% of the $100k start = $500 per trade (no compounding). Yearly table + month count."""
import json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; W = B / 'Best 1-Step Last Week 2026-12-20/week.py'
base = W.read_text(encoding='utf-8')
for a, b in [("    cands = [c for c in json.loads((H / 'INPUTS-WEEK.json').read_text())['candidates'] if A <= c['op'] < Z]", "    cands = [c for c in json.loads(SRCF.read_text())['candidates'] if A <= c['op'] < Z]"),
             ('        if failed: break\n', ''), ("        e = eq(); mineq = min(mineq, (e, t));", "        EQ.append((t, eq(), bal)); e = eq(); mineq = min(mineq, (e, t));")]:
    assert base.count(a) == 1; base = base.replace(a, b)
fixed = base.replace('c = x; lot, why = lots_for(bal, c, guard)', 'c = x; lot, why = lots_for(C, c, guard)'); assert fixed != base
SIZE = float(sys.argv[1]) if len(sys.argv) > 1 else 100000.0; TAGS = '' if SIZE == 100000 else f'_{int(SIZE)}'   # owner: 'full since 2020 0.5% risk for 10k real acc' -> 10000
MODES = (('COMPOUND', base),) if SIZE != 100000 else (('COMPOUND', base), ('FIXED', fixed))
out = {}
for mode, src in MODES:
    code = compile(src.split("if __name__ == '__main__':")[0], mode, 'exec')
    for name in ('CUR', 'AGG'):
        G = dict(__name__='wk', __file__=str(W)); exec(code, G)
        G['A'] = datetime(2020, 1, 1, tzinfo=G['PR']).timestamp(); G['Z'] = datetime(2026, 12, 15, tzinfo=G['PR']).timestamp(); G['SRCF'] = H / f'INPUTS-{name}.json'; G['EQ'] = []
        G['SPEC']['US500'] = dict(minimum=0.05, step=0.01); r = G['run'](SIZE, False); EQ = G['EQ']; tr = r['trades']
        eqv = np.array([x[1] for x in EQ]); balv = np.array([x[2] for x in EQ]); ts = np.array([x[0] for x in EQ])
        yrs = defaultdict(lambda: dict(trades=0, R=0.0, net=0.0)); mons = defaultdict(float)
        for x in tr:
            d = datetime.fromtimestamp(x['cl'] or x['op'], timezone.utc); yrs[d.year]['trades'] += 1; yrs[d.year]['R'] += x['R']; yrs[d.year]['net'] += x['net']; mons[d.strftime('%Y-%m')] += x['net']
        bal = SIZE; rows = []
        for y in sorted(yrs):
            m = (ts >= datetime(y, 1, 1, tzinfo=timezone.utc).timestamp()) & (ts < datetime(y + 1, 1, 1, tzinfo=timezone.utc).timestamp())
            pk = np.maximum.accumulate(eqv)[m]; ydd = float(((pk - eqv[m]) / pk).max() * 100) if m.any() else 0.0
            start = bal; bal += yrs[y]['net']
            rows.append(dict(year=y, trades=yrs[y]['trades'], R=round(yrs[y]['R'], 1), ret_pct=round(yrs[y]['net'] / start * 100, 1), net=round(yrs[y]['net']), end_balance=round(bal), max_floating_dd_pct=round(ydd, 1)))
        w = [x['net'] for x in tr if x['net'] > 0]; l = [x['net'] for x in tr if x['net'] < 0]; mo = (datetime(2026, 12, 15) - datetime(2020, 1, 1)).days / 30.4375
        pk = np.maximum.accumulate(eqv); pkb = np.maximum.accumulate(balv)
        out[f'{name}_{mode}'] = dict(trades=len(tr), per_month=round(len(tr) / mo, 1), per_day=round(len(tr) / mo / 21.74, 2), R=round(sum(x['R'] for x in tr), 1), end_balance=round(r['end_balance']),
            return_pct=round((r['end_balance'] / SIZE - 1) * 100, 1), PF=round(sum(w) / -sum(l), 2), win=round(len(w) / len(tr) * 100, 1), max_closed_dd_pct=round(float(((pkb - balv) / pkb).max() * 100), 1),
            max_floating_dd_pct=round(float(((pk - eqv) / pk).max() * 100), 1), max_floating_dd_usd=round(float((pk - eqv).max())), lowest_equity=round(r['lowest_equity']),
            losing_months=sum(1 for v in mons.values() if v < 0), months=len(mons), years=rows)
        print(name, mode, json.dumps({k: v for k, v in out[f'{name}_{mode}'].items() if k != 'years'}), flush=True)
        for x in rows: print('   ', x, flush=True)
(H / f'REAL_FULL{TAGS}.json').write_text(json.dumps(out, indent=1), encoding='utf-8'); print('saved')
