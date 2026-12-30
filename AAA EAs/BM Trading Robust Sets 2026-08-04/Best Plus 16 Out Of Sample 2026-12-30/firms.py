"""Owner 2026-12-30: "run the same sim against FundingPips and The5ers and tell if that will be a good investment idea to have with FTMO".
Best Plus 16 (18 EAs) on $25k accounts, the one-click guard settings everywhere (0.25% challenge / 0.20% funded, open risk <= 2.5%, daily reserve 2.5%, nothing else).
Windows as compare.py: IN = starts 2022-01-03 -> 2025-12-15 (INPUTS-P18, FTMO prices; the roster + risk were chosen here), OOS = starts 2020-01-02 -> 2021-06-30 (INPUTS-BP16OOS).
Accounts (rules: Three Profiles 2026-12-24/firm_guards/RULES_CHECK_2026-12-24.md, $25k fees from third-party listings 2026-12-29 as Prop Firm Combos common25.py):
  F1S      FTMO 1-Step $25k as installed (compare.py engine, = COMPARE25 'BP18')                       fee $232
  F1S_NO   same + no-opposite rule (needed when the same EAs also run on other accounts: FTMO forbids opposite positions across accounts at any firm)
  FP_STD   FundingPips Standard 2-Step $25k + Swing (+10%): 8% / 5%, 3 days, 5% daily (higher of balance / equity), 10% static; hedging forbidden -> no-opposite stream;
           Swing $10 / lot round turn on XAUUSD / USDJPY (assumed RT; per side would be worse); fee refund at the 4th reward not modelled           fee $171.6
  FP_PRO   FundingPips Pro 1-Step... 6% / 6%, 3% daily, 6% static, + Swing, no-opposite                                                             fee $119.9
  T5       The5ers High Stakes $25k: 10% / 5%, 3 profitable days, 5% daily (higher of balance / equity), 10% static, fee refund with the 1st reward;
           $4,000 payout cap not modelled; no-opposite stream (copy across accounts)                                                                  fee $195
Firm engine = Three Profiles firm_guards/firm_engine.py (trade level, 5-min marks, fixed fraction of balance, no lot rounding, refuses instead of shrinking, no pending reservation).
Per start: challenge (<= 365 d inside the data), funded 12 months, payouts every 30 d (80%). Combo = several accounts bought on the same start date, first attempt each:
paid within 365 days of the start - fees. -> FIRMS25.json"""
import importlib.util, json, sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; B = H.parent; FG = B / 'Three Profiles 2026-12-24/firm_guards'; sys.path.insert(0, str(FG)); sys.path.insert(0, str(H))
import compare as CP   # noqa: E402
s_ = importlib.util.spec_from_file_location('pfs', B / 'Prop Firm Combos 2026-12-30/streams.py')
SRC = {'IN': B / 'Best Plus 16 18 FTMO Sim 2026-12-30/INPUTS-P18.json', 'OOS': H / 'INPUTS-BP16OOS.json'}
F = {'FP_STD': dict(fee=156 * 1.1, v=(.08, .05, 3, 0, .10, .05, 1, .80, 0.0, .01), s='FP'),
     'FP_PRO': dict(fee=109 * 1.1, v=(.06, .06, 0, 0, .06, .03, 1, .80, 0.0, .01), s='FP'),
     'T5': dict(fee=195.0, v=(.10, .05, 0, 3, .10, .05, 1, .80, 195 / 2.5e4, 0.0), s='NO')}
SIZE = 2.5e4


def noopp(c, t1):   # = Prop Firm Combos streams.py (a later opposite same-symbol entry is skipped while the earlier one is open)
    keep, live = [], []
    for x in sorted(c, key=lambda x: x['op']):
        live = [y for y in live if (y['cl'] or t1) > x['op']]
        if any(y['symbol'] == x['symbol'] and y['side'] != x['side'] for y in live): continue
        keep.append(x); live.append(x)
    return keep


def build():
    for w, f in SRC.items():
        for tag in ('NO', 'FP'):
            out = H / f'INPUTS-CMP_BP18{tag}_{w}.json'
            if out.exists(): continue
            d = json.loads(f.read_text()); t1 = d['year_end_exclusive_epoch']; c = [x for x in d['candidates'] if (x['cl'] or t1) > x['op']]; n0 = len(c); c = noopp(c, t1)
            if tag == 'FP': c = [dict(x, unit_commission=-10.0) if x['symbol'] in ('XAUUSD', 'USDJPY') else x for x in c]
            d['candidates'] = c; d['_note'] = f'Best Plus 16 {w} + no-opposite' + (' + FundingPips Swing $10/lot XAU/JPY' if tag == 'FP' else '') + f' (firms.py; {n0} -> {len(c)} trades)'
            out.write_text(json.dumps(d, separators=(',', ':'))); print(out.name, n0, '->', len(c), flush=True)


