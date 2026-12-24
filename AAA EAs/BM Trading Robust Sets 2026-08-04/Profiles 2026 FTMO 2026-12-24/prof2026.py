"""2026-12-24 owner: "revert guard changes from today ... nasdaq 5m new version (PF 1.26) ... don't add the noise band here, add it in profiles A, B ... re run last year sim for each
profile and show me expected fees and return payouts, use only FTMO 2 and 1 steps".
Same method as Best 1-Step 2026 Monthly 2026-12-24 path_firms.py (one real 2026 path per profile: challenge bought 2026-01-01 -> funded -> payout every 30 days -> new challenge after a
failure, fee paid again; data end 2026-12-15), only the streams and the fees change:
  CUR      = installed Best 1-Step after the revert: Nasdaq 5M EMA120 +0.5R DI ON (Best 1-Step Nasdaq EMA120 2026-12-24 INPUTS-NE120), Selective ORB kept, guard as this morning.
  PA / PB  = Three Profiles INPUTS-PA / PB(NG) + the Noise Band lane (Best 1-Step Add Noise Band QL 2026-12-24 INPUTS-ADD, ea noise-band-ql2-nq).
  *_OLD    = the same profile before today's changes (as in PATH_FIRMS.json), re-run with the current fees for a like-for-like comparison.
FTMO 1-Step: path2026 engine (installed Best 1-Step guard model, 0.5%, 90% split, best day <= 50% per cycle). FTMO 2-Step: firm_engine + SEARCH-<profile>.json firm guard picks (searched on
the old streams), 80% split, fee refunded with the first payout. Fees (ftmo.com 2026-12-24, EUR at 1.16): 1-Step EUR 399 = $463 non-refundable, 2-Step EUR 439 = $509 refundable.
Run from AAA EAs/EA store: uv run --with numpy --with numba python prof2026.py"""
import json, sys
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; FG = B / 'Three Profiles 2026-12-24/firm_guards'; sys.path.insert(0, str(FG))
from firm_engine import load, run, MAXP   # noqa: E402
from common import FIRMS                  # noqa: E402
EUR = 1.16; FEE1 = 399 * EUR; FEE2 = 439 * EUR
TP = B / 'Three Profiles 2026-12-24'; ADD = json.loads((B / 'Best 1-Step Add Noise Band QL 2026-12-24/INPUTS-ADD.json').read_text(encoding='utf-8'))
NB = [c for c in ADD['candidates'] if c['ea'] == 'noise-band-ql2-nq']; assert len(NB) == 803


def with_nb(src, name):
    d = json.loads(src.read_text(encoding='utf-8')); assert not any(c['ea'] == 'noise-band-ql2-nq' for c in d['candidates'])
    d['candidates'] = sorted(d['candidates'] + NB, key=lambda c: (c['op'], c['id'])); d['_note'] = f"{d.get('_note', '')} + Noise Band lane (2026-12-24)"
    p = H / f'INPUTS-{name}.json'; p.write_text(json.dumps(d, separators=(',', ':')), encoding='utf-8'); return p


S = {'CUR': B / 'Best 1-Step Nasdaq EMA120 2026-12-24/INPUTS-NE120.json', 'CUR_OLD': B / 'Best 1-Step Add Donchian 2026-12-21/INPUTS-S_3WG.json',
     'PA': with_nb(TP / 'INPUTS-PANG.json', 'PA_NB'), 'PA_OLD': TP / 'INPUTS-PANG.json', 'PB': with_nb(TP / 'INPUTS-PBNG.json', 'PB_NB'), 'PB_OLD': TP / 'INPUTS-PBNG.json'}
SEARCH = {k: k.split('_')[0] for k in S}

# ---- FTMO 1-Step: path2026 engine (exec of Best 1-Step Last Week fullpath.py with the same asserted edits as path2026.py)
src = (B / 'Best 1-Step Last Week 2026-12-20/fullpath.py').read_text(encoding='utf-8')
assert src.count('cycle_ok_from = t0 + 14 * 86400') == 1; src = src.replace('cycle_ok_from = t0 + 14 * 86400', 'cycle_ok_from = t0 + CYCLE * 86400')
assert src.count("return dict(status='open', t=None, payout=0.0, trades=n)") == 1
src = src.replace("return dict(status='open', t=None, payout=0.0, trades=n)", "return dict(status='open', t=None, payout=0.0, trades=n, balance=round(bal, 2), best_day=round(max(day_pnl.values(), default=0), 2))")
CODE = compile(src.split("if __name__ == '__main__':")[0], 'fullpath30', 'exec')


