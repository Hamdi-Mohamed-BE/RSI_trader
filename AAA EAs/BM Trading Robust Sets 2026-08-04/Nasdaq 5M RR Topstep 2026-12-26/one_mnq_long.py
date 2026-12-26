"""1 MNQ, 50K, longer Combine horizon (250 trading days ~ 1 year) + first-payout detail. -> ONE_MNQ_LONG.json"""
import importlib.util, json, statistics
from datetime import date
from pathlib import Path
H = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('om', H / 'one_mnq.py'); O = importlib.util.module_from_spec(s); s.loader.exec_module(O); M, TS = O.M, O.TS
def q(v, p): v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else None
S = M.streams(); OUT = {}; P = TS.SIZES['50K']
for k in ('n5-TP0.75_FLAT', 'n5-CUR_FLAT'):
    p = H / f'_tmp2-{k}.json'; p.write_text(json.dumps(dict(candidates=S[k]))); TS.SRC = p; T, _ = TS.trades(); p.unlink()
    for stress in (False, True):
        rows, _ = TS.day_rows1(T, 1, P['cap'], P['dll'], stress)
        wins = sum(1 for r in rows.values() if r[0] > 0); days = len(rows)
        for sg, (a0, b0) in (('all', ('2020-01-02', '2025-12-01')), ('2020-2023', ('2020-01-02', '2024-01-01')), ('2024-2025', ('2024-01-01', '2025-12-01'))):
            idx = [i for i, d in enumerate(TS.ALL) if date.fromisoformat(a0) <= d < date.fromisoformat(b0)]
            C = [TS.combine(rows, i, P, False, horizon=250) for i in idx]; n = len(C); pdays = [x[1] for x in C if x[0] == 'pass']
            rec = dict(starts=n, pass_60=round(100 * sum(d <= 60 for d in pdays) / n, 1), pass_120=round(100 * sum(d <= 120 for d in pdays) / n, 1), pass_250=round(100 * len(pdays) / n, 1),
                       fail=round(100 * sum(x[0] == 'fail' for x in C) / n, 1), still_open=round(100 * sum(x[0] == 'open' for x in C) / n, 1),
                       pass_days=[q(pdays, z) for z in (.25, .5, .75)], fail_days_median=q([x[1] for x in C if x[0] == 'fail'], .5))
            for path, kp in (('standard', 0.0), ('standard', P['mll']), ('consistency', 0.0), ('consistency', P['mll'])):
                X = [TS.xfa(rows, i, P, path, False, keep=kp) for i in idx]; fp = [x for x in X if x['npay']]
                rec[f"xfa {path}{'-keep' if kp else ''}"] = dict(payout_pct=round(100 * len(fp) / n, 1), breach=round(100 * sum(x['end'] == 'breach' for x in X) / n, 1),
                    first_day_median=q([x['first'] for x in fp], .5), paid_mean=round(sum(x['paid'] for x in X) / n), paid_median=q([x['paid'] for x in X], .5),
                    paid_if_paid_median=q([x['paid'] for x in fp], .5), payouts_if_paid_median=q([x['npay'] for x in fp], .5))
            OUT[f'{k}|{"stress" if stress else "base"}|{sg}'] = rec
        OUT[f'{k}|{"stress" if stress else "base"}|days'] = dict(trading_days_with_trades=days, green_days_pct=round(100 * wins / days, 1), avg_day=round(sum(r[0] for r in rows.values()) / days, 1),
                                                               trades=len(T), win_pct=round(100 * sum(1 for t in T if t['gross'] > 0) / len(T), 1), avg_trade_usd_1mnq=round(statistics.mean(t['gross'] * 1 for t in T) - 1.5, 1))
for k, v in OUT.items(): print(k, json.dumps(v))
(H / 'ONE_MNQ_LONG.json').write_text(json.dumps(OUT, indent=1), encoding='utf-8')
