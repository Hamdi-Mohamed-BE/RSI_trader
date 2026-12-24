"""2026-12-24 owner: "show me the same 2026 results on each profile for each firm ... respect the rules ... show expected results and expected initial fee".
One real 2026 path per (profile, firm): challenge bought 2026-01-01 -> funded 4 days after the pass -> payout every 30 days (profit withdrawn, balance back to the start size)
-> after a breach a new challenge is bought the next day (fee paid again). Data end 2026-12-15 (native runs to 12-14).
Engines (unchanged):
  FTMO 1-Step: path2026.py (Best 1-Step Last Week fullpath.phase, installed Best 1-Step guard, 90% split, cycles of 30 days) -> PATH2026[-PA|-PB].json, reused here.
  FTMO 2-Step, FundingPips Standard / Pro, The5ers High Stakes, FundedNext 2-Step $25k: Three Profiles 2026-12-24/firm_guards firm_engine.run() with each firm's own rules
  (common.FIRMS, rules checked 2026-12-24) and the firm guard picked for that profile in SEARCH-<profile>.json (challenge_pick / funded_pick); 0.5% per trade; 80% split;
  fee refund in the first payout where the firm refunds (FTMO 2-Step, The5ers). Not modelled: FundingPips Swing add-on (+10% price, $10/lot FX + metals), FundedNext EA add-on (price at
  checkout, non-refundable), FTMO / The5ers payout processing days. python path_firms.py -> PATH_FIRMS.json"""
import importlib.util, json, sys
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; FG = B / 'Three Profiles 2026-12-24/firm_guards'; sys.path.insert(0, str(FG))
from firm_engine import load, run, MAXP   # noqa: E402
from common import FIRMS, PROFILES          # noqa: E402
D0 = date(2020, 1, 1); START = (date(2026, 1, 1) - D0).days
out = {}
for prof in ('CUR', 'PA', 'PB'):
    E = load(PROFILES[prof]); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); first = np.searchsorted(E['day'], np.arange(E['nd'] + 2)); nd = E['nd']
    S = json.loads((FG / f'SEARCH-{prof}.json').read_text(encoding='utf-8')); out[prof] = {}
    for firm, F in FIRMS.items():
        pc = np.array(S[firm]['challenge_pick']['p'], float); pf = np.array(S[firm]['funded_pick']['p'], float); sz = F['size']
        s = START; ev = []; fees = 0.0; att = 0
        while s < nd:
            att += 1; fees += F['fee']; op = np.zeros((MAXP, 2)); st, days = run(*A, first[s], s, nd - s, 0, pc, op)
            if st == 0: ev.append(dict(event=f'challenge {att} still running', start=str(D0 + timedelta(s)))); break
            dd = s + days - 1
            if st == 2: ev.append(dict(event=f'challenge {att} FAILED', start=str(D0 + timedelta(s)), day=str(D0 + timedelta(dd)))); s = dd + 1; continue
            ev.append(dict(event=f'challenge {att} passed', start=str(D0 + timedelta(s)), day=str(D0 + timedelta(dd)), days=days))
            f0 = dd + 4
            if f0 >= nd: break
            op = np.zeros((MAXP, 2)); u, npay = run(*A, first[f0], f0, nd - f0, 1, pf, op)
            for q in range(npay): ev.append(dict(event='payout', day=str(D0 + timedelta(f0 + int(op[q, 0]))), amount=round(float(op[q, 1]) * sz, 2)))
            if u < -1: ev.append(dict(event='funded account BREACHED', day=str(D0 + timedelta(f0 - u - 1)))); s = f0 - u; continue
            break
        paid = sum(e.get('amount', 0) for e in ev)
        out[prof][firm] = dict(firm=F['name'], size=sz, fee_each=round(F['fee'], 2), attempts=att, fees_paid=round(fees, 2), paid=round(paid, 2), net=round(paid - fees, 2), events=ev,
                               challenge_guard=S[firm]['challenge_pick']['p'][:8], funded_guard=S[firm]['funded_pick']['p'][:8])
    for k, sfx in (('CUR', ''), ('PA', '-PA'), ('PB', '-PB')):
        if k != prof: continue
        P = json.loads((H / f'PATH2026{sfx}.json').read_text(encoding='utf-8'))['guard']; fee = 499 * 1.16
        paid = sum(e['payout'] for e in P); n_ch = sum(1 for e in P if e['phase'].startswith('challenge'))
        evs = []
        for e in P:
            if e['phase'].startswith('challenge'): evs.append(dict(event=f"{e['phase']} {'passed' if e['status'] == 'passed' else e['status']}", start=e['start'], day=e['day']))
            elif e['status'] == 'paid': evs.append(dict(event='payout', day=e['day'], amount=e['payout']))
            elif e['status'] == 'breach': evs.append(dict(event='funded account BREACHED', day=e['day']))
        out[prof]['FTMO_1S'] = dict(firm='FTMO 1-Step', size=1e5, fee_each=round(fee, 2), attempts=n_ch, fees_paid=round(fee * n_ch, 2), paid=round(paid, 2), net=round(paid - fee * n_ch, 2), events=evs,
                                    open_cycle_balance=P[-1].get('balance_at_data_end'))
(H / 'PATH_FIRMS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for prof, v in out.items():
    print('=====', prof)
    for firm, x in v.items():
        print(f"  {x['firm']:26s} fee {x['fee_each']:7.0f} x{x['attempts']}  paid {x['paid']:10.0f}  net {x['net']:10.0f}")
        for e in x['events']: print('       ', e)
