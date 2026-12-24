"""2026-12-24 owner: "breakdown of the profile guarded month by month for full of 2026 till now, also EA by EA for each month".
Trades = current installed Best 1-Step (12 EAs, Donchian instead of 3WG) = Best 1-Step Add Donchian 2026-12-21 INPUTS-S_3WG (native Exness Model 4 runs of the installed no-guard package,
2019 -> 2026-12-14, Nasdaq DI ON, weekend / holiday flat, 5-minute marks), copied here as INPUTS-WEEK.json. Replay = Best 1-Step Last Week 2026-12-20/week.py run() unchanged (installed guard rules,
0.5% of balance, FTMO daily 3% / trailing 10% checks), one account from 2026-01-01 00:00 Prague to 2026-12-15 (end of the native data). No target / phase switch / payouts: one continuous account.
Run: python month.py [size] -> MONTHLY-<size>.json"""
import importlib.util, json, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
H = Path(__file__).resolve().parent; B = H.parent
s = importlib.util.spec_from_file_location('wk', B / 'Best 1-Step Last Week 2026-12-20/week.py'); W = importlib.util.module_from_spec(s); s.loader.exec_module(W)
# Payout version (owner rule: payouts every 30 days): at the first Prague midnight of each month every $ above the start size is withdrawn and the trailing high is re-based
# (guard FTMOAcceptWithdrawals); the 10% trailing floor then sits $10k under the start size again. Same run() source, one inserted line (asserted).
_src = (B / 'Best 1-Step Last Week 2026-12-20/week.py').read_text(encoding='utf-8'); _old = "            hwm = max(hwm, bal); anchor = bal; latch = False; ent = 0; losses = 0; continue"
assert _src.count(_old) == 1
_src = _src.replace(_old, "            if PAYOUT and pday(t).day == 1 and bal > C: PAID.append((pday(t).isoformat(), round(bal - C, 2))); bal = float(C); hwm = float(C)\n" + _old.replace('hwm = max(hwm, bal)', 'hwm = max(hwm, bal)'))
W2 = type(W)('wk2'); W2.__dict__.update(dict(__file__=str(B / 'Best 1-Step Last Week 2026-12-20/week.py'), __name__='wk2')); exec(compile(_src, 'week_payout', 'exec'), W2.__dict__)
for _W in (W, W2): _W.H = H; _W.A = datetime(2026, 1, 1, tzinfo=_W.PR).timestamp(); _W.Z = datetime(2026, 12, 15, tzinfo=_W.PR).timestamp()
W.A = datetime(2026, 1, 1, tzinfo=W.PR).timestamp(); W.Z = datetime(2026, 12, 15, tzinfo=W.PR).timestamp()
C = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
out = {}
for name, g, pay in (('guard_payout', True, True), ('noguard_payout', False, True), ('guard_continuous', True, False), ('noguard_continuous', False, False)):
    W2.PAYOUT = pay; W2.PAID = []; r = W2.run(C, g); M = defaultdict(lambda: dict(trades=0, net=0.0, R=0.0, wins=0, ea=defaultdict(lambda: [0, 0.0, 0.0, 0]))); blk = defaultdict(lambda: defaultdict(int))
    for x in r['trades']:
        m = W.pday(x['cl'] or W.Z - 1).strftime('%Y-%m'); e = M[m]; e['trades'] += 1; e['net'] += x['net']; e['R'] += x['R']; e['wins'] += x['net'] > 0
        a = e['ea'][W.NICE.get(x['ea'], x['ea'])]; a[0] += 1; a[1] += x['net']; a[2] += x['R']; a[3] += x['net'] > 0
    for b in r['blocked']: blk[W.pday(b['t']).strftime('%Y-%m')][b['why']] += 1
    me = {}
    for k, v in r['day_end_balance'].items(): me[k[:7]] = v
    ml = defaultdict(lambda: 1e18)
    for k, v in r['day_low_equity'].items(): ml[k[:7]] = min(ml[k[:7]], v)
    out[name] = dict(payouts=list(W2.PAID), failed=r['failed'], failed_day=W.pday(r['failed']['t']).isoformat() if r['failed'] else None, end_balance=r['end_balance'], lowest_equity=r['lowest_equity'], lowest_equity_time=r['lowest_equity_time'],
        months={m: dict(trades=v['trades'], net=round(v['net'], 2), R=round(v['R'], 2), win=round(100 * v['wins'] / v['trades'], 1) if v['trades'] else None, end_balance=me.get(m), low_equity=round(ml[m], 2),
                        blocked=dict(blk[m]), ea={k: dict(trades=a[0], net=round(a[1], 2), R=round(a[2], 2), win=round(100 * a[3] / a[0], 1)) for k, a in sorted(v['ea'].items())}) for m, v in sorted(M.items())})
(H / f'MONTHLY-{C}.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')
for k, v in out.items():
    print(k, 'payouts', v['payouts'], 'failed', v['failed_day'], v['failed'], 'end', v['end_balance'], 'low', v['lowest_equity'], v['lowest_equity_time'])
    for m, x in v['months'].items(): print('  ', m, x['trades'], x['net'], x['R'], x['win'], x['end_balance'], x['low_equity'], x['blocked'])