def one_step(inp):
    G = dict(__name__='fp', __file__=str(B / 'Best 1-Step Last Week 2026-12-20/fullpath.py')); exec(CODE, G)
    G['CYCLE'] = 30; G['SRC'] = inp; G['SPEC'].update({'UK100': (0.05, 0.01), 'ETHUSD': (0.1, 0.01), 'DE30': (0.07, 0.01)}); G['load']()
    pts, pday = G['pts'], G['pday']; ev = []; t = pts(date(2026, 1, 1)); te = pts(G['END']); funded = False; start = t; ch = 1
    while t < te:
        r = G['phase'](100000, True, t, funded, te); d = pday(r['t']) if r['t'] else None
        if funded:
            if r['status'] == 'paid': ev.append(dict(event='payout', day=d.isoformat(), amount=round(r['payout'], 2), trades=r['trades']))
            elif r['status'] == 'open': ev.append(dict(event='funded cycle open at data end', start=pday(start).isoformat(), balance=r.get('balance'), trades=r['trades']))
            else: ev.append(dict(event='funded account BREACHED', day=d.isoformat(), kind=r.get('kind'), trades=r['trades']))
        else: ev.append(dict(event=f"challenge {ch} {r['status']}", start=pday(start).isoformat(), day=d.isoformat() if d else None, kind=r.get('kind'), trades=r['trades']))
        if r['status'] == 'open': break
        if r['status'] == 'passed': funded = True; t = start = pts(d + timedelta(days=G['HANDOVER_DAYS']))
        elif r['status'] == 'paid': t = start = r['t']
        else: funded = False; ch += 1; t = start = pts(d + timedelta(days=1))
    paid = sum(e.get('amount', 0) for e in ev)
    return dict(firm='FTMO 1-Step', fee_each=round(FEE1, 2), attempts=ch, fees_paid=round(FEE1 * ch, 2), paid=round(paid, 2), net=round(paid - FEE1 * ch, 2), events=ev)


# ---- FTMO 2-Step: firm_engine (as path_firms.py), current refundable fee
F = dict(FIRMS['FTMO_2S']); v = list(F['v']); v[8] = FEE2 / F['size']; F['v'] = tuple(v); F['fee'] = FEE2
D0 = date(2020, 1, 1); START = (date(2026, 1, 1) - D0).days


def two_step(inp, prof):
    E = load(inp); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); first = np.searchsorted(E['day'], np.arange(E['nd'] + 2)); nd = E['nd']
    Sx = json.loads((FG / f'SEARCH-{prof}.json').read_text(encoding='utf-8'))['FTMO_2S']
    pc = np.array(Sx['challenge_pick']['p'], float); pf = np.array(Sx['funded_pick']['p'], float); sz = F['size']; s = START; ev = []; fees = 0.0; att = 0
    while s < nd:
        att += 1; fees += F['fee']; op = np.zeros((MAXP, 2)); st, days = run(*A, first[s], s, nd - s, 0, pc, op)
        if st == 0: ev.append(dict(event=f'challenge {att} still running', start=str(D0 + timedelta(s)))); break
        dd = s + days - 1
        if st == 2: ev.append(dict(event=f'challenge {att} FAILED', start=str(D0 + timedelta(s)), day=str(D0 + timedelta(dd)))); s = dd + 1; continue
        ev.append(dict(event=f'challenge {att} passed (both phases)', start=str(D0 + timedelta(s)), day=str(D0 + timedelta(dd)), days=int(days)))
        f0 = dd + 4
        if f0 >= nd: break
        op = np.zeros((MAXP, 2)); u, npay = run(*A, first[f0], f0, nd - f0, 1, pf, op)
        for q in range(npay): ev.append(dict(event='payout', day=str(D0 + timedelta(f0 + int(op[q, 0]))), amount=round(float(op[q, 1]) * sz, 2)))
        if u < -1: ev.append(dict(event='funded account BREACHED', day=str(D0 + timedelta(f0 - u - 1)))); s = f0 - u; continue
        break
    paid = sum(e.get('amount', 0) for e in ev)
    return dict(firm='FTMO 2-Step', fee_each=round(F['fee'], 2), attempts=att, fees_paid=round(fees, 2), paid=round(paid, 2), net=round(paid - fees, 2), events=ev,
                note='paid includes the refunded fee in the first payout')


out = {}
for k, inp in S.items():
    out[k] = {'FTMO_1S': one_step(inp), 'FTMO_2S': two_step(inp, SEARCH[k])}
    for f, x in out[k].items(): print(f"{k:8s} {x['firm']:12s} attempts {x['attempts']} fees ${x['fees_paid']:,.0f} paid ${x['paid']:,.0f} net ${x['net']:,.0f}", flush=True)
(H / 'RESULTS.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
for k, v in out.items():
    print('=====', k)
    for f, x in v.items():
        print('  ', x['firm'])
        for e in x['events']: print('       ', e)
