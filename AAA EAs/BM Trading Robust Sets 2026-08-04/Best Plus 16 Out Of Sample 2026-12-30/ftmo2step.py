"""Owner 2026-12-30 (bought an FTMO 2-Step $25k by mistake): Best Plus 16 (18 charts) on FTMO 2-Step with the guard, refresh the 2-Step BATs, compare with 1-Step.
Rules fixed BEFORE the run: FTMO 2-Step $25k (phase 1 +10%, phase 2 +5%, >= 4 trading days each, 5% daily from the Prague-midnight balance, 10% static max loss, funded 80%,
fee $290 = EUR 250 refunded with the 1st reward), weekend flat stream (as installed). Firm engine = Three Profiles firm_guards/firm_engine.py (fixed fraction of the balance,
refuses instead of shrinking, no symbol caps / pending reservation -> approximate vs the installed guard). Streams: IN = INPUTS-CMP_BP18_IN (FTMO prices 2022-26, roster chosen here),
OOS = INPUTS-CMP_BP18_OOS (2017-21 data, starts 2020-01-02 -> 2021-06-30).
Grid: challenge risk 0.2/0.25/0.3/0.4/0.5 x open-risk cap off/2.5%/4% x daily reserve off/2.5%/3%/4% x close-all-at-target off/on (120);
funded risk 0.2/0.25/0.3/0.4 x open cap x daily reserve x hard daily stop off/3.5% (96). Pick on DEV = weekday starts 2022-01-03 -> 2023-12-29:
challenge = highest pass <= 180 d (ties within 0.5 point -> fewer lost, then faster); funded = highest mean paid in 12 months with funded lost <= 5% (none -> fewest lost).
Then IN all (2022-01-03 -> 2025-12-15 starts) and OOS for the picks. -> FTMO2S_25.json"""
import itertools, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; FG = B / 'Three Profiles 2026-12-24/firm_guards'; sys.path.insert(0, str(FG)); sys.path.insert(0, str(H))
import compare as CP   # noqa: E402
SIZE = 2.5e4; FEE = 250 * 1.16; V = (.10, .05, 4, 0, .10, .05, 0, .80, FEE / SIZE, 0.0)
CH = [(r, oc, dr, tg) for r, oc, dr, tg in itertools.product((.002, .0025, .003, .004, .005), (0, .025, .04), (0, .025, .03, .04), (0, 1))]
FU = [(r, oc, dr, hc) for r, oc, dr, hc in itertools.product((.002, .0025, .003, .004), (0, .025, .04), (0, .025, .03, .04), (0, .035))]
def pch(r, oc, dr, tg): return np.array([r, 0, dr, oc, 0, 0, 0, tg, 0.0] + list(V), float)
def pfu(r, oc, dr, hc): return np.array([r, 0, dr, oc, 0, hc, 0, 0, 0.0] + list(V), float)
G = {}


def init(w):
    from firm_engine import load
    f = H / f'INPUTS-CMP_BP18_{w}.json'; E = load(f); G.update(E=E, D0=date.fromisoformat(json.loads(f.read_text())['window'][0]), first=np.searchsorted(E['day'], np.arange(E['nd'] + 1)))


def one(job):
    from firm_engine import run, MAXP
    st, c, f = job; E = G['E']; A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); first = G['first']; s = (date.fromisoformat(st) - G['D0']).days
    op = np.zeros((MAXP, 2)); u, d = run(*A, first[s], s, min(365, E['nd'] - s), 0, pch(*c), op); r = dict(start=st, ch={1: 'passed', 2: 'breach'}.get(int(u), 'open'))
    if u == 1:
        r['pass_days'] = int(d); tf = s + int(d) - 1 + 3; h = min(365, E['nd'] - tf); op = np.zeros((MAXP, 2)); uu, v = run(*A, first[tf], tf, h, 1, pfu(*f), op)
        r.update(full12=h >= 365, fu='breach' if uu < -1 else 'open', pays=[(tf - s + int(op[q, 0]), round(float(op[q, 1] * SIZE))) for q in range(v)])
    return r


def starts(a, b): return [(a + timedelta(days=i)).isoformat() for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]


def summ(res):
    sm = CP.summ(res); sm['paid_365_from_start_mean'] = round(float(np.mean([sum(p for d, p in x.get('pays', []) if d <= 365) for x in res]))); return sm


def main():
    out = {}; dev = starts(date(2022, 1, 3), date(2023, 12, 30)); F0 = (.002, .025, .025, 0)
    with ProcessPoolExecutor(11, initializer=init, initargs=('IN',)) as ex:
        chs = {}
        for c in CH:
            res = list(ex.map(one, [(s, c, F0) for s in dev], chunksize=24)); sm = summ(res); chs[c] = sm
        best = max(v['pass_180'] for v in chs.values()); cpick = min([c for c in CH if chs[c]['pass_180'] >= best - 0.5], key=lambda c: (chs[c]['challenges_lost'], chs[c]['pass_days_q'][1] or 999))
        print('challenge pick', cpick, chs[cpick], flush=True)
        fus = {}
        for f in FU:
            res = list(ex.map(one, [(s, cpick, f) for s in dev], chunksize=24)); fus[f] = summ(res)
        okf = [f for f in FU if fus[f]['funded_lost_12m'] <= 5]
        fpick = max(okf, key=lambda f: fus[f]['paid_365_from_start_mean']) if okf else min(FU, key=lambda f: fus[f]['funded_lost_12m'])
        print('funded pick', fpick, fus[fpick], flush=True)
        out['dev_challenge_grid'] = {str(k): v for k, v in chs.items()}; out['dev_funded_grid'] = {str(k): v for k, v in fus.items()}; out['picks'] = dict(challenge=cpick, funded=fpick)
        allin = starts(date(2022, 1, 3), date(2025, 12, 15)); val = starts(date(2024, 1, 1), date(2025, 12, 15))
        for lab, ss in (('IN all 2022-25', allin), ('IN 2024-25', val)):
            for nm, c, f in (('pick', cpick, fpick), ('0.25 + 2.5%/2.5% (1-Step one-click rules)', (.0025, .025, .025, 0), (.002, .025, .025, 0)), ('0.5 no guard', (.005, 0, 0, 0), (.005, 0, 0, 0))):
                out[f'{lab} | {nm}'] = summ(list(ex.map(one, [(s, c, f) for s in ss], chunksize=24))); print(lab, nm, out[f'{lab} | {nm}'], flush=True)
    with ProcessPoolExecutor(11, initializer=init, initargs=('OOS',)) as ex:
        oo = starts(date(2020, 1, 2), date(2021, 6, 30))
        for nm, c, f in (('pick', cpick, fpick), ('0.25 + 2.5%/2.5% (1-Step one-click rules)', (.0025, .025, .025, 0), (.002, .025, .025, 0)), ('0.5 no guard', (.005, 0, 0, 0), (.005, 0, 0, 0))):
            out[f'OOS 2020-21 | {nm}'] = summ(list(ex.map(one, [(s, c, f) for s in oo], chunksize=24))); print('OOS', nm, out[f'OOS 2020-21 | {nm}'], flush=True)
    (H / 'FTMO2S_25.json').write_text(json.dumps(out, indent=1, default=str))


if __name__ == '__main__': main()