def firm_runs(firm, w):
    from firm_engine import load, run, MAXP
    f = F[firm]; p = lambda r: np.array([r, 0, .025, .025, 0, 0, 0, 0, 0.0] + list(f['v']), float)   # noqa: E731
    E = load(H / f"INPUTS-CMP_BP18{f['s']}_{w}.json"); D0 = date.fromisoformat(json.loads((H / f"INPUTS-CMP_BP18{f['s']}_{w}.json").read_text())['window'][0])
    first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr']); a, b, _ = CP.WIN[w]; res = []
    for st in [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]:
        s = (st - D0).days; op = np.zeros((MAXP, 2)); u, d = run(*A, first[s], s, min(365, E['nd'] - s), 0, p(0.0025), op)
        r = dict(start=st.isoformat(), ch={1: 'passed', 2: 'breach'}.get(int(u), 'open'))
        if u == 1:
            r['pass_days'] = int(d); tf = s + int(d) - 1 + 3; h = min(365, E['nd'] - tf); op = np.zeros((MAXP, 2)); uu, v = run(*A, first[tf], tf, h, 1, p(0.002), op)
            # engine: funded breach returns -(breach day), horizon end -1 (as Prop Firm Combos stats25.py: breach = uu < -1)
            r.update(full12=h >= 365, fu='breach' if uu < -1 else 'open', pays=[(tf - s + int(op[q, 0]), round(float(op[q, 1] * SIZE))) for q in range(v)])
        res.append(r)
    return res


def ftmo_runs(name, w):
    a, b, _ = CP.WIN[w]; starts = [a + timedelta(days=i) for i in range((b - a).days) if (a + timedelta(days=i)).weekday() < 5]
    with ProcessPoolExecutor(11, initializer=CP.init, initargs=(name, w)) as ex: return list(ex.map(CP.one, [(CP.P1, d) for d in starts], chunksize=16))


def combo(legs, fees):
    starts = [x['start'] for x in legs[0]]; R = []
    for i, st in enumerate(starts):
        paid = [sum(p for d, p in L[i].get('pays', []) if d <= 365) for L in legs]
        pass_d = [L[i].get('pass_days') for L in legs]
        R.append(dict(net=sum(paid) - sum(fees), any60=any(x is not None and x <= 60 for x in pass_d), any180=any(x is not None and x <= 180 for x in pass_d),
                      all_lost=all(L[i]['ch'] == 'breach' for L in legs), any_lost=any(L[i]['ch'] == 'breach' for L in legs)))
    net = np.array([x['net'] for x in R]); n = len(R)
    return dict(starts=n, fees=round(sum(fees)), net_365_mean=round(float(net.mean())), net_365_median=round(float(np.median(net))), net_365_p10=round(float(np.percentile(net, 10))),
                net_365_p90=round(float(np.percentile(net, 90))), net_negative_pct=round(100 * float((net < 0).mean()), 1), any_pass_60=round(100 * sum(x['any60'] for x in R) / n, 1),
                any_pass_180=round(100 * sum(x['any180'] for x in R) / n, 1), any_challenge_lost=round(100 * sum(x['any_lost'] for x in R) / n, 1),
                all_challenges_lost=round(100 * sum(x['all_lost'] for x in R) / n, 1), return_on_fees_pct=round(100 * float(net.mean()) / sum(fees)))


if __name__ == '__main__':
    build(); P = H / 'FIRMS25.json'; OUT = json.loads(P.read_text()) if P.exists() else {}; RAW = {}
    for w in ('OOS', 'IN'):
        RAW[('F1S', w)] = ftmo_runs(f'CMP_BP18_{w}', w); RAW[('F1S_NO', w)] = ftmo_runs(f'CMP_BP18NO_{w}', w)
        for firm in F: RAW[(firm, w)] = firm_runs(firm, w)
        for k, res in RAW.items():
            if k[1] != w: continue
            sm = CP.summ(res); sm['paid_365_from_start_mean'] = round(float(np.mean([sum(p for d, p in x.get('pays', []) if d <= 365) for x in res])))
            OUT[f'{k[0]} {w}'] = sm; print(k, sm, flush=True)
        fee = dict(F1S=232.0, F1S_NO=232.0, **{k: v['fee'] for k, v in F.items()})
        for name, keys in (('FTMO alone (as installed)', ['F1S']), ('FTMO + FundingPips Std', ['F1S_NO', 'FP_STD']), ('FTMO + The5ers', ['F1S_NO', 'T5']),
                           ('FTMO + FundingPips Std + The5ers', ['F1S_NO', 'FP_STD', 'T5']), ('FTMO + FundingPips Pro + The5ers', ['F1S_NO', 'FP_PRO', 'T5']),
                           ('FundingPips Std alone', ['FP_STD']), ('The5ers alone', ['T5'])):
            OUT[f'COMBO {name} {w}'] = combo([RAW[(k, w)] for k in keys], [fee[k] for k in keys]); print(name, w, OUT[f'COMBO {name} {w}'], flush=True)
        P.write_text(json.dumps(OUT, indent=1))
    print('DONE')
