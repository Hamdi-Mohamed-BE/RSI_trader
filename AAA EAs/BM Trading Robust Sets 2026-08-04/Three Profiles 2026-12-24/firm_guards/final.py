"""Final runs per (profile, firm): picked guard + no guard, history by period + MC 2,000 28-day-block paths. python final.py PROFILE [FIRM,...] -> FINAL-<PROFILE>.json"""
import json, random, statistics, sys, time, numpy as np
from numba import njit, prange
from firm_engine import load, run, MAXP
from common import FIRMS, PROFILES, H
from datetime import date
SEED = 20261223; PATHS = 2000; HZ = 1096; BL = 28


def paths(E):
    day, sec, occ = E['day'], E['sec'], E['occ']; ntr = E['ntr']; nb = E['nd'] // BL
    blk = E['opday'][occ] // BL; order = np.argsort(blk, kind='stable'); bounds = np.searchsorted(blk[order], np.arange(nb + 1))
    rnd = random.Random(SEED); need = HZ // BL + 1; out = []
    for _ in range(PATHS):
        ks = [rnd.randrange(nb) for _ in range(need)]
        parts = [order[bounds[k]:bounds[k + 1]] for k in ks]
        e = np.concatenate(parts); pos = np.concatenate([np.full(len(p), i) for i, p in enumerate(parts)]); kk = np.concatenate([np.full(len(p), k) for p, k in zip(parts, ks)])
        nd = day[e] - kk * BL + pos * BL; o = np.lexsort((sec[e], nd))
        out.append((nd[o].astype(np.int64), (pos * ntr + occ[e])[o].astype(np.int64), E['kind'][e][o], E['val'][e][o]))
    return out, need * ntr


def ch_summ(res):
    n = len(res); p = [d for s, d in res if s == 1]
    return dict(n=n, pass_30=round(100 * sum(d <= 30 for d in p) / n, 1), pass_60=round(100 * sum(d <= 60 for d in p) / n, 1), pass_90=round(100 * sum(d <= 90 for d in p) / n, 1),
                pass_180=round(100 * sum(d <= 180 for d in p) / n, 1), pass_365=round(100 * len(p) / n, 1), lost=round(100 * sum(s == 2 for s, _ in res) / n, 1),
                median_days=statistics.median(p) if p else None, p25_p75=[float(np.percentile(p, 25)), float(np.percentile(p, 75))] if p else None)


SZ = 1e5


def fu_summ(res, hz):
    tot = [sum(x for _, x in pp) * SZ for pp, _ in res]; alive = [(e if e else hz) for _, e in res]; per = [x * SZ for pp, _ in res for _, x in pp[1:]]
    mo = [t / (a / 30.4375) for t, a in zip(tot, alive)]
    return dict(n=len(res), month_while_alive_median=round(float(np.median(mo))), total_3y_median=round(float(np.median(tot))), total_3y_p25=round(float(np.percentile(tot, 25))),
                total_3y_p75=round(float(np.percentile(tot, 75))), first_year_median=round(float(np.median([sum(x for d, x in pp if d <= 365) * SZ for pp, _ in res]))),
                payout_30d_median=round(float(np.median(per))) if per else None, first_payout_median=round(float(np.median([pp[0][1] * SZ for pp, _ in res if pp]))) if any(pp for pp, _ in res) else None,
                first_payout_day_median=float(np.median([pp[0][0] for pp, _ in res if pp])) if any(pp for pp, _ in res) else None,
                with_payout=round(100 * sum(1 for pp, _ in res if pp) / len(res), 1), payouts_median=float(np.median([len(pp) for pp, _ in res])),
                lost_12m=round(100 * sum(1 for _, e in res if e and e <= 365) / len(res), 1), lost_36m=round(100 * sum(1 for _, e in res if e) / len(res), 1),
                median_life_days=float(np.median(alive)))


def one(args, s0, i0, hz, mode, p):
    op = np.zeros((MAXP, 2)); u, v = run(*args, i0, s0, hz, mode, np.array(p, float), op)
    if mode == 0: return (u, v)
    return ([(int(op[q, 0]), float(op[q, 1])) for q in range(v)], (-u if u < -1 else None))


def main(prof, only=None):
    global SZ
    t0 = time.time(); E = load(PROFILES[prof]); first = np.searchsorted(E['day'], np.arange(E['nd'] + 1)); A = (E['day'], E['occ'], E['kind'], E['val'], E['ntr'])
    P, nocc = paths(E); print('paths', round(time.time() - t0), flush=True)
    d = lambda y, m, dd: (date(y, m, dd) - date(2020, 1, 1)).days  # noqa: E731
    S = json.loads((H / f'SEARCH-{prof}.json').read_text(encoding='utf-8')); fp = H / f'FINAL-{prof}.json'
    out = json.loads(fp.read_text(encoding='utf-8')) if fp.exists() else {}
    for firm in (only or FIRMS):
        SZ = FIRMS[firm]['size']; out[firm] = {}
        for key, mode in (('challenge_pick', 0), ('challenge_none', 0), ('funded_pick', 1), ('funded_none', 1)):
            p = S[firm][key]['p']; res = {}; last = E['nd'] - 365
            if mode == 0:
                for seg, a, b in (('all', 0, last), ('dev 2020-23', 0, d(2024, 1, 1)), ('val 2024', d(2024, 1, 1), d(2025, 1, 1)), ('oos 2025-26', d(2025, 1, 1), last)):
                    res['hist ' + seg] = ch_summ([one(A, s, first[s], 365, 0, p) for s in range(a, min(b, last))])
                res['mc'] = ch_summ([one((dd, oc, kd, vl, nocc), 0, 0, 365, 0, p) for dd, oc, kd, vl in P])
            else:
                for seg, a, b in (('all', 0, last), ('dev 2020-22', 0, d(2023, 1, 1)), ('val 2023', d(2023, 1, 1), d(2024, 1, 1)), ('oos 2024-25', d(2024, 1, 1), last)):
                    res['hist ' + seg] = fu_summ([one(A, s, first[s], HZ, 1, p) for s in range(a, min(b, last), 7)], HZ)
                res['mc'] = fu_summ([one((dd, oc, kd, vl, nocc), 0, 0, HZ, 1, p) for dd, oc, kd, vl in P], HZ)
            out[firm][key] = dict(mode=mode, params=p, **res); print(prof, firm, key, json.dumps(res['mc']), round(time.time() - t0), flush=True)
            fp.write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__': main(sys.argv[1], sys.argv[2].split(',') if len(sys.argv) > 2 else None)
